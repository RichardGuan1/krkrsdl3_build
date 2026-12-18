"""Run the built-in plugin and static-frame checks against an AutoTest executable."""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from run import read_text

TESTS = Path(__file__).resolve().parent


def run_case(exe, root, harness, *extra):
    out = root / harness
    subprocess.run([
        sys.executable, str(TESTS / "run.py"), "--exe", str(exe),
        "--game", str(TESTS / "smoke"), "--dummy", "--window", "320x180",
        "--harness", str(TESTS / f"harness_{harness}.tjs"),
        "--frames", "15", "--out", str(out), "--timeout", "45", *extra,
    ], check=True)
    return read_text(out / "state.txt")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="krkr-smoke-") as tmp:
        root = Path(tmp)
        state = run_case(args.exe, root, "plugins")
        if "PLUGIN_TEST_OK" not in state.splitlines():
            raise RuntimeError("Plugin smoke test failed")
        state = run_case(args.exe, root, "click", "--click", "160,90", "--arg", "at_settle=8")
        if "CLICK_RECEIVED" not in state:
            raise RuntimeError("Click did not reach the layer")
        for phase in ("before", "after"):
            image = root / "click" / f"click1_{phase}.png"
            if not image.is_file() or not image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
                raise RuntimeError(f"Missing or invalid {phase} screenshot")
        # RGB FNV-1a fingerprints for the two solid frames in smoke/startup.tjs.
        if "sum=d21a048bd7520783->53a9794dd5c1c783" not in state:
            raise RuntimeError("Unexpected before/after frames")
    print("Plugin and static-frame checks passed")


if __name__ == "__main__":
    main()
