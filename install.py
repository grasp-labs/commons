#!/usr/bin/env python3
"""Install portable Commons skills or the native Codex plugin."""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE_FILE = ".commons-installed.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("target", choices=("cursor", "codex"))
    parser.add_argument("--project", type=Path)
    parser.add_argument(
        "--plugin",
        action="store_true",
        help="install the Codex plugin using its native CLI (user scope)",
    )
    args = parser.parse_args()

    if args.plugin:
        _install_plugin(args.target, args.project)
        return
    base = args.project.resolve() if args.project else Path.home()
    destination = base / f".{args.target}" / "skills"
    _install_skills(destination)


def _install_skills(destination: Path) -> None:
    _validate_destination(destination)
    skills_root = _skills_root()
    skills = sorted(skills_root.glob("*/SKILL.md"))
    if not skills:
        raise FileNotFoundError(f"no Commons skills found in {skills_root}")
    destination.mkdir(parents=True, exist_ok=True)
    stale = _sync_skills(destination, skills)
    suffix = f"; removed {stale} stale skills" if stale else ""
    print(f"installed {len(skills)} Commons skills in {destination}{suffix}")


def _sync_skills(destination: Path, skills: list[Path]) -> int:
    names = {skill.parent.name for skill in skills}
    state = destination / STATE_FILE
    previous = _installed_names(state)
    stale = previous - names
    for name in sorted(stale):
        shutil.rmtree(destination / name, ignore_errors=True)
    for skill in skills:
        target = destination / skill.parent.name
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(skill.parent, target)
    _write_state(state, names)
    return len(stale)


def _skills_root() -> Path:
    published = ROOT / "skills"
    if published.is_dir():
        return published
    return ROOT.parent / "docs" / "onboarding" / "plugin" / "skills"


def _write_state(state: Path, names: set[str]) -> None:
    _validate_destination(state.parent)
    descriptor, name = tempfile.mkstemp(dir=state.parent, prefix=".commons-")
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            json.dump({"version": 1, "skills": sorted(names)}, output, indent=2)
            output.write("\n")
        temporary.replace(state)
    finally:
        temporary.unlink(missing_ok=True)


def _validate_destination(destination: Path) -> None:
    if any(path.is_symlink() for path in (destination, *destination.parents)):
        raise ValueError("The skill installation destination must not contain symlinks")


def _install_plugin(target: str, project: Path | None) -> None:
    if target != "codex" or project is not None:
        raise ValueError("--plugin supports only Codex user scope; omit --project")
    if not shutil.which("commons-mcp-headers"):
        raise ValueError(
            "install the AIC CLI and add commons-mcp-headers to the client PATH first"
        )
    marketplace = _plugin_marketplace()
    subprocess.run(
        ["codex", "plugin", "marketplace", "add", str(marketplace)], check=True
    )
    subprocess.run(["codex", "plugin", "add", "commons@commons"], check=True)


def _plugin_marketplace() -> Path:
    if (ROOT / ".agents" / "plugins" / "marketplace.json").is_file():
        return ROOT
    built = ROOT.parent / "build" / "assets" / "codex"
    if (built / ".agents" / "plugins" / "marketplace.json").is_file():
        return built
    raise FileNotFoundError(
        "build the plugin first: aic artifacts build --target codex"
    )


def _installed_names(state: Path) -> set[str]:
    if state.is_symlink():
        raise ValueError("The installer state must not be a symlink")
    if not state.is_file():
        return set()
    try:
        names = json.loads(state.read_text(encoding="utf-8"))["skills"]
    except (OSError, KeyError, json.JSONDecodeError) as error:
        raise ValueError(f"{state}: invalid installer state: {error}") from error
    if not isinstance(names, list) or any(
        not isinstance(name, str)
        or not name
        or Path(name).name != name
        or name in {".", ".."}
        for name in names
    ):
        raise ValueError(f"{state}: invalid installer state")
    return set(names)


if __name__ == "__main__":
    main()
