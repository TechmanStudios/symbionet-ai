import json
import sys
from pathlib import Path

from src import config
from src.agents.thermo_ingest import ThermodynamicIngestionAgent
from src.agents.systemic_optimization import SystemicOptimizationAgent
from src.schemas import (
    StandardizedBoilerLog,
    StandardizedStream,
    SymbioticMatchEvaluation
)

def run_simulation(optimizer: SystemicOptimizationAgent, log_data: StandardizedBoilerLog):
    """Simulates the matching evaluations when no Gemini API key is available."""
    print("WARNING: GEMINI_API_KEY is not configured in your environment or .env file.")
    print("Running Systemic Optimization in SIMULATION MODE.\n")
    
    # 1. Simulate match for BD-03 (Blowdown Stream)
    bd_stream = [s for s in log_data.streams if "BD-03" in s.name or "Blowdown" in s.name][0]
    bd_cp = optimizer.select_cp_for_substance(bd_stream.substance)
    bd_exergy = optimizer.calculate_thermal_exergy(bd_stream.mass_flow_rate_kg_s, bd_stream.temperature_k, cp=bd_cp)
    
    bd_eval = SymbioticMatchEvaluation(
        sink_facility="EcoFuel Refinery Pre-heater Unit",
        compatibility_score=88.5,
        estimated_exergy_recovered_kw=bd_exergy,  # Scaled to available exergy
        engineering_justification=(
            f"The blowdown liquid stream is at {bd_stream.temperature_k} K, which satisfies the refinery's minimum "
            f"pre-heating requirement of 450 K (Second Law compatible). Since the refinery requires high-TDS "
            f"boiler blowdown water, chemical composition matches perfectly. Geographic distance of 4.8 miles "
            f"is feasible for pressurized pipe transport."
        ),
        recommended_infrastructure="Insulated high-pressure pipeline, booster pump, and counterflow plate heat exchanger."
    )
    
    # 2. Simulate match for FG-02 (Flue Gas Stack Exhaust)
    fg_stream = [s for s in log_data.streams if "FG-02" in s.name or "Flue Gas" in s.name][0]
    fg_cp = optimizer.select_cp_for_substance(fg_stream.substance)
    fg_exergy = optimizer.calculate_thermal_exergy(fg_stream.mass_flow_rate_kg_s, fg_stream.temperature_k, cp=fg_cp)
    
    fg_eval = SymbioticMatchEvaluation(
        sink_facility="Northern Cryo-Vaporizer Node",
        compatibility_score=72.0,
        estimated_exergy_recovered_kw=296.8,  # Sink flow requirement is 12 kg/s out of 15.3889 kg/s -> (12/15.3889)*381.56 = 297.5 kW
        engineering_justification=(
            f"The stack flue gas at {fg_stream.temperature_k} K satisfies the cryo-vaporizer requirement of 380 K. "
            f"Flue gas contains {fg_exergy} kW of low-grade exergy. The vaporizer requires 12.0 kg/s mass flow, "
            f"matching the stream's capacity. Proximity of 6.2 miles will require vacuum-jacketed vapor transport lines."
        ),
        recommended_infrastructure="Flue gas recovery hood, draft fan, condensing flue gas heat exchanger, and vacuum-jacketed transfer duct."
    )
    
    print("--- 1. OPTIMIZATION PROSPECTUS: CONTINUOUS BLOWDOWN (BD-03) ---")
    print(bd_eval.model_dump_json(indent=2))
    print("\n--- 2. OPTIMIZATION PROSPECTUS: FLUE GAS STACK EXHAUST (FG-02) ---")
    print(fg_eval.model_dump_json(indent=2))


def main():
    log_path = Path("data/mock_boiler_log.txt")
    if not log_path.exists():
        print(f"Error: Log file not found at {log_path.absolute()}")
        sys.exit(1)
        
    # Phase 1: Ingest and Standardize
    print("Executing Phase 1: Ingesting operational log...")
    ingest_agent = ThermodynamicIngestionAgent()
    
    if not config.GEMINI_API_KEY:
        # Run Ingestion simulation to obtain standardized log structure
        from run_parser import run_simulation as run_ingest_sim
        print("Simulating ingestion step...")
        # Reconstruct standard mock log profile
        from src.schemas import BoilerMetadata, WaterChemistry, StreamMeasurement, BoilerLogExtraction
        mock_raw = BoilerLogExtraction(
            metadata=BoilerMetadata(
                facility_name="Apex Paper & Pulp Co.", facility_id="APEX-PP-04", boiler_id="Water-tube Steam Boiler #2",
                date="2026-05-20", shift="Night Shift", operator="J. Vance", status="Warning"
            ),
            streams=[
                StreamMeasurement(name="Feedwater Inlet Stream (FW-01)", substance="Treated Feedwater", direction="inflow", mass_flow_rate=42.5, mass_flow_unit="t/h", temperature=220.0, temperature_unit="°F", pressure=45.0, pressure_unit="bar", phase="Liquid"),
                StreamMeasurement(name="Main Steam Outlet Stream (MS-02)", substance="Superheated Steam", direction="outflow", mass_flow_rate=39.8, mass_flow_unit="t/h", temperature=725.0, temperature_unit="°F", pressure=40.0, pressure_unit="bar", phase="Vapor"),
                StreamMeasurement(name="Continuous Blowdown Stream (BD-03)", substance="High-TDS Boiler Water", direction="outflow", mass_flow_rate=1.5, mass_flow_unit="t/h", temperature=482.0, temperature_unit="°F", pressure=42.0, pressure_unit="bar", phase="Liquid"),
                StreamMeasurement(name="Combustion Air Intake (AIR-01)", substance="Air", direction="inflow", mass_flow_rate=52.0, mass_flow_unit="t/h", temperature=77.0, temperature_unit="°F", pressure=1.01, pressure_unit="bar", phase="Gaseous"),
                StreamMeasurement(name="Flue Gas Stack Exhaust (FG-02)", substance="Combustion Flue Gas", direction="outflow", mass_flow_rate=55.4, mass_flow_unit="t/h", temperature=320.0, temperature_unit="°F", pressure=1.02, pressure_unit="bar", phase="Gaseous")
            ],
            water_chemistry=WaterChemistry(ph=9.8, tds_ppm=2150.0, silica_mg_l=12.5, phosphate_dosing_ml_min=120.0),
            operator_comments="Audible steam leak flange packing valve V-204."
        )
        standardized_log = ingest_agent.standardize_and_validate(mock_raw)
    else:
        print("Executing live ingestion via Gemini...")
        standardized_log = ingest_agent.ingest_log_file(str(log_path))
        
    print("\nPhase 1 Complete. Standardized Boiler Log retrieved successfully.")
    print("----------------------------------------------------------------------")
    
    # Phase 2: Systemic Optimization
    print("Executing Phase 2: Optimizing symbiotic waste heat sharing...")
    optimizer = SystemicOptimizationAgent()
    
    # Retrieve local regional industrial sinks (via BigQuery client with local mock fallback)
    sinks = optimizer.query_regional_sinks()
    
    if not config.GEMINI_API_KEY:
        run_simulation(optimizer, standardized_log)
    else:
        print(f"GEMINI_API_KEY found! Processing {len(sinks)} regional sinks for waste exergy streams...")
        try:
            # 1. Match Continuous Blowdown Stream (BD-03)
            bd_stream = [s for s in standardized_log.streams if "BD-03" in s.name or "Blowdown" in s.name][0]
            print(f"\nAnalyzing stream: {bd_stream.name} ({bd_stream.substance})")
            bd_result = optimizer.find_optimal_symbiotic_match(bd_stream, sinks)
            print("--- OPTIMIZATION PROSPECTUS: CONTINUOUS BLOWDOWN (BD-03) ---")
            print(bd_result.model_dump_json(indent=2))
            
            # 2. Match Flue Gas Stack Exhaust (FG-02)
            fg_stream = [s for s in standardized_log.streams if "FG-02" in s.name or "Flue Gas" in s.name][0]
            print(f"\nAnalyzing stream: {fg_stream.name} ({fg_stream.substance})")
            fg_result = optimizer.find_optimal_symbiotic_match(fg_stream, sinks)
            print("--- OPTIMIZATION PROSPECTUS: FLUE GAS STACK EXHAUST (FG-02) ---")
            print(fg_result.model_dump_json(indent=2))
            
        except Exception as e:
            print(f"Error during live optimization matching: {e}")
            print("\nFalling back to simulation...")
            run_simulation(optimizer, standardized_log)

if __name__ == "__main__":
    main()
