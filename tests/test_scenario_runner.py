import pathlib


def test_run_trust_recovery_basic():
    scenario_path = pathlib.Path(__file__).parent.parent / 'scenarios' / 'trust_recovery_basic.json'
    assert scenario_path.exists(), 'Sample scenario file must exist'
    from src.tools.scenario_runner import run_scenario
    summary = run_scenario(str(scenario_path))
    assert isinstance(summary, dict)
    for k in ('name', 'steps', 'violations_total', 'violations_keys', 'duration_ms'):
        assert k in summary, f'Missing key: {k}'
    assert summary['name'] == 'trust_recovery_basic'
    assert summary['steps'] >= 1
    assert isinstance(summary['violations_total'], int)
    assert isinstance(summary['violations_keys'], list)
    assert summary['duration_ms'] >= 0
