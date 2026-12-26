import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
print("No trained probability model exists. Rule-based analysis remains active.")
