"""Package agent/ and its libraries into build/agent.zip for AgentCore Runtime.

The runtime runs Linux on arm64, so libraries are fetched as arm64 wheels whatever
machine builds the zip. The zip is written in a fixed order with fixed timestamps,
so unchanged inputs give the same bytes and Terraform does not redeploy.
"""

import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "agent"
STAGE = ROOT / "build" / "agent"
PACKAGE = ROOT / "build" / "agent.zip"
PYTHON_VERSION = "3.12"  # matches the runtime in terraform/agentcore.tf
LAUNCHER_DIRS = {"bin", "Scripts"}  # made by pip at the top of the target folder
SOURCE_SUFFIXES = {".py", ".md", ".txt", ".json"}  # what we take from agent/


def install_libraries() -> None:
    subprocess.run(
        [
            sys.executable, "-m", "pip", "install", "--quiet", "--no-compile",
            "--target", str(STAGE),
            "--platform", "manylinux2014_aarch64",
            "--implementation", "cp",
            "--python-version", PYTHON_VERSION,
            "--only-binary=:all:",
            # requirements.txt lists every library, resolved for the runtime, not this machine.
            "--no-deps",
            "--requirement", str(SOURCE / "requirements.txt"),
        ],
        check=True,
    )  # fmt: skip


def is_ours(relative: Path) -> bool:
    """Keep stray files in agent/ (.env, a virtual environment, keys) out of the zip."""
    hidden = any(part.startswith(".") for part in relative.parts)
    listing = relative.name.startswith("requirements.")
    return relative.suffix in SOURCE_SUFFIXES and not hidden and not listing


def collect() -> dict[str, Path]:
    """Map each name inside the zip to the file it comes from."""
    files = {}
    for root in (STAGE, SOURCE):  # our own files last, so they win
        for path in root.rglob("*"):
            relative = path.relative_to(root)
            if not path.is_file() or "__pycache__" in relative.parts:
                continue
            if root == STAGE and relative.parts[0] in LAUNCHER_DIRS:
                continue
            if root == SOURCE and not is_ours(relative):
                continue
            files[relative.as_posix()] = path
    return files


def write_zip(files: dict[str, Path]) -> None:
    with zipfile.ZipFile(PACKAGE, "w") as archive:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3  # Unix, so the permissions below are honored
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, content(name, files[name]))


def content(name: str, path: Path) -> bytes:
    data = path.read_bytes()
    if name.endswith(".dist-info/RECORD"):
        # pip lists the launchers it put in bin/, which differ on every install
        # and are not in the zip.
        data = b"".join(ln for ln in data.splitlines(True) if not ln.startswith(b"../"))
    return data


def main() -> None:
    shutil.rmtree(STAGE, ignore_errors=True)
    STAGE.mkdir(parents=True)
    install_libraries()
    files = collect()
    write_zip(files)
    size = PACKAGE.stat().st_size / 1_000_000
    print(f"{PACKAGE.relative_to(ROOT)}: {len(files)} files, {size:.1f} MB (limit 250 MB)")


if __name__ == "__main__":
    main()
