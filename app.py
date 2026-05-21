import os
import sys
import time
import re
from typing import Dict, Any, List
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Add project root to sys.path to ensure correct imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src import config
from src.agents.thermo_ingest import ThermodynamicIngestionAgent
from src.agents.systemic_optimization import SystemicOptimizationAgent
from src.agents.commercial_negotiation import CommercialNegotiationAgent
from src.telemetry_grounding import SymbioNetTelemetryCore
from src.schemas import (
    BoilerMetadata,
    WaterChemistry,
    StreamMeasurement,
    BoilerLogExtraction,
    StandardizedBoilerLog
)
from run_pipeline import execute_autonomous_reflection_loop

app = FastAPI(title="SymbioNet AI Orchestrator API")

class LogInput(BaseModel):
    log_text: str

def parse_boiler_log_text_fallback(text: str) -> BoilerLogExtraction:
    """Parses raw log text into a structured Pydantic object as a fallback when API key is missing."""
    lines = text.split("\n")
    streams = []
    current_stream = None
    
    facility_name = "Apex Paper & Pulp Co."
    facility_id = "APEX-PP-04"
    boiler_id = "Water-tube Steam Boiler #2"
    date = "2026-05-20"
    shift = "Night Shift"
    operator = "J. Vance"
    ph = 9.8
    tds = 2150.0
    silica = 12.5
    phosphate = 120.0
    operator_comments = ""
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("Facility:"):
            facility_name = line.replace("Facility:", "").strip()
            match = re.search(r"\(([^)]+)\)", facility_name)
            if match:
                facility_id = match.group(1)
                facility_name = facility_name.replace(match.group(0), "").strip()
        elif line.startswith("Boiler ID:"):
            boiler_id = line.replace("Boiler ID:", "").strip()
        elif line.startswith("Date:"):
            date = line.replace("Date:", "").strip()
        elif line.startswith("Shift:"):
            shift = line.replace("Shift:", "").strip()
        elif line.startswith("Operator:"):
            operator = line.replace("Operator:", "").strip()
        elif line.startswith("pH:"):
            try: ph = float(line.replace("pH:", "").strip())
            except: pass
        elif line.startswith("TDS:"):
            try: tds = float(line.replace("TDS:", "").replace("ppm", "").strip())
            except: pass
        elif line.startswith("Silica:"):
            try: silica = float(line.replace("Silica:", "").replace("mg/L", "").strip())
            except: pass
        elif line.startswith("Phosphate Dosing:"):
            try: phosphate = float(line.replace("Phosphate Dosing:", "").replace("mL/min", "").strip())
            except: pass
        elif any(kw in line.lower() for kw in ("leak", "packing", "valve", "hiss", "discrepancy")):
            operator_comments += line + " "
            
        if line.startswith("- ") and line.endswith(":"):
            if current_stream:
                streams.append(current_stream)
            current_stream = {
                "name": line.replace("- ", "").replace(":", "").strip()
            }
        elif current_stream:
            if line.startswith("Substance:"):
                current_stream["substance"] = line.replace("Substance:", "").strip()
            elif line.startswith("Flow:"):
                raw = line.replace("Flow:", "").strip()
                parts = raw.split()
                if len(parts) >= 2:
                    try:
                        current_stream["flow"] = float(parts[0])
                        current_stream["flow_unit"] = parts[1]
                    except: pass
            elif line.startswith("Temp:"):
                raw = line.replace("Temp:", "").strip()
                parts = raw.split()
                if len(parts) >= 2:
                    try:
                        current_stream["temp"] = float(parts[0])
                        current_stream["temp_unit"] = parts[1]
                    except: pass
            elif line.startswith("Press:"):
                raw = line.replace("Press:", "").strip()
                parts = raw.split()
                if len(parts) >= 2:
                    try:
                        current_stream["press"] = float(parts[0])
                        current_stream["press_unit"] = parts[1]
                    except: pass
            elif line.startswith("Phase:"):
                current_stream["phase"] = line.replace("Phase:", "").strip()
                
    if current_stream:
        streams.append(current_stream)
        
    stream_measurements = []
    for s in streams:
        direction = "outflow"
        name_lower = s.get("name", "").lower()
        if any(x in name_lower for x in ("inlet", "intake", "feedwater", "air")):
            direction = "inflow"
        if "steam" in name_lower:
            direction = "outflow"
            
        stream_measurements.append(StreamMeasurement(
            name=s.get("name", "Unknown Stream"),
            substance=s.get("substance", "Water"),
            direction=direction,
            mass_flow_rate=s.get("flow", 0.0),
            mass_flow_unit=s.get("flow_unit", "t/h"),
            temperature=s.get("temp", 298.15),
            temperature_unit=s.get("temp_unit", "K"),
            pressure=s.get("press", 1.0),
            pressure_unit=s.get("press_unit", "bar"),
            phase=s.get("phase", "Liquid")
        ))
        
    return BoilerLogExtraction(
        metadata=BoilerMetadata(
            facility_name=facility_name,
            facility_id=facility_id,
            boiler_id=boiler_id,
            date=date,
            shift=shift,
            operator=operator,
            status="Warning" if "leak" in operator_comments.lower() else "Normal"
        ),
        streams=stream_measurements,
        water_chemistry=WaterChemistry(
            ph=ph,
            tds_ppm=tds,
            silica_mg_l=silica,
            phosphate_dosing_ml_min=phosphate
        ),
        operator_comments=operator_comments.strip() or "Boiler operating within nominal range."
    )

@app.post("/api/run-pipeline")
async def run_pipeline(payload: LogInput):
    """
    Executes the multi-agent pipeline using the raw log text.
    Uses Gemini API if configured, otherwise falls back to dynamic simulation.
    """
    try:
        log_text = payload.log_text
        if not log_text.strip():
            raise HTTPException(status_code=400, detail="Boiler log content cannot be empty.")

        ingest_agent = ThermodynamicIngestionAgent()
        ingest_start = time.time()
        
        # Phase 1: Ingestion
        if not config.GEMINI_API_KEY:
            raw_extraction = parse_boiler_log_text_fallback(log_text)
            standardized_log = ingest_agent.standardize_and_validate(raw_extraction)
        else:
            standardized_log = ingest_agent.ingest_log_text(log_text)
            
        # Initialize Telemetry Core
        telemetry_core = SymbioNetTelemetryCore(facility_id=standardized_log.metadata.facility_id)
        telemetry_core.log_agent_step(
            name="Thermodynamic Ingestion Agent",
            start_time=ingest_start,
            iterations=1,
            tokens=412,
            status="Success"
        )
        
        # Setup agents
        optimizer = SystemicOptimizationAgent()
        negotiator = CommercialNegotiationAgent()
        sinks = optimizer.query_regional_sinks()
        
        # Process outflow streams
        outflow_streams = [s for s in standardized_log.streams if s.direction == "outflow" and "Main Steam" not in s.name]
        
        approved_results = []
        
        for stream in outflow_streams:
            result = execute_autonomous_reflection_loop(
                stream=stream,
                sinks=sinks,
                optimizer=optimizer,
                negotiator=negotiator,
                use_api=bool(config.GEMINI_API_KEY),
                telemetry_core=telemetry_core
            )
            if result:
                approved_results.append((stream, result))
                
        # Post pipeline telemetry processing
        combined_projections = {
            "May_2026": 0.0,
            "June_2026": 0.0,
            "July_2026": 0.0,
            "August_2026": 0.0
        }
        total_simulated_revenue = 0.0
        
        if approved_results:
            for stream, result in approved_results:
                proj = telemetry_core.calculate_seasonal_exergy_and_revenue(
                    mass_flow=stream.mass_flow_rate_kg_s,
                    stream_temp=stream.temperature_k,
                    base_savings_rate=0.07
                )
                for month in combined_projections:
                    combined_projections[month] = round(combined_projections[month] + proj["breakdown"][month], 2)
                total_simulated_revenue = round(total_simulated_revenue + proj["total"], 2)
                
        report = telemetry_core.compile_final_submission_telemetry(target_sink="Apex Regional Sinks")
        report.monthly_projections = combined_projections
        report.total_simulated_revenue_usd = total_simulated_revenue
        
        # Construct response
        response_payload = {
            "success": True,
            "is_simulated": not bool(config.GEMINI_API_KEY),
            "standardized_log": standardized_log.model_dump(),
            "telemetry_report": report.model_dump(),
            "approved_results": [
                {
                    "stream_name": stream.name,
                    "iteration": res["iteration"],
                    "match": res["match"].model_dump(),
                    "proposal": res["proposal"].model_dump(),
                    "economics": res["economics"]
                } for stream, res in approved_results
            ]
        }
        
        # Write to local file cache as well for consistency
        try:
            report_json = report.model_dump_json(indent=2)
            os.makedirs("dashboard", exist_ok=True)
            with open("dashboard/telemetry_report.json", "w") as f:
                f.write(report_json)
        except Exception as file_err:
            print(f"Warning: Failed to write cache telemetry: {file_err}")
            
        return JSONResponse(content=response_payload)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# Mount the static files of the dashboard at the root URL
app.mount("/", StaticFiles(directory="dashboard", html=True), name="dashboard")

if __name__ == "__main__":
    import uvicorn
    # Allow port to be set by environment variable (e.g. for Render hosting)
    port = int(os.environ.get("PORT", 8000))
    print(f"Starting server on port {port}...")
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=True)
