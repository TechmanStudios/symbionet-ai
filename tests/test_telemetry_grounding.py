import pytest
import time
import math
from src.telemetry_grounding import SymbioNetTelemetryCore, AgentExecutionLog, OperationalTelemetryReport

@pytest.fixture
def telemetry_core():
    return SymbioNetTelemetryCore(facility_id="APEX-PP-04")

def test_log_agent_step(telemetry_core):
    """Test that agent step metrics are logged correctly."""
    start_time = time.time() - 1.5  # Simulate 1.5 seconds elapsed
    
    telemetry_core.log_agent_step(
        name="Thermodynamic Ingestion Agent",
        start_time=start_time,
        iterations=1,
        tokens=412,
        status="Success"
    )
    
    assert len(telemetry_core.execution_logs) == 1
    log = telemetry_core.execution_logs[0]
    assert isinstance(log, AgentExecutionLog)
    assert log.agent_name == "Thermodynamic Ingestion Agent"
    assert log.duration_seconds >= 1.5
    assert log.iterations_required == 1
    assert log.tokens_consumed == 412
    assert log.status == "Success"

def test_calculate_seasonal_exergy_and_revenue(telemetry_core):
    """Test seasonal exergy and platform fee calculations."""
    mass_flow = 0.4167
    stream_temp = 523.15
    base_savings_rate = 0.07
    
    result = telemetry_core.calculate_seasonal_exergy_and_revenue(
        mass_flow=mass_flow,
        stream_temp=stream_temp,
        base_savings_rate=base_savings_rate
    )
    
    assert "breakdown" in result
    assert "total" in result
    
    breakdown = result["breakdown"]
    total = result["total"]
    
    # Assert all target operational months are present
    assert set(breakdown.keys()) == {"May_2026", "June_2026", "July_2026", "August_2026"}
    
    # Check exergy math correctness for a single month (May_2026, dead state = 288.15 K)
    t_zero = 288.15
    cp_water = 4.184
    hours_per_month = 730
    success_fee_margin = 0.15
    
    specific_exergy = (stream_temp - t_zero) - (t_zero * math.log(stream_temp / t_zero))
    exergy_kw = mass_flow * cp_water * specific_exergy
    expected_savings = exergy_kw * hours_per_month * base_savings_rate
    expected_fee = round(expected_savings * success_fee_margin, 2)
    
    assert breakdown["May_2026"] == expected_fee
    
    # Verify stream temperature below or equal to dead state results in 0 revenue
    cold_result = telemetry_core.calculate_seasonal_exergy_and_revenue(
        mass_flow=1.0,
        stream_temp=280.15,  # lower than any dead state
        base_savings_rate=0.07
    )
    for month in cold_result["breakdown"]:
        assert cold_result["breakdown"][month] == 0.0
    assert cold_result["total"] == 0.0

def test_compile_final_submission_telemetry(telemetry_core):
    """Test compilation of the compliance report."""
    telemetry_core.log_agent_step(
        name="Ingestion Agent",
        start_time=time.time(),
        iterations=1,
        tokens=100,
        status="Success"
    )
    
    report = telemetry_core.compile_final_submission_telemetry(target_sink="Apex Regional Sinks")
    
    assert isinstance(report, OperationalTelemetryReport)
    assert report.target_facility_id == "APEX-PP-04"
    assert len(report.agent_logs) == 1
    assert report.agent_logs[0].agent_name == "Ingestion Agent"
    assert report.timestamp.endswith("Z")
