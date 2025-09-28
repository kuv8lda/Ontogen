"""Агрегация и интерактивный дашборд по batch_prefix_events.

Usage:
  python scripts/aggregate_prefix_dashboard.py --batch logs/batch_prefix_events_*.json

Генерирует:
  - logs/prefix_hits_per_step.csv
  - logs/prefix_events_timeseries.csv
  - logs/prefix_dashboard.html (Plotly)
"""
import sys
import json
import pandas as pd
import plotly.express as px
from pathlib import Path
import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--batch', type=str, required=True, help='Path to batch_prefix_events_*.json')
    args = parser.parse_args()
    batch_path = Path(args.batch)
    events = json.loads(batch_path.read_text(encoding='utf-8'))
    df = pd.DataFrame(events)

    # hits_per_step (по экспериментам)
    hits = df.groupby(['exp_name','step'])['hit'].sum().reset_index()
    hits_pivot = hits.pivot(index='step', columns='exp_name', values='hit').fillna(0)
    hits_pivot.to_csv(batch_path.parent/'prefix_hits_per_step.csv')

    # time-series: count событий по шагам и времени
    if 'line_index' in df:
        df['event_idx'] = df['line_index']
    else:
        df['event_idx'] = range(len(df))
    ts = df.groupby(['exp_name','step']).agg({'hit':'sum','event_idx':'min'}).reset_index()
    ts.to_csv(batch_path.parent/'prefix_events_timeseries.csv', index=False)

    # summary по экспериментам
    exp_summary = df.groupby('exp_name').agg({'hit':'sum','step':'nunique','event_idx':'count'}).reset_index()

    # Plotly dashboard
    fig1 = px.bar(hits, x='step', y='hit', color='exp_name', barmode='group', title='Prefix-match hits per step')
    fig2 = px.line(ts, x='step', y='hit', color='exp_name', title='Prefix-match hits time-series')
    fig3 = px.box(df, x='exp_name', y='hit', title='Распределение hit по экспериментам')
    fig4 = px.scatter(df, x='step', y='hit', color='exp_name', title='События prefix-match: step vs hit')

    # Сборка HTML
    html = '<html><head><title>Prefix-match Dashboard</title></head><body>'
    html += '<h1>Prefix-match Dashboard</h1>'
    html += '<h2>Hits per step</h2>' + fig1.to_html(full_html=False, include_plotlyjs='cdn')
    html += '<h2>Hits time-series</h2>' + fig2.to_html(full_html=False, include_plotlyjs=False)
    html += '<h2>Hits distribution (boxplot)</h2>' + fig3.to_html(full_html=False, include_plotlyjs=False)
    html += '<h2>Events scatter</h2>' + fig4.to_html(full_html=False, include_plotlyjs=False)
    html += '<h2>Experiment summary</h2>' + exp_summary.to_html(index=False)
    html += '</body></html>'
    out_html = batch_path.parent/'prefix_dashboard.html'
    out_html.write_text(html, encoding='utf-8')
    print(f"Dashboard saved: {out_html}")
    print(f"CSV hits per step: {batch_path.parent/'prefix_hits_per_step.csv'}")
    print(f"CSV timeseries: {batch_path.parent/'prefix_events_timeseries.csv'}")

if __name__ == '__main__':
    main()