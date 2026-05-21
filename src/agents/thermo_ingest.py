import logging
from typing import List, Tuple
from google import genai
from google.genai import types

from src import config
from src.schemas import (
    BoilerLogExtraction,
    StreamMeasurement,
    StandardizedStream,
    StandardizedBoilerLog
)

logger = logging.getLogger(__name__)

class ThermodynamicIngestionAgent:
    """
    Thermodynamic Ingestion Agent
    Parses unstructured operational files using the Gemini API and constructs
    standardized thermodynamic profiles with SI unit normalization and mass-balance checks.
    """
    def __init__(self, api_key: str = None, model_name: str = None):
        # Allow passing key/model directly or falling back to config
        self.api_key = api_key or config.GEMINI_API_KEY
        self.model_name = model_name or config.GEMINI_MODEL
        self._client = None

    @property
    def client(self) -> genai.Client:
        """Lazy initialization of the GenAI Client."""
        if self._client is None:
            if not self.api_key:
                raise ValueError(
                    "Gemini API key is not configured. Please set GEMINI_API_KEY in your environment/dotenv file."
                )
            self._client = genai.Client(api_key=self.api_key)
        return self._client

    def ingest_log_file(self, file_path: str) -> StandardizedBoilerLog:
        """
        Reads a log file, parses it using Gemini structured extraction,
        and standardizes the result.
        """
        logger.info(f"Reading unstructured log from {file_path}")
        with open(file_path, "r", encoding="utf-8") as f:
            log_content = f.read()
        
        return self.ingest_log_text(log_content)

    def ingest_log_text(self, log_content: str) -> StandardizedBoilerLog:
        """
        Core ingestion logic: sends unstructured text to Gemini, receives
        a structured Pydantic object, programmatically normalizes units,
        and checks mass balance conservation.
        """
        # Call Gemini API with structured JSON output schema
        logger.info("Requesting structured extraction from Gemini API...")
        
        prompt = (
            "Analyze this industrial boiler room operational log. Extract the metadata, "
            "water chemistry measurements, operational comments, and all process streams "
            "(combustion air, feedwater, steam, blowdown, fuel, flue gas, coal, etc.). "
            "Ensure you extract all flow rates, temperatures, and pressures with their respective units."
        )

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=[prompt, log_content],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=BoilerLogExtraction,
                temperature=0.1,  # Low temperature for highly deterministic extraction
            )
        )

        # The google-genai SDK automatically parses the response into our Pydantic model
        raw_extraction: BoilerLogExtraction = response.parsed
        
        if not raw_extraction:
            raise ValueError("Failed to extract structured data from log content using Gemini.")

        # Programmatically standardize units and perform validations
        return self.standardize_and_validate(raw_extraction)

    def standardize_and_validate(self, raw_data: BoilerLogExtraction) -> StandardizedBoilerLog:
        """
        Normalizes all temperature, pressure, and mass flow rate units to SI units,
        then evaluates mass balance conservation.
        """
        standardized_streams: List[StandardizedStream] = []
        
        for stream in raw_data.streams:
            m_flow = self._normalize_mass_flow(stream.mass_flow_rate, stream.mass_flow_unit)
            temp = self._normalize_temperature(stream.temperature, stream.temperature_unit)
            press = self._normalize_pressure(stream.pressure, stream.pressure_unit)
            
            std_stream = StandardizedStream(
                name=stream.name,
                substance=stream.substance,
                direction=stream.direction.strip().lower(),
                mass_flow_rate_kg_s=m_flow,
                temperature_k=temp,
                pressure_pa=press,
                phase=stream.phase
            )
            standardized_streams.append(std_stream)

        # Validate Mass Balance
        # Sum mass flows for inflow vs outflow
        total_inflow = sum(s.mass_flow_rate_kg_s for s in standardized_streams if s.direction == "inflow")
        total_outflow = sum(s.mass_flow_rate_kg_s for s in standardized_streams if s.direction == "outflow")
        
        net_diff = total_inflow - total_outflow
        
        if total_inflow > 0:
            err_percent = (abs(net_diff) / total_inflow) * 100.0
        else:
            err_percent = 0.0 if total_outflow == 0 else 100.0

        warnings: List[str] = []
        
        # In steam boilers, common baseline losses (e.g. soot blowing, minor sealing)
        # are under 1-2%. If it exceeds 1.5%, flag it as a physical leak/anomaly.
        if abs(net_diff) > 0.01: # absolute threshold of 0.01 kg/s
            if err_percent > 1.5:
                warnings.append(
                    f"Mass balance discrepancy detected: Net difference of {net_diff:.4f} kg/s "
                    f"({err_percent:.2f}% of total inflow). This exceeds standard operating margins "
                    f"and indicates a probable steam or water leak (e.g., safety valve, boiler tube)."
                )

        # Also search operator comments for warnings about leaks
        if "leak" in raw_data.operator_comments.lower():
            warnings.append(
                "Operator notes indicate a physical leak in the system. Cross-reference with mass balance discrepancy."
            )

        return StandardizedBoilerLog(
            metadata=raw_data.metadata,
            streams=standardized_streams,
            water_chemistry=raw_data.water_chemistry,
            mass_balance_net_diff_kg_s=round(net_diff, 4),
            mass_balance_error_percent=round(err_percent, 2),
            mass_balance_warnings=warnings,
            operator_comments=raw_data.operator_comments
        )

    def _normalize_temperature(self, value: float, unit: str) -> float:
        """Converts Fahrenheit or Celsius to Kelvin."""
        u_clean = unit.replace("°", "").strip().lower()
        if u_clean in ("f", "fahrenheit"):
            return round((value - 32) * 5 / 9 + 273.15, 2)
        elif u_clean in ("c", "celsius"):
            return round(value + 273.15, 2)
        elif u_clean in ("k", "kelvin"):
            return round(value, 2)
        else:
            logger.warning(f"Unknown temperature unit '{unit}', assuming Kelvin.")
            return round(value, 2)

    def _normalize_pressure(self, value: float, unit: str) -> float:
        """Converts pressure units to Pascals (Pa)."""
        u_clean = unit.strip().lower()
        if u_clean in ("bar", "bars"):
            return round(value * 100000.0, 2)
        elif u_clean in ("mpa", "megapascal", "megapascals"):
            return round(value * 1000000.0, 2)
        elif u_clean in ("kpa", "kilopascal", "kilopascals"):
            return round(value * 1000.0, 2)
        elif u_clean in ("psi", "pound per square inch"):
            return round(value * 6894.757, 2)
        elif u_clean in ("atm", "atmosphere", "atmospheres"):
            return round(value * 101325.0, 2)
        elif u_clean in ("pa", "pascal", "pascals"):
            return round(value, 2)
        else:
            logger.warning(f"Unknown pressure unit '{unit}', assuming Pascals.")
            return round(value, 2)

    def _normalize_mass_flow(self, value: float, unit: str) -> float:
        """Converts flow rates (t/h, lb/h, kg/h) to kg/s."""
        u_clean = unit.strip().lower()
        # Handle t/h, tons/hr, metric tons per hour, metric tons/hr, t.h
        if any(x in u_clean for x in ("t/h", "ton", "t.h", "t/hr")):
            # 1 t/h = 1000 kg / 3600 s = 1 / 3.6 kg/s
            return round(value / 3.6, 4)
        elif any(x in u_clean for x in ("lb/h", "lbs/hr", "lb/hr")):
            # 1 lb = 0.45359237 kg -> 1 lb/h = 0.45359237 / 3600 kg/s
            return round(value * 0.45359237 / 3600.0, 4)
        elif any(x in u_clean for x in ("kg/h", "kg/hr")):
            return round(value / 3600.0, 4)
        elif u_clean in ("kg/s", "kg.s"):
            return round(value, 4)
        else:
            logger.warning(f"Unknown flow unit '{unit}', assuming kg/s.")
            return round(value, 4)
