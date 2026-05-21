from pydantic import BaseModel, Field
from typing import List, Optional

class StreamMeasurement(BaseModel):
    """Represents a raw measurement of a process stream from the logs."""
    name: str = Field(description="Name or identifier of the stream, e.g., Feedwater Inlet Stream (FW-01).")
    substance: str = Field(description="Chemical or material composition, e.g., Treated Feedwater, Superheated Steam, Flue Gas, Pulverized Coal.")
    direction: str = Field(description="Direction of stream relative to the boiler system boundary: 'inflow' or 'outflow'.")
    mass_flow_rate: float = Field(description="Value of the mass flow rate.")
    mass_flow_unit: str = Field(description="Unit of mass flow rate, e.g., t/h, kg/s, lb/h.")
    temperature: float = Field(description="Value of the stream temperature.")
    temperature_unit: str = Field(description="Unit of temperature, e.g., °F, °C, K, F, C.")
    pressure: float = Field(description="Value of the stream pressure.")
    pressure_unit: str = Field(description="Unit of pressure, e.g., bar, MPa, psi, kPa, atm.")
    phase: str = Field(description="Physical state of the stream, e.g., Liquid, Vapor, Gaseous, Solid.")

class WaterChemistry(BaseModel):
    """Represents water quality and chemical dosing metrics from logs."""
    ph: float = Field(description="pH level of the boiler water.")
    tds_ppm: float = Field(description="Total Dissolved Solids in parts per million.")
    silica_mg_l: float = Field(description="Silica concentration in mg/L.")
    phosphate_dosing_ml_min: float = Field(description="TSP or phosphate treatment dosing rate in mL/min.")

class BoilerMetadata(BaseModel):
    """Represents system information, location, and operational shift metadata."""
    facility_name: str = Field(description="Name of the manufacturing or industrial facility.")
    facility_id: str = Field(description="Unique ID of the facility, e.g., APEX-PP-04.")
    boiler_id: str = Field(description="Identifier for the specific boiler unit, e.g., Boiler #2.")
    date: str = Field(description="Log record date.")
    shift: str = Field(description="Operational shift identifier.")
    operator: str = Field(description="Name of the shift operator.")
    status: str = Field(description="Overall operating status: 'Normal', 'Warning', or 'Critical'.")

class BoilerLogExtraction(BaseModel):
    """The root schema for structured JSON data extracted from raw logs by the Gemini API."""
    metadata: BoilerMetadata
    streams: List[StreamMeasurement] = Field(description="All process inflow and outflow streams.")
    water_chemistry: WaterChemistry
    operator_comments: str = Field(description="Concatenated mechanical observations and operational comments from the operator.")


# --- Downstream Standardized Schemas (SI Units) ---

class StandardizedStream(BaseModel):
    """Represents a stream with its physical properties standardized to SI units."""
    name: str
    substance: str
    direction: str
    mass_flow_rate_kg_s: float = Field(description="Mass flow rate standardized to kg/s.")
    temperature_k: float = Field(description="Temperature standardized to Kelvin.")
    pressure_pa: float = Field(description="Pressure standardized to Pascals.")
    phase: str

class StandardizedBoilerLog(BaseModel):
    """Standardized profile ready for mass-balance validation and exergy calculations."""
    metadata: BoilerMetadata
    streams: List[StandardizedStream]
    water_chemistry: WaterChemistry
    mass_balance_net_diff_kg_s: float = Field(description="Net flow rate difference (sum(in) - sum(out)) in kg/s.")
    mass_balance_error_percent: float = Field(description="Discrepancy error percentage relative to total inflow.")
    mass_balance_warnings: List[str] = Field(description="Any warnings generated if mass flow is unbalanced.")
    operator_comments: str


class SymbioticMatchEvaluation(BaseModel):  
    sink_facility: str = Field(description="Name of the optimal matched sink facility.")  
    compatibility_score: float = Field(description="Score from 0.0 to 100.0 evaluating physics and geographic fit.")  
    estimated_exergy_recovered_kw: float = Field(description="Calculated useful power transferred in kilowatts.")  
    engineering_justification: str = Field(description="Detailed physical analysis of temperatures, constraints, and entropy matching.")  
    recommended_infrastructure: str = Field(description="Required industrial hardware (e.g., shell-and-tube heat exchanger, vacuum jacketed piping).")

class FinancialProjections(BaseModel):  
    estimated_capex_usd: float = Field(description="Estimated capital expenditure for pipeline and heat exchangers.")  
    annual_savings_usd: float = Field(description="Estimated annual utility savings for the sink facility.")  
    payback_period_years: float = Field(description="Simple payback period (CapEx / Annual Savings).")

class B2BOutreachProposal(BaseModel):  
    proposal_title: str = Field(description="Compelling, ROI-focused title for the industrial partnership.")  
    financials: FinancialProjections  
    executive_summary: str = Field(description="A concise summary showing the economic and thermodynamic symbiosis.")  
    pitch_email_body: str = Field(description="A professional, high-conversion outreach email tailored for plant managers.")


class ReflectionCritique(BaseModel):
    is_viable: bool = Field(description="True if the project clears the financial hurdle rate (payback period <= 5.0 years).")
    hurdle_critique: str = Field(description="Detailed reason for rejection if financial parameters are poor.")
    suggested_constraints: str = Field(description="Explicit physical direction for the next matching iteration (e.g., restrict radius or exclude current sink).")


