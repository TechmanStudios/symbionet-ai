import logging
import math
from typing import List, Dict, Any, Optional

from google import genai
from google.genai import types

from src import config
from src.schemas import (
    StandardizedStream,
    StandardizedBoilerLog,
    SymbioticMatchEvaluation
)

logger = logging.getLogger(__name__)

# Default regional industrial sinks fallback data
DEFAULT_REGIONAL_SINKS = [
    {
        "facility_name": "GreenGrow Agricultural Greenhouse",
        "industry_type": "Agriculture",
        "distance_miles": 2.5,
        "required_substance": "Treated Feedwater",
        "min_temperature_k": 320.0,
        "required_flow_kg_s": 5.0
    },
    {
        "facility_name": "Apex Municipal District Heating Grid",
        "industry_type": "District Heating",
        "distance_miles": 1.2,
        "required_substance": "Treated Feedwater",
        "min_temperature_k": 350.0,
        "required_flow_kg_s": 2.5
    },
    {
        "facility_name": "EcoFuel Refinery Pre-heater Unit",
        "industry_type": "Biofuels Refinery",
        "distance_miles": 4.8,
        "required_substance": "High-TDS Boiler Water",
        "min_temperature_k": 450.0,
        "required_flow_kg_s": 1.0
    },
    {
        "facility_name": "Valley Food Sterilization Hub",
        "industry_type": "Food Processing",
        "distance_miles": 3.1,
        "required_substance": "Superheated Steam",
        "min_temperature_k": 400.0,
        "required_flow_kg_s": 10.0
    },
    {
        "facility_name": "Northern Cryo-Vaporizer Node",
        "industry_type": "Industrial Gases",
        "distance_miles": 6.2,
        "required_substance": "Combustion Flue Gas",
        "min_temperature_k": 380.0,
        "required_flow_kg_s": 12.0
    },
    {
        "facility_name": "Midwest Grain Dryer Hub",
        "industry_type": "Agribusiness",
        "distance_miles": 1.8,
        "required_substance": "Combustion Flue Gas",
        "min_temperature_k": 310.0,
        "required_flow_kg_s": 15.0
    }
]

class SystemicOptimizationAgent:
    """
    Systemic Optimization Agent
    Determines optimal industrial symbiotic matches by querying BigQuery regional industrial sinks,
    computing available thermal exergy (kW), and selecting the highest compatibility match using Gemini.
    """
    def __init__(self, api_key: str = None, model_name: str = None):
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

    def query_regional_sinks(self) -> List[Dict[str, Any]]:
        """
        Queries the BigQuery table `regional_sinks` containing neighborhood facilities.
        Falls back to default local records if BigQuery is not available/credentials are missing.
        """
        logger.info("Accessing regional industrial sinks database...")
        try:
            from google.cloud import bigquery
            bq_client = bigquery.Client()
            query = "SELECT facility_name, industry_type, distance_miles, required_substance, min_temperature_k, required_flow_kg_s FROM `symbionet_ai.regional_sinks` ORDER BY distance_miles ASC"
            query_job = bq_client.query(query)
            results = query_job.result()
            sinks = []
            for row in results:
                sinks.append({
                    "facility_name": row.facility_name,
                    "industry_type": row.industry_type,
                    "distance_miles": float(row.distance_miles),
                    "required_substance": row.required_substance,
                    "min_temperature_k": float(row.min_temperature_k),
                    "required_flow_kg_s": float(row.required_flow_kg_s)
                })
            logger.info(f"Successfully retrieved {len(sinks)} sinks from BigQuery.")
            return sinks
        except Exception as e:
            logger.warning(f"BigQuery query failed or library not configured: {e}. Falling back to default mock sinks.")
            return DEFAULT_REGIONAL_SINKS

    def calculate_thermal_exergy(
        self, mass_flow: float, temp: float, temp_zero: float = 298.15, cp: float = 4.184
    ) -> float:
        """
        Calculates the available thermal exergy flow rate in kW.
        Physical Equation: E_dot_x = m_dot * cp * ((T - T0) - T0 * ln(T / T0))
        - cp (Specific Heat Capacity): kJ/kg-K
        - temp: Stream temperature in K
        - temp_zero: Dead state temperature in K (default 298.15 K)
        """
        if temp <= temp_zero or mass_flow <= 0:
            return 0.0
            
        # Specific exergy equation: (T - T0) - T0 * ln(T/T0)
        specific_exergy = (temp - temp_zero) - (temp_zero * math.log(temp / temp_zero))
        exergy_flow = mass_flow * cp * specific_exergy
        return round(exergy_flow, 2)

    def select_cp_for_substance(self, substance: str) -> float:
        """Selects specific heat capacity cp (kJ/kg-K) depending on the substance."""
        sub_clean = substance.lower()
        if "steam" in sub_clean:
            return 2.0  # Approximated cp for low/medium-pressure steam
        elif "air" in sub_clean:
            return 1.005  # cp for dry air
        elif "flue gas" in sub_clean:
            return 1.05  # cp for typical exhaust flue gas
        else:
            return 4.184  # Standard cp for liquid water

    def find_optimal_symbiotic_match(
        self, source_stream: StandardizedStream, candidate_sinks: List[Dict[str, Any]]
    ) -> SymbioticMatchEvaluation:
        """
        Filters candidates based on thermodynamic criteria (Second Law) and substance compatibility,
        calculates exergy flow rates, and uses Gemini to synthesize the final prospectus.
        """
        cp = self.select_cp_for_substance(source_stream.substance)
        source_exergy = self.calculate_thermal_exergy(
            mass_flow=source_stream.mass_flow_rate_kg_s,
            temp=source_stream.temperature_k,
            cp=cp
        )
        
        # Step 1: Pre-filter candidate sinks by substance matching and Second Law thermodynamic feasibility
        filtered_sinks = []
        for sink in candidate_sinks:
            # Substance check: lenient matching (e.g., "Water" in "Treated Feedwater")
            source_sub = source_stream.substance.lower()
            sink_sub = sink["required_substance"].lower()
            
            # Lenient chemistry/phase compatibility (e.g. steam and water are chemically both H2O; air and flue gas are gases)
            is_h2o_source = any(x in source_sub for x in ("water", "steam", "feedwater", "blowdown"))
            is_h2o_sink = any(x in sink_sub for x in ("water", "steam", "feedwater", "blowdown"))
            
            is_gas_source = any(x in source_sub for x in ("gas", "air"))
            is_gas_sink = any(x in sink_sub for x in ("gas", "air"))

            substance_compatible = (
                source_sub in sink_sub or 
                sink_sub in source_sub or
                (is_h2o_source and is_h2o_sink) or
                (is_gas_source and is_gas_sink)
            )
            
            # Second Law constraint check (Source temp must be >= Sink minimum temp)
            temp_compatible = source_stream.temperature_k >= sink["min_temperature_k"]
            
            if substance_compatible and temp_compatible:
                filtered_sinks.append(sink)

        if not filtered_sinks:
            logger.warning("No thermodynamically or chemically compatible sinks survived filtering.")
            return SymbioticMatchEvaluation(
                sink_facility="None",
                compatibility_score=0.0,
                estimated_exergy_recovered_kw=0.0,
                engineering_justification=(
                    "No viable symbiotic matches were found. All regional candidates either violated "
                    "the Second Law of Thermodynamics (requiring higher temperature feed than available) "
                    "or requested incompatible material substances."
                ),
                recommended_infrastructure="N/A"
            )

        # Step 2: Use Gemini to evaluate the compatible candidate list
        prompt = f"""
        You are the SymbioNet Systemic Optimization Agent, a world-class industrial ecology and thermodynamic systems designer.
        Your task is to select and evaluate the optimal industrial symbiotic match from the compatible candidates.

        AVAILABLE WASTE RESOURCE PROFILE (SOURCE):
        - Stream Name: {source_stream.name}
        - Substance: {source_stream.substance}
        - Mass Flow Rate: {source_stream.mass_flow_rate_kg_s} kg/s (SI Standardized)
        - Temperature: {source_stream.temperature_k} K (SI Standardized)
        - Specific Heat Capacity (cp): {cp} kJ/kg-K
        - Calculated Available Exergy (physical capacity to do work): {source_exergy} kW

        COMPATIBLE REGIONAL SINKS (FILTERED FOR THERMODYNAMIC COMPATIBILITY):
        {filtered_sinks}

        DECISION CRITERIA FOR THE LLM:
        1. Evaluate compatibility based on spatial proximity (distance_miles) and exergy transfer efficiency.
        2. Calculate the potential 'compatibility_score' from 0.0 to 100.0. Higher scores favor shorter distances and close alignment between required flow and available flow.
        3. Determine the 'estimated_exergy_recovered_kw': The actual useful thermal capacity that can be recovered (capped at the available source exergy, and scaled down if the sink requires less flow rate than the source).
        4. Provide an 'engineering_justification' justifying the match using thermodynamic reasoning (first/second law arguments, quality of heat).
        5. Recommend the specific 'recommended_infrastructure' needed to transport the stream (e.g. counterflow shell-and-tube heat exchanger, insulated steam pipes, recirculation pumps).
        """

        logger.info(f"Sending {len(filtered_sinks)} compatible sinks to Gemini for optimization analysis...")
        
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=SymbioticMatchEvaluation,
                temperature=0.1,  # Highly deterministic
            )
        )
        
        eval_result: SymbioticMatchEvaluation = response.parsed
        return eval_result
