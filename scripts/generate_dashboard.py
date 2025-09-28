"""Generate an interactive HTML dashboard (Plotly) from batch prefix events and annotated CSV.

Outputs `logs/dashboard_<ts>.html` and copies to each `logs/exp_*/analysis/`.
"""
from pathlib import Path
import json
from datetime import datetime, timezone
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def find_latest_batch_events(root: Path):
    files = sorted(root.glob('batch_prefix_events_*.json'))
    return files[-1] if files else None


def find_latest_annotated(root: Path):
    files = sorted(root.glob('analysis_*/annotated.csv'))
    return files[-1] if files else None


def make_dashboard(batch_file: Path, annotated_csv: Path, out_html: Path):
    events = json.loads(batch_file.read_text(encoding='utf-8'))
    df_e = pd.DataFrame(events)
    df_a = pd.read_csv(annotated_csv)

    # simple visuals: hits per exp (bar), hits per step heatmap, scatter response_len vs prefix
    fig = go.Figure()

    # hits per exp
    hits_per_exp = df_e.groupby('exp_name')['hit'].sum().reset_index()
    fig.add_trace(go.Bar(x=hits_per_exp['exp_name'], y=hits_per_exp['hit'], name='Total hits per exp'))

    # add scatter subplot
    scatter = px.scatter(df_a, x='response_len', y='prefix_match_count', color='gen_temperature', hover_data=['step','response','novelty'])

    # produce a small combined html
    with open(out_html, 'w', encoding='utf-8') as f:
        f.write(f"<h1>Ontogen Prefix-match Dashboard - {datetime.now(timezone.utc).isoformat()}Z</h1>\n")
        f.write('<h2>Total hits per experiment</h2>')
        f.write(fig.to_html(full_html=False, include_plotlyjs='cdn'))
        f.write('<h2>Response length vs prefix_match_count (scatter)</h2>')
        f.write(scatter.to_html(full_html=False, include_plotlyjs=False))


def copy_to_experiments(out_html: Path):
    root = Path('logs')
    for exp in root.glob('exp_*'):
        dest = exp / 'analysis' / out_html.name
        dest.parent.mkdir(exist_ok=True)
        try:
            dest.write_bytes(out_html.read_bytes())
        except Exception as e:
            print(f"Warning: could not copy dashboard to {dest}: {e}")


def main():
    root = Path('logs')
    batch = find_latest_batch_events(root)
    annotated = find_latest_annotated(root)
    if not batch or not annotated:
        print('Need both batch_prefix_events_*.json and analysis_*/annotated.csv')
        return
    ts = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    out = root / f'dashboard_{ts}.html'
    make_dashboard(batch, annotated, out)
    copy_to_experiments(out)
    print(f'Wrote dashboard {out} and copied to experiments')


if __name__ == '__main__':
    main()
