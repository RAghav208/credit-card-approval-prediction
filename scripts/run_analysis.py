"""Run the whole analysis: figures, metrics and outputs/results.json."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from credit_approval import pipeline

if __name__ == "__main__":
    pipeline.run()
