import logging
from typing import Any, Dict

from google import genai
from google.genai import types

from src import config
from src.schemas import (
    SymbioticMatchEvaluation,
    FinancialProjections,
    B2BOutreachProposal,
    ReflectionCritique
)

logger = logging.getLogger(__name__)

class CommercialNegotiationAgent:
    """
    Commercial Negotiation Agent
    Translates physical exergy recovery matches into financial projections and ROI metrics,
    then uses Gemini to write investment-grade B2B business proposals and plant-manager email drafts.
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

    def compute_logistics_economics(self, distance_miles: float, exergy_kw: float) -> Dict[str, float]:
        """
        Deterministically calculates base project economics to anchor the LLM prompt.
        - CapEx: $180k/mile for insulated thermal piping + $45k heat exchanger installation.
        - Savings: Recovered exergy (kW) * 8000 operational hours * $0.07/kWh utility replacement cost.
        - Payback: CapEx / Annual Savings.
        """
        PIPE_COST_PER_MILE = 180000.0
        HOURS_PER_YEAR = 8000.0
        UTILITY_COST_PER_KWH = 0.07
        HEX_INSTALLATION_COST = 45000.0

        capex = round((distance_miles * PIPE_COST_PER_MILE) + HEX_INSTALLATION_COST, 2)
        annual_savings = round(exergy_kw * HOURS_PER_YEAR * UTILITY_COST_PER_KWH, 2)
        payback = round(capex / annual_savings, 2) if annual_savings > 0 else 99.0

        return {
            "capex": capex,
            "annual_savings": annual_savings,
            "payback_years": payback
        }

    def generate_commercial_proposal(self, match_data: Any, distance_miles: float) -> B2BOutreachProposal:
        """
        Ingests the exergy match, computes baseline logistics economics, and prompts
        Gemini to structure an ROI-driven B2B outreach prospectus.
        """
        if hasattr(match_data, "model_dump"):
            match_dict = match_data.model_dump()
        elif isinstance(match_data, dict):
            match_dict = match_data
        else:
            match_dict = dict(match_data)

        # Run deterministic calculations
        econ = self.compute_logistics_economics(
            distance_miles=distance_miles,
            exergy_kw=match_dict.get("estimated_exergy_recovered_kw", 0.0)
        )

        prompt = f"""
        You are the SymbioNet Commercial Negotiation Agent, an expert in industrial project finance and corporate sustainability business development.

        Your task is to transform a verified thermodynamic match into a compelling, professional B2B business proposal.

        THERMODYNAMIC MATCH PROSPECTUS:
        - Target Sink Facility: {match_dict.get('sink_facility')}
        - Compatibility Score: {match_dict.get('compatibility_score')}%
        - Exergy Recovered: {match_dict.get('estimated_exergy_recovered_kw')} kW
        - Engineering Justification: {match_dict.get('engineering_justification')}
        - Hardware Required: {match_dict.get('recommended_infrastructure')}

        DETERMINISTIC FINANCIAL BASELINES:
        - Estimated Infrastructure CapEx: ${econ['capex']} USD
        - Estimated Annual Utility Savings: ${econ['annual_savings']} USD
        - Payback Period: {econ['payback_years']} years

        TONE & STYLE RULES:
        1. Focus heavily on financial return on investment (ROI) and resource resilience.
        2. Avoid fluff or generic environmental jargon; talk in terms of utility cost reductions and infrastructure stability.
        3. The email body must be ready to send to a busy Plant Operations Manager.
        """

        logger.info(f"Generating B2B outreach proposal for {match_dict.get('sink_facility')}...")

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=B2BOutreachProposal,
                temperature=0.2
            )
        )

        proposal_result: B2BOutreachProposal = response.parsed
        return proposal_result

    def audit_project_viability(self, financials: Dict[str, float]) -> ReflectionCritique:
        """
        Evaluates the project financials using the Gemini API acting as a strict
        internal corporate investment reviewer.
        """
        prompt = f"""
        You are the SymbioNet Internal Financial Auditor. Your job is to strictly protect capital.
        Review the following calculated project financials:
        - Estimated CapEx: ${financials.get('estimated_capex_usd', 0.0)} USD
        - Annual Savings: ${financials.get('annual_savings_usd', 0.0)} USD
        - Simple Payback Period: {financials.get('payback_period_years', 99.0)} years
          
        CRITICAL INDUSTRIAL RULE:
        If the payback period is greater than 5.0 years, you MUST reject the project (is_viable = False).
        Provide an engineering and logistical suggestion on how the matching agent can adjust its 
        parameters (e.g., reducing search radius, looking for higher exergy matches).
        """
        
        logger.info("Auditing project financial viability with Gemini...")
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ReflectionCritique,
                temperature=0.0  # Deterministic auditing
            )
        )
        critique_result: ReflectionCritique = response.parsed
        return critique_result

