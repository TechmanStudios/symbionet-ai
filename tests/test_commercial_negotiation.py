import pytest
from unittest.mock import MagicMock

from src.agents.commercial_negotiation import CommercialNegotiationAgent
from src.schemas import SymbioticMatchEvaluation, B2BOutreachProposal, FinancialProjections

@pytest.fixture
def agent():
    return CommercialNegotiationAgent(api_key="mock_api_key")

def test_compute_logistics_economics(agent):
    """Test deterministic economics calculations for standard inputs."""
    # Test values from ar2.md specs: 4.8 miles, 100 kW exergy
    econ = agent.compute_logistics_economics(distance_miles=4.8, exergy_kw=100.0)
    assert econ["capex"] == 909000.0
    assert econ["annual_savings"] == 56000.0
    assert econ["payback_years"] == 16.23

    # Test edge case: zero exergy (should result in 99.0 years payback)
    econ_zero = agent.compute_logistics_economics(distance_miles=1.0, exergy_kw=0.0)
    assert econ_zero["annual_savings"] == 0.0
    assert econ_zero["payback_years"] == 99.0

def test_generate_commercial_proposal_with_dict(agent):
    """Test proposal generation accepting dict match data and utilizing the mocked LLM."""
    match_dict = {
        "sink_facility": "EcoFuel Refinery Pre-heater Unit",
        "compatibility_score": 88.5,
        "estimated_exergy_recovered_kw": 100.0,
        "engineering_justification": "Fluid match and Second Law compliant.",
        "recommended_infrastructure": "Shell-and-tube heat exchanger"
    }

    mock_projections = FinancialProjections(
        estimated_capex_usd=909000.0,
        annual_savings_usd=56000.0,
        payback_period_years=16.23
    )
    mock_proposal = B2BOutreachProposal(
        proposal_title="Thermal Integration Case",
        financials=mock_projections,
        executive_summary="Summary text.",
        pitch_email_body="Email body."
    )

    agent._client = MagicMock()
    mock_response = MagicMock()
    mock_response.parsed = mock_proposal
    agent._client.models.generate_content.return_value = mock_response

    # Generate proposal
    proposal = agent.generate_commercial_proposal(match_dict, distance_miles=4.8)

    assert proposal.proposal_title == "Thermal Integration Case"
    assert proposal.financials.estimated_capex_usd == 909000.0
    assert proposal.financials.payback_period_years == 16.23
    
    # Assert correct parameters were passed to the model
    prompt_sent = agent._client.models.generate_content.call_args[1]["contents"]
    assert "EcoFuel Refinery Pre-heater Unit" in prompt_sent
    assert "$909000.0" in prompt_sent
    assert "909000.0" in prompt_sent

def test_generate_commercial_proposal_with_object(agent):
    """Test proposal generation accepting SymbioticMatchEvaluation schema object."""
    match_obj = SymbioticMatchEvaluation(
        sink_facility="Northern Cryo-Vaporizer Node",
        compatibility_score=72.0,
        estimated_exergy_recovered_kw=296.8,
        engineering_justification="Vaporizer thermodynamic compliance.",
        recommended_infrastructure="Condensing heat exchanger"
    )

    mock_proposal = B2BOutreachProposal(
        proposal_title="Cryo integration",
        financials=FinancialProjections(
            estimated_capex_usd=1161000.0,
            annual_savings_usd=166208.0,
            payback_period_years=6.98
        ),
        executive_summary="Executive summary.",
        pitch_email_body="Email pitch."
    )

    agent._client = MagicMock()
    mock_response = MagicMock()
    mock_response.parsed = mock_proposal
    agent._client.models.generate_content.return_value = mock_response

    # Distance 6.2 miles -> capex = 6.2 * 180000 + 45000 = 1116000 + 45000 = 1161000
    proposal = agent.generate_commercial_proposal(match_obj, distance_miles=6.2)

    assert proposal.proposal_title == "Cryo integration"
    assert proposal.financials.estimated_capex_usd == 1161000.0

    prompt_sent = agent._client.models.generate_content.call_args[1]["contents"]
    assert "Northern Cryo-Vaporizer Node" in prompt_sent
    assert "$1161000.0" in prompt_sent


def test_audit_project_viability(agent):
    """Test auditing project viability with mocked Gemini API."""
    from src.schemas import ReflectionCritique
    mock_critique = ReflectionCritique(
        is_viable=False,
        hurdle_critique="Payback is 16.23 years, exceeding 5.0 years.",
        suggested_constraints="Reduce search radius to 2.0 miles."
    )
    
    agent._client = MagicMock()
    mock_response = MagicMock()
    mock_response.parsed = mock_critique
    agent._client.models.generate_content.return_value = mock_response

    critique = agent.audit_project_viability({
        "estimated_capex_usd": 909000.0,
        "annual_savings_usd": 56000.0,
        "payback_period_years": 16.23
    })

    assert critique.is_viable is False
    assert "16.23" in critique.hurdle_critique
    assert "2.0 miles" in critique.suggested_constraints

    prompt_sent = agent._client.models.generate_content.call_args[1]["contents"]
    assert "909000.0" in prompt_sent
    assert "16.23" in prompt_sent
    assert "SymbioNet Internal Financial Auditor" in prompt_sent


def test_execute_autonomous_reflection_loop_simulation(agent):
    """Test the simulation mode of execute_autonomous_reflection_loop to verify logic flow."""
    from run_pipeline import execute_autonomous_reflection_loop
    from src.agents.systemic_optimization import SystemicOptimizationAgent
    from src.schemas import StandardizedStream
    
    optimizer = SystemicOptimizationAgent()
    
    stream = StandardizedStream(
        name="Continuous Blowdown Stream (BD-03)",
        substance="High-TDS Boiler Water",
        direction="outflow",
        mass_flow_rate_kg_s=0.42,
        temperature_k=523.15,
        pressure_pa=4200000.0,
        phase="Liquid"
    )
    
    sinks = [
        {
            "facility_name": "EcoFuel Refinery Pre-heater Unit",
            "industry_type": "Biofuels Refinery",
            "distance_miles": 4.8,
            "required_substance": "High-TDS Boiler Water",
            "min_temperature_k": 450.0,
            "required_flow_kg_s": 1.0
        },
        {
            "facility_name": "Apex Municipal District Heating Grid",
            "industry_type": "District Heating",
            "distance_miles": 1.2,
            "required_substance": "Treated Feedwater",
            "min_temperature_k": 350.0,
            "required_flow_kg_s": 2.5
        }
    ]
    
    # Run the loop in simulation mode (use_api=False)
    result = execute_autonomous_reflection_loop(
        stream=stream,
        sinks=sinks,
        optimizer=optimizer,
        negotiator=agent,
        use_api=False,
        max_iterations=3
    )
    
    assert result is not None
    assert result["iteration"] == 2
    assert result["match"].sink_facility == "Apex Municipal District Heating Grid"
    assert result["economics"]["capex"] == 261000.0 # 1.2 * 180k + 45k = 261k
    assert result["economics"]["payback_years"] == 4.66

