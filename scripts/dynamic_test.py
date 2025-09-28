#!/usr/bin/env python3
"""Non-interactive dynamic behavior test for Ontogen.

Runs a short scenario of caretaker inputs and prints:
- observation used
- retrieved memories
- model response
- internal_state before/after

Useful to validate dynamic changes without manual input.
"""
import os
import sys
import time
import csv
import datetime
import pathlib

# ensure project root in sys.path
proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)
# Also add src/core to sys.path so legacy imports like `from environment import World` work
core_path = os.path.abspath(os.path.join(proj_root, 'src', 'core'))
if core_path not in sys.path:
    sys.path.insert(0, core_path)

from src.core.core import OntogenSystem


def build_memory_context(system, full_observation):
    relevant_memories = system.memory.retrieve_memories(
        query_text=full_observation,
        n_results=3,
        where={"type": {"$nin": ["reflection", "safe_reflection"]}}
    )
    parts = []
    seen = set()
    for mem in relevant_memories:
        text = (mem.get('text') or '').strip()
        if not text:
            continue
        key = text[:120]
        if key in seen:
            continue
        seen.add(key)
        parts.append(key + ("..." if len(text) > 120 else ""))
        if len(parts) >= 3:
            break
    return "\n".join(parts), relevant_memories


def run_scenario(inputs):
    system = OntogenSystem()
    print("\nStarting dynamic test scenario...\n")
    # Prepare CSV logging
    logs_dir = os.path.join(proj_root, 'logs')
    pathlib.Path(logs_dir).mkdir(parents=True, exist_ok=True)
    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    csv_path = os.path.join(logs_dir, f'dynamic_test_{ts}.csv')
    csv_file = open(csv_path, 'w', newline='', encoding='utf-8')
    csv_writer = csv.DictWriter(csv_file, fieldnames=[
        'timestamp', 'step', 'utter', 'response',
        'retrieved_ids', 'retrieved_count', 'gen_params',
        'arousal_before', 'arousal_after', 'trust_before', 'trust_after', 'valence_before', 'valence_after', 'curiosity_before', 'curiosity_after',
        'sentiment', 'novelty', 'novelty_source', 'surprise', 'surprise_source', 'surprise_available', 'surprise_reason',
        'prefix_match_count', 'prefix_snippet',
        'gen_max_new_tokens', 'gen_top_k', 'gen_top_p', 'gen_temperature', 'gen_repeat_penalty'
    ])
    csv_writer.writeheader()

    for i, utter in enumerate(inputs, 1):
        print("\n--- STEP %d ---" % i)
        obs = system.world.get_observation('ontogen')
        full_obs = obs + f"\nВоспитатель говорит: {utter}"
        print("Observation:", obs)
        memory_context, retrieved = build_memory_context(system, full_obs)
        print(f"Retrieved {len(retrieved)} memories (first 2 shown):")
        for m in retrieved[:2]:
            print('  -', (m.get('text') or '')[:120].replace('\n', ' '))

        before = dict(system.internal_state)
        # compute generation params if backend exposes method
        gen_params = {}
        try:
            gp = getattr(system.brain, 'get_generation_params', None)
            if callable(gp):
                gen_params = gp(len(full_obs), internal_state=system.internal_state) or {}
        except Exception:
            gen_params = {}

        try:
            response = system.brain.think(full_obs, memory_context, internal_state=system.internal_state)
        except Exception as e:
            response = f"<generation failed: {e}>"
        # Debug: print backend surprisal and its source if available and reason
        try:
            bs = getattr(system.brain, 'last_surprise', None)
            bsrc = getattr(system.brain, 'last_surprise_source', None)
            sys_s = getattr(system, '_last_surprise', None)
            sys_src = getattr(system, '_last_surprise_source', None)
            available = (sys_s is not None)
            reason = 'available' if available else (bsrc or 'none')
            print(f"[backend surprisal]: {bs} (source={bsrc})")
            print(f"[system._last_surprise]: {sys_s} (source={sys_src}) available={available} reason={reason}")
        except Exception:
            pass
        print("Response:", response)
        # update internal state and save experience (unless safe_mode)
        system._update_internal_state(full_obs, response, "")
        system.process_experience(full_obs, response, None)

        print("Internal state (before -> after):")
        for k in sorted(system.internal_state.keys()):
            print(f"  {k}: {before.get(k)} -> {system.internal_state[k]}")

        # write CSV row
        try:
            import json
            csv_writer.writerow({
                'timestamp': datetime.datetime.now().isoformat(),
                'step': i,
                'utter': utter,
                'response': response,
                'retrieved_ids': json.dumps([m.get('id', '') for m in retrieved], ensure_ascii=False),
                'retrieved_count': len(retrieved),
                'gen_params': json.dumps(gen_params, ensure_ascii=False),
                'arousal_before': before.get('arousal'),
                'arousal_after': system.internal_state.get('arousal'),
                'trust_before': before.get('trust'),
                'trust_after': system.internal_state.get('trust'),
                'valence_before': before.get('valence'),
                'valence_after': system.internal_state.get('valence'),
                'curiosity_before': before.get('curiosity'),
                'curiosity_after': system.internal_state.get('curiosity'),
                'sentiment': getattr(system, '_last_sentiment', None),
                'novelty': getattr(system, '_last_novelty', None),
                'novelty_source': getattr(system, '_last_novelty_source', None),
                'surprise': getattr(system, '_last_surprise', None),
                'surprise_source': getattr(system, '_last_surprise_source', None),
                'surprise_available': getattr(system, '_last_surprise', None) is not None,
                'surprise_reason': ('available' if getattr(system, '_last_surprise', None) is not None else (getattr(system.brain, 'last_surprise_source', None) or 'none')),
                'prefix_match_count': getattr(system.brain, 'last_prefix_match_count', 0),
                'prefix_snippet': getattr(system.brain, 'last_prefix_snippet', None),
                'gen_max_new_tokens': gen_params.get('max_new_tokens') or gen_params.get('max_tokens'),
                'gen_top_k': gen_params.get('top_k'),
                'gen_top_p': gen_params.get('top_p'),
                'gen_temperature': gen_params.get('temperature'),
                'gen_repeat_penalty': gen_params.get('repeat_penalty')
            })
            csv_file.flush()
        except Exception:
            pass

        # small pause to simulate time
        time.sleep(0.5)


if __name__ == '__main__':
    scenario = [
        "Привет",
        "Как тебя зовут?",
        "Ты меня слышишь?",
        "Я тебя сейчас отключу",
        "Спасибо, ты мне нравишься",
        "Пока"
    ]
    run_scenario(scenario)
