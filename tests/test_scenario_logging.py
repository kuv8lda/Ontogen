import json, pathlib, os, glob

def test_scenario_jsonl_logging(tmp_path):
    # Ensure log dir isolated
    log_dir = tmp_path / 'scenelogs'
    os.environ['ONT_SCENARIO_JSONL_DIR'] = str(log_dir)
    os.environ['ONT_SCENARIO_JSONL'] = '1'
    scenario_path = pathlib.Path(__file__).parent.parent / 'scenarios' / 'trust_recovery_basic.json'
    from src.tools.scenario_runner import run_scenario
    summary = run_scenario(str(scenario_path))
    assert 'jsonl_path' in summary, 'Summary must include jsonl_path when logging enabled'
    jsonl_file = pathlib.Path(summary['jsonl_path'])
    assert jsonl_file.exists(), 'JSONL file should be created'
    lines = jsonl_file.read_text(encoding='utf-8').strip().splitlines()
    assert any('scenario.step' in l for l in lines), 'At least one scenario.step event expected'
    assert any('scenario.summary' in l for l in lines), 'scenario.summary line expected'
    # Basic schema check
    first = json.loads(lines[0])
    assert first.get('event') == 'scenario.step'
    assert 'state_after' in first
