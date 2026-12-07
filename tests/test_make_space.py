"""space/make_space.py builds the Space folder. Nothing here talks to Hugging Face."""
from __future__ import annotations

import ast
import importlib.util
import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("make_space", ROOT / "space" / "make_space.py")
make_space = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(make_space)

# Anything that would drag the LLM, the agent or the retrieval stack into the Space.
FORBIDDEN = {"smolagents", "openai", "sentence_transformers", "datasets", "sklearn",
             "accelerate", "desksentinel.agent", "desksentinel.tools.kb_search"}


def _toplevel_imports(path: Path) -> set[str]:
    mods: set[str] = set()
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Import):
            mods |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            mods.add(node.module)
            mods |= {f"{node.module}.{a.name}" for a in node.names}
    return mods


def _pins(path: Path) -> dict[str, str]:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Za-z0-9_.\-]+)(?:\[.*\])?==([^\s#;]+)", line.strip())
        if m:
            out[m.group(1).lower().replace("_", "-")] = m.group(2)
    return out


def test_model_repo_build_has_the_expected_files_and_no_placeholders(tmp_path):
    out = tmp_path / "space"
    written = make_space.build(out, model_repo="someone/desksentinel-distilbert")
    assert set(written) == set(make_space.MODULES) | {"requirements.txt", "app.py", "README.md"}
    for rel in written:
        text = (out / rel).read_text(encoding="utf-8")
        assert "__MODEL_REPO__" not in text and "__MODELS_YAML__" not in text and "__SHIELD__" not in text
    readme = (out / "README.md").read_text(encoding="utf-8")
    front = readme.split("---")[1]
    for line in ("sdk: gradio", "sdk_version: 6.33.0", "app_file: app.py", "suggested_hardware: cpu-basic",
                 "preload_from_hub:", "- someone/desksentinel-distilbert"):
        assert line in front
    assert 'MODEL_REPO = "someone/desksentinel-distilbert"' in (out / "app.py").read_text(encoding="utf-8")
    assert not (out / "models").exists()


def test_space_ships_no_agent_and_imports_nothing_heavy(tmp_path):
    out = tmp_path / "space"
    make_space.build(out, no_model=True)
    shipped = {p.relative_to(out).as_posix() for p in out.rglob("*.py")}
    assert "desksentinel/agent.py" not in shipped and "desksentinel/tools/kb_search.py" not in shipped
    for p in out.rglob("*.py"):
        assert not (_toplevel_imports(p) & FORBIDDEN), p
    requirements = (out / "requirements.txt").read_text(encoding="utf-8").lower()
    assert "smolagents" not in requirements and "ollama" not in requirements


def test_space_entrypoint_is_tools_only():
    app = ROOT / "space" / "app.py"
    assert 'build_demo("tools")' in app.read_text(encoding="utf-8")
    assert not (_toplevel_imports(app) & FORBIDDEN)


def test_no_model_build_has_no_models_block(tmp_path):
    make_space.build(tmp_path / "s", no_model=True)
    front = (tmp_path / "s" / "README.md").read_text(encoding="utf-8").split("---")[1]
    assert "preload_from_hub" not in front and "models:" not in front


def test_with_weights_copies_files_and_tracks_safetensors(tmp_path):
    fake = tmp_path / "root"
    shutil.copytree(ROOT / "space", fake / "space")
    for rel in make_space.MODULES:
        (fake / rel).parent.mkdir(parents=True, exist_ok=True)
        (fake / rel).write_text("# stub\n", encoding="utf-8")
    weights = fake / "models" / "distilbert-phish"
    weights.mkdir(parents=True)
    for f in make_space.WEIGHT_FILES:
        (weights / f).write_bytes(b"x")
    out = tmp_path / "out"
    written = make_space.build(out, with_weights=True, root=fake)
    assert "models/distilbert-phish/model.safetensors" in written
    assert "filter=lfs" in (out / ".gitattributes").read_text(encoding="utf-8")


def test_with_weights_says_what_is_missing(tmp_path):
    fake = tmp_path / "root"
    shutil.copytree(ROOT / "space", fake / "space")
    for rel in make_space.MODULES:
        (fake / rel).parent.mkdir(parents=True, exist_ok=True)
        (fake / rel).write_text("# stub\n", encoding="utf-8")
    with pytest.raises(FileNotFoundError, match="model.safetensors"):
        make_space.build(tmp_path / "out", with_weights=True, root=fake)


def test_needs_exactly_one_way_to_get_the_model(tmp_path):
    for kwargs in ({}, {"model_repo": "a/b", "no_model": True}, {"with_weights": True, "no_model": True}):
        with pytest.raises(ValueError):
            make_space.build(tmp_path / "x", **kwargs)


def test_refuses_to_clobber_or_to_write_into_the_repo(tmp_path):
    out = tmp_path / "space"
    make_space.build(out, no_model=True)
    with pytest.raises(FileExistsError):
        make_space.build(out, no_model=True)
    make_space.build(out, no_model=True, force=True)
    with pytest.raises(ValueError):
        make_space.build(ROOT, no_model=True, force=True)
    with pytest.raises(ValueError):
        make_space.build(ROOT.parent, no_model=True, force=True)


def test_space_pins_match_the_app_requirements():
    space, app = _pins(ROOT / "space" / "requirements.txt"), _pins(ROOT / "requirements-app.txt")
    for name in ("transformers", "numpy", "huggingface-hub", "opentelemetry-api"):
        assert space[name] == app[name], name
    assert space["torch"].startswith("2.6.0")
    readme = (ROOT / "space" / "README.md").read_text(encoding="utf-8")
    assert f"sdk_version: {app['gradio']}" in readme