import pytest
from unittest.mock import MagicMock
from src.agents.thermo_ingest import ThermodynamicIngestionAgent
from src.schemas import (
    BoilerLogExtraction,
    BoilerMetadata,
    WaterChemistry,
    StreamMeasurement
)

@pytest.fixture
def agent():
    """Fixture returning an uninitialized agent (mock key)."""
    return ThermodynamicIngestionAgent(api_key="mock_api_key")

def test_normalize_temperature(agent):
    """Test temperature conversion to Kelvin."""
    # Fahrenheit
    assert agent._normalize_temperature(32, "F") == 273.15
    assert agent._normalize_temperature(212, "°F") == 373.15
    # Celsius
    assert agent._normalize_temperature(0, "C") == 273.15
    assert agent._normalize_temperature(100, "°C") == 373.15
    # Kelvin
    assert agent._normalize_temperature(300, "K") == 300.0
    # Unknown fallback
    assert agent._normalize_temperature(300, "unknown") == 300.0

def test_normalize_pressure(agent):
    """Test pressure conversion to Pascals (Pa)."""
    # bar
    assert agent._normalize_pressure(1.0, "bar") == 100000.0
    # MPa
    assert agent._normalize_pressure(2.5, "MPa") == 2500000.0
    # kPa
    assert agent._normalize_pressure(100, "kPa") == 100000.0
    # psi
    assert pytest.approx(agent._normalize_pressure(14.6959, "psi"), rel=1e-3) == 101325.0
    # atm
    assert agent._normalize_pressure(1, "atm") == 101325.0
    # Pa
    assert agent._normalize_pressure(500, "Pa") == 500.0

def test_normalize_mass_flow(agent):
    """Test mass flow conversion to kg/s."""
    # t/h (metric tons per hour)
    assert pytest.approx(agent._normalize_mass_flow(3.6, "t/h"), abs=1e-5) == 1.0
    assert pytest.approx(agent._normalize_mass_flow(18.0, "tons/hr"), abs=1e-5) == 5.0
    # lb/h
    # 3600 lb/h = 1 lb/s = 0.45359237 kg/s. Agent rounds to 4 decimal places -> 0.4536
    assert pytest.approx(agent._normalize_mass_flow(3600, "lb/h"), abs=1e-5) == 0.4536
    # kg/h
    assert pytest.approx(agent._normalize_mass_flow(3600, "kg/h"), abs=1e-5) == 1.0
    # kg/s
    assert agent._normalize_mass_flow(2.5, "kg/s") == 2.5

def test_mass_balance_warnings(agent):
    """Test that mass balance warnings are generated when flows do not balance or operator mentions leaks."""
    metadata = BoilerMetadata(
        facility_name="Test Facility",
        facility_id="TEST-01",
        boiler_id="Boiler 1",
        date="2026-05-20",
        shift="Day",
        operator="Test Op",
        status="Normal"
    )
    
    chemistry = WaterChemistry(
        ph=9.8,
        tds_ppm=1500,
        silica_mg_l=10,
        phosphate_dosing_ml_min=50
    )
    
    # Balanced case (inflow = outflow)
    balanced_raw = BoilerLogExtraction(
        metadata=metadata,
        streams=[
            StreamMeasurement(
                name="Feedwater", substance="Water", direction="inflow",
                mass_flow_rate=36.0, mass_flow_unit="t/h",  # 10 kg/s
                temperature=100, temperature_unit="C",
                pressure=40, pressure_unit="bar", phase="Liquid"
            ),
            StreamMeasurement(
                name="Steam Out", substance="Steam", direction="outflow",
                mass_flow_rate=36.0, mass_flow_unit="t/h",  # 10 kg/s
                temperature=400, temperature_unit="C",
                pressure=38, pressure_unit="bar", phase="Vapor"
            )
        ],
        water_chemistry=chemistry,
        operator_comments="Everything running smoothly."
    )
    
    balanced_result = agent.standardize_and_validate(balanced_raw)
    assert balanced_result.mass_balance_net_diff_kg_s == 0.0
    assert balanced_result.mass_balance_error_percent == 0.0
    assert len(balanced_result.mass_balance_warnings) == 0

    # Unbalanced case (inflow > outflow)
    unbalanced_raw = BoilerLogExtraction(
        metadata=metadata,
        streams=[
            StreamMeasurement(
                name="Feedwater", substance="Water", direction="inflow",
                mass_flow_rate=36.0, mass_flow_unit="t/h",  # 10 kg/s
                temperature=100, temperature_unit="C",
                pressure=40, pressure_unit="bar", phase="Liquid"
            ),
            StreamMeasurement(
                name="Steam Out", substance="Steam", direction="outflow",
                mass_flow_rate=32.4, mass_flow_unit="t/h",  # 9 kg/s
                temperature=400, temperature_unit="C",
                pressure=38, pressure_unit="bar", phase="Vapor"
            )
        ],
        water_chemistry=chemistry,
        operator_comments="Operational log looks normal."
    )
    
    unbalanced_result = agent.standardize_and_validate(unbalanced_raw)
    assert unbalanced_result.mass_balance_net_diff_kg_s == 1.0 # 10 - 9 = 1 kg/s
    assert unbalanced_result.mass_balance_error_percent == 10.0
    assert len(unbalanced_result.mass_balance_warnings) == 1
    assert "Mass balance discrepancy detected" in unbalanced_result.mass_balance_warnings[0]

    # Leak warning in operator comments
    leak_raw = BoilerLogExtraction(
        metadata=metadata,
        streams=[
            StreamMeasurement(
                name="Feedwater", substance="Water", direction="inflow",
                mass_flow_rate=36.0, mass_flow_unit="t/h",
                temperature=100, temperature_unit="C",
                pressure=40, pressure_unit="bar", phase="Liquid"
            ),
            # Balanced flow, but operator logs a leak
            StreamMeasurement(
                name="Steam Out", substance="Steam", direction="outflow",
                mass_flow_rate=36.0, mass_flow_unit="t/h",
                temperature=400, temperature_unit="C",
                pressure=38, pressure_unit="bar", phase="Vapor"
            )
        ],
        water_chemistry=chemistry,
        operator_comments="Audible steam leak detected near the blowdown valve."
    )
    
    leak_result = agent.standardize_and_validate(leak_raw)
    assert len(leak_result.mass_balance_warnings) == 1
    assert "Operator notes indicate a physical leak" in leak_result.mass_balance_warnings[0]

def test_ingest_log_text_mocked(agent, mocker):
    """Test the complete ingestion logic using a mocked Gemini client response."""
    # Define mock extracted data
    mock_metadata = BoilerMetadata(
        facility_name="Apex Paper & Pulp Co.",
        facility_id="APEX-PP-04",
        boiler_id="Water-tube Steam Boiler #2",
        date="2026-05-20",
        shift="Night Shift",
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
            temperature=220,
            temperature_unit="F",
            pressure=45,
            pressure_unit="bar",
            phase="Liquid"
        ),
        StreamMeasurement(
            name="Main Steam Outlet Stream (MS-02)",
            substance="Superheated Steam",
            direction="outflow",
            mass_flow_rate=39.8,
            mass_flow_unit="t/h",
            temperature=725,
            temperature_unit="F",
            pressure=40,
            pressure_unit="bar",
            phase="Vapor"
        )
    ]
    
    mock_chemistry = WaterChemistry(
        ph=9.8,
        tds_ppm=2150,
        silica_mg_l=12.5,
        phosphate_dosing_ml_min=120
    )
    
    mock_extraction = BoilerLogExtraction(
        metadata=mock_metadata,
        streams=mock_streams,
        water_chemistry=mock_chemistry,
        operator_comments="Hissing steam leak heard near safety valve flange."
    )
    
    # Mock client generate_content call
    mock_response = MagicMock()
    mock_response.parsed = mock_extraction
    
    mock_models_client = MagicMock()
    mock_models_client.generate_content.return_value = mock_response
    
    mock_genai_client = MagicMock()
    mock_genai_client.models = mock_models_client
    
    # Set the client property to our mock (we set the private _client attribute directly to avoid property patching)
    agent._client = mock_genai_client
    
    log_text = "Mock operational log content..."
    result = agent.ingest_log_text(log_text)
    
    # Check that mock client was called correctly
    mock_models_client.generate_content.assert_called_once()
    
    # Assert values in standardized output
    assert result.metadata.facility_name == "Apex Paper & Pulp Co."
    assert result.metadata.status == "Warning"
    
    # Assert unit conversion checks
    # Feedwater (42.5 t/h = 11.8056 kg/s)
    # Steam Out (39.8 t/h = 11.0556 kg/s)
    assert pytest.approx(result.streams[0].mass_flow_rate_kg_s, abs=1e-3) == 11.8056
    assert pytest.approx(result.streams[1].mass_flow_rate_kg_s, abs=1e-3) == 11.0556
    
    # Feedwater Temp (220 °F = 377.59 K)
    assert pytest.approx(result.streams[0].temperature_k, abs=1e-2) == 377.59
    # Steam Temp (725 °F = 658.15 K)
    assert pytest.approx(result.streams[1].temperature_k, abs=1e-2) == 658.15
    
    # Feedwater Pressure (45 bar = 4,500,000 Pa)
    assert result.streams[0].pressure_pa == 4500000.0
    
    # Water chemistry check
    assert result.water_chemistry.ph == 9.8
    assert result.water_chemistry.tds_ppm == 2150
    
    # Mass balance checks
    # Net diff: 11.8056 - 11.0556 = 0.75 kg/s
    assert pytest.approx(result.mass_balance_net_diff_kg_s, abs=1e-3) == 0.75
    # Warning generated for leak comment
    assert len(result.mass_balance_warnings) >= 1
    assert "leak" in result.mass_balance_warnings[0] or "leak" in result.mass_balance_warnings[1]
