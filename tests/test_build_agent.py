"""The agent package must hold only our code and libraries (scripts/build_agent.py)."""

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_agent.py"


def load_build_agent():
    spec = importlib.util.spec_from_file_location("build_agent", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_stray_files_in_agent_folder_are_not_packaged(tmp_path, monkeypatch):
    build_agent = load_build_agent()
    source, stage = tmp_path / "agent", tmp_path / "stage"
    ours = ["app.py", "prompts/letter.md", "steps/note.py"]
    stray = [".env", ".venv/lib/site.py", "key.pem", "requirements.txt"]
    library = ["lib/__init__.py", "lib/native.so"]
    for root, names in ((source, ours + stray), (stage, library)):
        for name in names:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x")
    monkeypatch.setattr(build_agent, "SOURCE", source)
    monkeypatch.setattr(build_agent, "STAGE", stage)

    assert sorted(build_agent.collect()) == sorted(ours + library)
