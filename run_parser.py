import json
import sys
from pathlib import Path

from src import config
from src.agents.thermo_ingest import ThermodynamicIngestionAgent
from src.schemas import (
    BoilerLogExtraction,
    BoilerMetadata,
    WaterChemistry,
    StreamMeasurement
)

def run_simulation(agent: ThermodynamicIngestionAgent, log_path: Path):
    """Simulates extraction when no API key is available."""
    print("WARNING: GEMINI_API_KEY is not configured in your environment or .env file.")
    print("Running in SIMULATION MODE. Showing what the agent processes from the log.\n")
    
    # Replicate what the Gemini model would extract from mock_boiler_log.txt
    mock_metadata = BoilerMetadata(
        facility_name="Apex Paper & Pulp Co.",
        facility_id="APEX-PP-04",
        boiler_id="Water-tube Steam Boiler #2",
        date="2026-05-20",
        shift="Night Shift (22:00 - 06:00)",
        operator="J. Vance",
        status="Warning"
    )
    
    mock_streams = [
        StreamMeasurement(
            name="Feedwater Inlet Stream (FW-01)",
            substance="Treated Feedwater",
            direction="inflow",
            mass_flow_rate=42.5,
            mass_flow_unit="t/h",
            temperature=220.0,
            temperature_unit="°F",
            pressure=45.0,
            pressure_unit="bar",
            phase="Liquid"
        ),
        StreamMeasurement(
            name="Main Steam Outlet Stream (MS-02)",
            substance="Superheated Steam",
            direction="outflow",
            mass_flow_rate=39.8,
            mass_flow_unit="t/h",
            temperature=725.0,
            temperature_unit="°F",
            pressure=40.0,
            pressure_unit="bar",
            phase="Vapor"
        ),
        StreamMeasurement(
            name="Continuous Blowdown Stream (BD-03)",
            substance="High-TDS Boiler Water",
            direction="outflow",
            mass_flow_rate=1.5,
            mass_flow_unit="t/h",
            temperature=482.0,
            temperature_unit="°F",
            pressure=42.0,
            pressure_unit="bar",
            phase="Liquid"
        ),
        StreamMeasurement(
            name="Combustion Air Intake (AIR-01)",
            substance="Air",
            direction="inflow",
            mass_flow_rate=52.0,
            mass_flow_unit="t/h",
            temperature=77.0,
            temperature_unit="°F",
            pressure=1.01,
            pressure_unit="bar",
            phase="Gaseous"
        ),
        StreamMeasurement(
            name="Flue Gas Stack Exhaust (FG-02)",
            substance="Combustion Flue Gas",
            direction="outflow",
            mass_flow_rate=55.4,
            mass_flow_unit="t/h",
            temperature=320.0,
            temperature_unit="°F",
            pressure=1.02,
            pressure_unit="bar",
            phase="Gaseous"
        )
    ]
    
    mock_chemistry = WaterChemistry(
        ph=9.8,
        tds_ppm=2150.0,
        silica_mg_l=12.5,
        phosphate_dosing_ml_min=120.0
    )
    
    mock_raw = BoilerLogExtraction(
        metadata=mock_metadata,
        streams=mock_streams,
        water_chemistry=mock_chemistry,
        operator_comments=(
            "Noticed audible steam hiss near the rear header safety valve flange. "
            "Thermal imaging indicates a minor packing leak on valve V-204. "
            "Feedwater flow rate (42.5 t/h) is higher than steam output + blowdown (41.3 t/h)."
        )
    )
    
    # Process through the standard SI conversion and mass-balance checks
    result = agent.standardize_and_validate(mock_raw)
    
    print("--- SIMULATED STANDARDIZED THERMODYNAMIC PROFILE (JSON) ---")
    print(result.model_dump_json(indent=2))

def main():
    log_path = Path("data/mock_boiler_log.txt")
    if not log_path.exists():
        print(f"Error: Log file not found at {log_path.absolute()}")
        sys.exit(1)
        
    agent = ThermodynamicIngestionAgent()
    
    if not config.GEMINI_API_KEY:
        run_simulation(agent, log_path)
    else:
        print("GEMINI_API_KEY found! Initiating live Gemini API extraction...")
        try:
            config.validate_config()
            result = agent.ingest_log_file(str(log_path))
            print("\n--- STANDARDIZED THERMODYNAMIC PROFILE FROM GEMINI (JSON) ---")
            print(result.model_dump_json(indent=2))
        except Exception as e:
            print(f"Error executing live ingestion: {e}")
            print("\nFalling back to simulation...")
            run_simulation(agent, log_path)

if __name__ == "__main__":
    main()
