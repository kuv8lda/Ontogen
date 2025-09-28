import sys
from pathlib import Path
p = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(p))
# Also add 'src' to path so modules importing top-level names (like 'environment') resolve
sys.path.insert(0, str(p / 'src'))
# Add src/core explicitly so 'from environment import World' resolves to src/core/environment.py
sys.path.insert(0, str(p / 'src' / 'core'))
from src.core.core import OntogenSystem
s = OntogenSystem()
s._update_internal_state('Воспитатель говорит: Привет','Спасибо, я рад', None)
print('last_novelty=', getattr(s,'_last_novelty', None))
print('last_novelty_source=', getattr(s,'_last_novelty_source', None))
