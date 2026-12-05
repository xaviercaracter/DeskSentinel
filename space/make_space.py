"""Assemble a folder that can be pushed to a Hugging Face Space.

    python space/make_space.py --model-repo your-user/your-model-repo
    python space/make_space.py --with-weights          # copy models/distilbert-phish in as well
    python space/make_space.py --no-model              # URL and header checks only

The output (default: space-build/) holds app.py, README.md with the Space metadata,
requirements.txt and just the desksentinel modules the tools-only app imports. It
contains nothing from smolagents, Ollama or the knowledge base. This script only
builds the folder. It doesn't log in to Hugging Face, create a Space or upload anything.

Pass exactly one way to get the classifier in:
  --model-repo   a Hub model repo holding the weights; the Space preloads it at build time
  --with-weights copy the local weights into the folder (the Hub wants these tracked with
                 Git LFS/Xet, so a .gitattributes is written for *.safetensors)
  --no-model     ship without a classifier
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MODULES = [
    "desksentinel/__init__.py",
    "desksentinel/app.py",
    "desksentinel/render.py",
    "desksentinel/triage.py",
    "desksentinel/tools/__init__.py",
    "desksentinel/tools/header_parser.py",
    "desksentinel/tools/url_checker.py",
]
WEIGHT_FILES = ["config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json"]
EMOJI = "\U0001F6E1\uFE0F"


def build(out: Path, model_repo: str | None = None, with_weights: bool = False,
          no_model: bool = False, root: Path = ROOT, force: bool = False) -> list[str]:
    """Write the Space folder to `out` and return the relative paths written."""
    if sum([bool(model_repo), with_weights, no_model]) != 1:
        raise ValueError("pass exactly one of --model-repo, --with-weights, --no-model")
    out = Path(out).resolve()
    if out == root.resolve() or out in root.resolve().parents:
        raise ValueError(f"refusing to write into {out}")
    if out.exists() and any(out.iterdir()):
        if not force:
            raise FileExistsError(f"{out} is not empty; pass --force to replace it")
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    written: list[str] = []

    def write(rel: str, text: str) -> None:
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8", newline="\n")
        written.append(rel)

    for rel in MODULES:
        write(rel, (root / rel).read_text(encoding="utf-8").replace("\r\n", "\n"))
    write("requirements.txt", (root / "space/requirements.txt").read_text(encoding="utf-8").replace("\r\n", "\n"))

    app = (root / "space/app.py").read_text(encoding="utf-8").replace("\r\n", "\n")
    if model_repo:
        app = app.replace("__MODEL_REPO__", model_repo)
        models_yaml = f"models:\n- {model_repo}\npreload_from_hub:\n- {model_repo}"
    else:
        models_yaml = ""
    write("app.py", app)

    readme = (root / "space/README.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    readme = readme.replace("__SHIELD__", EMOJI).replace("__MODELS_YAML__\n", models_yaml + "\n" if models_yaml else "")
    write("README.md", readme)

    if with_weights:
        src = root / "models" / "distilbert-phish"
        missing = [f for f in WEIGHT_FILES if not (src / f).is_file()]
        if missing:
            raise FileNotFoundError(f"{src} is missing {', '.join(missing)}")
        dest = out / "models" / "distilbert-phish"
        dest.mkdir(parents=True)
        for f in WEIGHT_FILES:
            shutil.copy2(src / f, dest / f)
            written.append(f"models/distilbert-phish/{f}")
        write(".gitattributes", "*.safetensors filter=lfs diff=lfs merge=lfs -text\n")
    return written


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "space-build"))
    ap.add_argument("--model-repo")
    ap.add_argument("--with-weights", action="store_true")
    ap.add_argument("--no-model", action="store_true")
    ap.add_argument("--force", action="store_true", help="replace --out if it already has files")
    args = ap.parse_args()
    try:
        files = build(Path(args.out), args.model_repo, args.with_weights, args.no_model, force=args.force)
    except (ValueError, FileExistsError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"wrote {len(files)} files to {args.out}")
    for f in files:
        print(f"  {f}")
    print("Nothing was uploaded. See the README for how to create the Space and push this folder.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())