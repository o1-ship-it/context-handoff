"""Install a standalone skill without overwriting an existing directory."""
from pathlib import Path
import argparse
import os
import shutil
import tempfile

NAME = "context-handoff"
BASE = Path(__file__).resolve().parents[1] / "skills" / NAME
FILES = ("SKILL.md", "agents/openai.yaml", "references/ledger.md", "scripts/packet.py")


def plain(path):
    if path.is_symlink() or (path.exists() and getattr(path.stat(), "st_file_attributes", 0) & 1024):
        raise ValueError("Refusing a link: " + str(path))


def matches(folder):
    plain(folder)
    for f in folder.rglob("*"):
        plain(f)
    actual = {f.relative_to(folder).as_posix() for f in folder.rglob("*") if f.is_file()}
    def normalized(path):
        return path.read_bytes().replace(b"\r\n", b"\n")
    return actual == set(FILES) and all(normalized(folder/f) == normalized(BASE/f) for f in FILES)


def install(dest, check=False):
    plain(dest)
    target = dest / NAME
    plain(target)
    if target.exists():
        if not matches(target):
            raise ValueError("Different local copy. Back up and compare manually. No overwrite.")
        return target
    if check:
        raise ValueError("Not installed here")
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)/NAME
        for rel in FILES:
            source = BASE / rel
            plain(source)
            (stage/rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, stage/rel)
        if not matches(stage) or target.exists():
            raise ValueError("Copy mismatch or destination changed")
        stage.rename(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, default=Path(os.environ.get("CODEX_HOME") or
                        Path.home()/".codex") / "skills")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        print(install(args.dest.expanduser().absolute(), args.check))
    except (OSError, ValueError) as err:
        parser.error(str(err))
