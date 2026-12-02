"""Regenerates docs/STATUS.md from the running system. Run it before every push."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aurora.governance import status

if __name__ == "__main__":
    path = status.write()
    data = status.collect()
    print(f"OK {path} · {data['tests']} tests · core {data['core_members']} · "
          f"{data['references']} references · {data['commit']}")
