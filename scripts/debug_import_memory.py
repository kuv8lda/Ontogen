"""(Deprecated) Debug script to diagnose historical `import memory` issues.

Run:
  python scripts/debug_import_memory.py

It prints:
- Current working directory
- Absolute path of this script
- Presence and size of memory.py
- First non-empty 5 lines of memory.py
- sys.path (top 25 entries)
- Whether '' (current directory) is in sys.path
- importlib spec for 'memory'
- Attempt to import module and show its __file__
"""
from __future__ import annotations
import sys, os, importlib, traceback, pathlib, textwrap

ROOT = os.getcwd()
print("CWD:", ROOT)
print("Script path:", __file__)
mem_path = os.path.join(ROOT, 'memory.py')
print("memory.py exists:", os.path.isfile(mem_path))
if os.path.isfile(mem_path):
    try:
        size = os.path.getsize(mem_path)
        print("memory.py size bytes:", size)
        with open(mem_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        preview = [ln.rstrip('\n') for ln in lines if ln.strip()][:5]
        print("memory.py first non-empty lines:")
        for i, ln in enumerate(preview, 1):
            print(f"  {i:02d}: {ln}")
    except Exception:
        traceback.print_exc()

print("\nTop sys.path entries (up to 25):")
for i, p in enumerate(sys.path[:25], 1):
    print(f"  {i:02d}: {p}")
print("'' (empty string) in sys.path:", '' in sys.path)

# importlib spec
try:
    spec = importlib.util.find_spec('memory')  # type: ignore[attr-defined]
    print("importlib.util.find_spec('memory') ->", spec)
    if spec is not None:
        print("Spec origin:", getattr(spec, 'origin', None))
        print("Spec loader:", getattr(spec, 'loader', None))
except Exception:
    print("find_spec failed:")
    traceback.print_exc()

print("\nAttempting 'from src.core import memory' ...")
try:
    from src.core import memory as memory_mod  # type: ignore
    print("Imported src.core.memory OK. __file__=", getattr(memory_mod, '__file__', None))
    print("Dir(src.core.memory) sample:", [n for n in dir(memory_mod) if not n.startswith('_')][:12])
except Exception:
    print("Import failed:")
    traceback.print_exc()

print("\nEnvironment diagnostics:")
print("Python executable:", sys.executable)
print("Version:", sys.version)
print("Working directory listing (subset):")
try:
    entries = sorted(os.listdir(ROOT))
    for name in entries[:60]:
        flag = ''
        p = os.path.join(ROOT, name)
        if os.path.isdir(p):
            flag = '/'
        print("  ", name + flag)
except Exception:
    traceback.print_exc()

print("\nDone.")
