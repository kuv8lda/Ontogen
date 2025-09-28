import tempfile, os, pathlib
import matplotlib
matplotlib.use('Agg')  # headless

def test_heatmap_smoke():
    # Arrange: create synthetic JSONL
    tmp = tempfile.TemporaryDirectory()
    jsonl = pathlib.Path(tmp.name) / 'synthetic.jsonl'
    steps = []
    for i in range(5):
        steps.append({
            'event': 'scenario.step',
            'scenario': 'smoke',
            'index': i,
            'state_before': {k: 0.5 for k in ['trust','valence','curiosity','arousal','mood']},
            'state_after': {k: 0.5 + 0.1*i if k != 'mood' else 0.5 for k in ['trust','valence','curiosity','arousal','mood']},
            'deltas': {},
            'expect_ok': True,
            'expect_violations': ['trust:min(0.6) (b=0.5 a=0.5 d=0.0)'] if i==2 else [],
            'tags': [],
        })
    with open(jsonl, 'w', encoding='utf-8') as f:
        for s in steps:
            f.write(str(s).replace("'", '"') + '\n')
    out_prefix = pathlib.Path(tmp.name) / 'smokeout'
    # Act
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
    from scripts.visualize.scenario_heatmap import main
    main(["--jsonl", str(jsonl), "--out", str(out_prefix)])
    # Assert
    assert (out_prefix.with_name(out_prefix.name + '_heatmap.png')).exists()
    assert (out_prefix.with_name(out_prefix.name + '_deltas.png')).exists()
    tmp.cleanup()
