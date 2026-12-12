"""Run the Windows package manifest fixture; no runtime/game/compiler required."""
from pathlib import Path
import os
import subprocess


if __name__ == "__main__":
    script = Path(__file__).with_name("test-openxr-package.ps1")
    # The caller may be PowerShell 7, with a module path for a different edition.
    env = os.environ.copy()
    env.pop("PSMODULEPATH", None)
    raise SystemExit(subprocess.call([
        "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)
    ], env=env))
