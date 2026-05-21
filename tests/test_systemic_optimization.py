import pytest
import math
from unittest.mock import MagicMock

from src.agents.systemic_optimization import SystemicOptimizationAgent, DEFAULT_REGIONAL_SINKS
from src.schemas import StandardizedStream, SymbioticMatchEvaluation

@pytest.fixture
def agent():
    return SystemicOptimizationAgent(api_key="mock_api_key")

def test_select_cp_for_substance(agent):
    """Test selection of heat capacity based on stream substance."""
    assert agent.select_cp_for_substance("Superheated Steam") == 2.0
    assert agent.select_cp_for_substance("Combustion Air Intake") == 1.005
    assert agent.select_cp_for_substance("Flue Gas Exhaust") == 1.05
    assert agent.select_cp_for_substance("Treated Feedwater") == 4.184
    assert agent.select_cp_for_substance("Water") == 4.184

def test_calculate_thermal_exergy(agent):
    """Test thermal exergy calculations against known manual solutions."""
    # Test state: m_dot = 10 kg/s, T = 373.15 K, T0 = 298.15 K, cp = 4.184 kJ/kg-K
    # E_dot_x = 10 * 4.184 * ((373.15 - 298.15) - 298.15 * ln(373.15 / 298.15))
    # ln(373.15 / 298.15) = ln(1.251551) = 0.224382
    # 298.15 * 0.224382 = 66.8996
    # (75 - 66.8996) = 8.1004
    # exergy = 10 * 4.184 * 8.1004 = 338.92 kW
    exergy = agent.calculate_thermal_exergy(mass_flow=10.0, temp=373.15, temp_zero=298.15, cp=4.184)
    assert pytest.approx(exergy, abs=0.5) == 338.92

    # Test edge case: T <= T0 should return 0 exergy
    assert agent.calculate_thermal_exergy(mass_flow=10.0, temp=298.15) == 0.0
    assert agent.calculate_thermal_exergy(mass_flow=10.0, temp=250.0) == 0.0
    
    # Test edge case: mass_flow <= 0 should return 0 exergy
    assert agent.calculate_thermal_exergy(mass_flow=0.0, temp=373.15) == 0.0
    assert agent.calculate_thermal_exergy(mass_flow=-5.0, temp=373.15) == 0.0

def test_bigquery_fallback(agent, mocker):
    """Test that query_regional_sinks falls back gracefully to defaults on missing library/error."""
    # Ensure google.cloud.bigquery client raise an exception
    mocker.patch("google.cloud.bigquery.Client", side_effect=Exception("No credentials found"))
    sinks = agent.query_regional_sinks()
    assert sinks == DEFAULT_REGIONAL_SINKS

def test_bigquery_success(agent, mocker):
    """Test that query_regional_sinks maps rows properly when BigQuery succeeds."""
    mock_row_1 = MagicMock()
    mock_row_1.facility_name = "Mock Greenhouse"
    mock_row_1.industry_type = "Agriculture"
    mock_row_1.distance_miles = 2.5
    mock_row_1.required_substance = "Water"
    mock_row_1.min_temperature_k = 320.0
    mock_row_1.required_flow_kg_s = 5.0

    mock_results = [mock_row_1]
    
    mock_query_job = MagicMock()
    mock_query_job.result.return_value = mock_results
    
    mock_bq_client = MagicMock()
    mock_bq_client.query.return_value = mock_query_job
    
    mocker.patch("google.cloud.bigquery.Client", return_value=mock_bq_client)
    
    sinks = agent.query_regional_sinks()
    assert len(sinks) == 1
    assert sinks[0]["facility_name"] == "Mock Greenhouse"
    assert sinks[0]["distance_miles"] == 2.5
    assert sinks[0]["min_temperature_k"] == 320.0

def test_thermodynamic_filtering(agent):
    """Test that Second Law violations and substance mismatches are correctly filtered out."""
    # High-temperature steam stream
    steam_stream = StandardizedStream(
        name="Steam Stream",
        substance="Superheated Steam",
        direction="outflow",
        mass_flow_rate_kg_s=5.0,
        temperature_k=650.0,
        pressure_pa=4000000.0,
        phase="Vapor"
    )
    
    # Low-temperature liquid stream
    liquid_stream = StandardizedStream(
        name="Blowdown Stream",
        substance="High-TDS Boiler Water",
        direction="outflow",
        mass_flow_rate_kg_s=0.4167,
        temperature_k=350.0, # Cooler stream
        pressure_pa=100000.0,
        phase="Liquid"
    )

    sinks = [
        # Thermodynamically compatible with both
        {
            "facility_name": "District Heating Grid",
            "industry_type": "District Heating",
            "distance_miles": 1.2,
            "required_substance": "Treated Feedwater",
            "min_temperature_k": 320.0,
            "required_flow_kg_s": 2.5
        },
        # Thermodynamically incompatible with liquid_stream (requires 450 K, stream is 350 K)
        {
            "facility_name": "Refinery Pre-heater",
            "industry_type": "Biofuels",
            "distance_miles": 4.8,
            "required_substance": "High-TDS Boiler Water",
            "min_temperature_k": 450.0,
            "required_flow_kg_s": 1.0
        }
    ]

    # Mock the LLM call to return a dummy evaluation so we can isolate filtering
    mock_eval = SymbioticMatchEvaluation(
        sink_facility="District Heating Grid",
        compatibility_score=85.0,
        estimated_exergy_recovered_kw=50.0,
        engineering_justification="Thermodynamically feasible.",
        recommended_infrastructure="Heat Exchanger"
    )
    
    agent._client = MagicMock()
    mock_response = MagicMock()
    mock_response.parsed = mock_eval
    agent._client.models.generate_content.return_value = mock_response

    # Test Steam Stream evaluation (should check both sinks since 650 K >= 320 K and 650 K >= 450 K)
    # Note: "Superheated Steam" is compatible with "Treated Feedwater" (both are water/steam loops) and "High-TDS Boiler Water"
    agent.find_optimal_symbiotic_match(steam_stream, sinks)
    # Get argument passed to generate_content
    prompt_sent = agent.client.models.generate_content.call_args[1]["contents"]
    assert "District Heating Grid" in prompt_sent
    assert "Refinery Pre-heater" in prompt_sent

    # Reset mock
    agent.client.models.generate_content.reset_mock()

    # Test Liquid Stream evaluation (should exclude Refinery Pre-heater because min_temperature_k=450 > 350 K stream temp)
    agent.find_optimal_symbiotic_match(liquid_stream, sinks)
    prompt_sent_2 = agent.client.models.generate_content.call_args[1]["contents"]
    assert "District Heating Grid" in prompt_sent_2
    assert "Refinery Pre-heater" not in prompt_sent_2

def test_no_compatible_sinks(agent):
    """Test that a zero exergy/incompatible result is returned if no sinks match."""
    cold_stream = StandardizedStream(
        name="Cool Water",
        substance="Water",
        direction="outflow",
        mass_flow_rate_kg_s=1.0,
        temperature_k=290.0, # Below T0 (298.15 K) and below all min temperatures
        pressure_pa=100000.0,
        phase="Liquid"
    )
    
    result = agent.find_optimal_symbiotic_match(cold_stream, DEFAULT_REGIONAL_SINKS)
    assert result.sink_facility == "None"
    assert result.compatibility_score == 0.0
    assert result.estimated_exergy_recovered_kw == 0.0
    assert "No viable symbiotic matches were found" in result.engineering_justification
