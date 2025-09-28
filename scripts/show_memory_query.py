#!/usr/bin/env python3
"""Simple helper: query the Memory DB and print nearest memories.

Usage:
  python scripts/show_memory_query.py "текст запроса"
If no query provided, uses a sample observation from World.
"""
import sys
import os

# ensure project root in sys.path
proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)

from src.core.memory import Memory
from src.core.environment import World


def pretty_print(mem):
    ts = mem.get('metadata', {}).get('timestamp', '(no-ts)')
    sp = mem.get('metadata', {}).get('speaker', '(no-speaker)')
    dist = mem.get('distance', None)
    print('---')
    print(f"id: {mem.get('id')}")
    print(f"speaker: {sp}    timestamp: {ts}")
    if dist is not None:
        print(f"distance: {dist}")
    print(mem.get('text')[:1000])


def main():
    query = None
    if len(sys.argv) > 1:
        query = sys.argv[1]

    mem = Memory()

    if not query:
        w = World()
        query = w.get_observation('ontogen')
        print('[Using observation as query]:', query[:200])

    print('\nQuery:', query)
    results = mem.retrieve_memories(query_text=query, n_results=5)
    print(f'Found {len(results)} memories')
    for r in results:
        pretty_print(r)


if __name__ == '__main__':
    main()
