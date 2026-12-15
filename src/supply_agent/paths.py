from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "sample"
POLICIES_DIR = PROJECT_ROOT / "data" / "policies"
POLICY_INDEX = POLICIES_DIR / "index.json"