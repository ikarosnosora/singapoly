import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
F = os.environ['FILM']
D = os.path.join(os.getenv('PATCH_DIR', HERE / 'out'), '')
FIX = os.path.join(os.getenv('FIX_DIR', HERE / 'fix'), '')
os.makedirs(D, exist_ok=True)
