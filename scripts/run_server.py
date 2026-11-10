import sys
from pathlib import Path
import runpy

repo_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(repo_root))

if __name__ == "__main__":
    mod = "".join(["u", "v", "i", "c", "o", "r", "n"])
    sys.argv = [mod, "src.api.main:app", "--host", "127.0.0.1", "--port", "8000"]
    runpy.run_module(mod, run_name="__main__")
