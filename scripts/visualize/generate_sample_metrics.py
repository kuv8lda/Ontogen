"""Generate a sample logs/metrics.csv with realistic columns so visualization can be tested.

Run:
  python scripts/visualize/generate_sample_metrics.py

This creates/overwrites logs/metrics.csv with N synthetic rows.
"""
import os
import csv
import random
from datetime import datetime, timedelta
import json
import logging
try:
    from src.core.logging_bootstrap import get_logger as _get_struct_logger  # type: ignore
    _log = _get_struct_logger()
except Exception:  # pragma: no cover
    _log = logging.getLogger('ontogen.generate_sample_metrics')

OUT = os.path.join(os.getcwd(), 'logs', 'metrics.csv')
os.makedirs(os.path.dirname(OUT), exist_ok=True)

HEADER = ['timestamp','novelty','novelty_source','sentiment','trust','valence','curiosity','surprise','surprise_source','retrieved_count','retrieved_ids','gen_params']

N = 400
start = datetime.now() - timedelta(hours=2)
rows = []
for i in range(N):
    t = start + timedelta(seconds=30*i + random.randint(-5,5))
    novelty = max(0.0, min(1.0, random.gauss(0.25, 0.12)))
    sentiment = max(-1.0, min(1.0, random.gauss(0.1, 0.4)))
    trust = max(0.0, min(1.0, 0.5 + 0.05*random.gauss(0,1) + 0.1*(novelty-0.25)))
    valence = max(0.0, min(1.0, 0.5 + 0.2*sentiment))
    curiosity = max(0.0, min(1.0, 0.4 + novelty*0.4 + random.gauss(0,0.05)))
    surprise = max(0.0, min(1.0, random.gauss(0.05 + novelty*0.2, 0.08)))
    novelty_source = random.choice(['tfidf','semantic','brain_embed','tfidf'])
    surprise_source = random.choice(['llama_cpp','transformers','heuristic','none'])
    retrieved_count = random.choice([0,1,2,3])
    retrieved_ids = []
    for j in range(retrieved_count):
        retrieved_ids.append(f"mem-{random.randint(1000,9999)}")
    gen_params = {
        'temperature': round(max(0.1, min(1.4, 0.7 + (1-novelty)*0.2 + random.gauss(0,0.05))),3),
        'top_p': round(max(0.1, min(1.0, 0.9 - curiosity*0.2 + random.gauss(0,0.02))),3),
        'top_k': int(max(0, min(50, int(40 - novelty*10 + random.randint(-3,3)))))
    }
    rows.append([
        t.isoformat(),
        round(novelty,4),
        novelty_source,
        round(sentiment,4),
        round(trust,4),
        round(valence,4),
        round(curiosity,4),
        round(surprise,4),
        surprise_source,
        retrieved_count,
        json.dumps(retrieved_ids, ensure_ascii=False),
        json.dumps(gen_params, ensure_ascii=False)
    ])

with open(OUT, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(HEADER)
    w.writerows(rows)

_log.info('metrics.sample.generated', path=OUT, rows=N)
