"""Build a copy-only reference for named virtual environments. Never invoke uv."""

import json
import os
import shlex
from pathlib import Path


def commands(root, name, example):
    rows = []

    def add(group, command, hint, aliases="", caution=False):
        rows.append(
            {
                "group": group,
                "command": command,
                "hint": hint,
                "aliases": aliases,
                "caution": caution,
            }
        )

    if name:
        path = "~/.venvs/" + shlex.quote(name)
        python = path + "/bin/python"
        if (root / name / "bin/activate").is_file():
            add(
                0,
                f"source {path}/bin/activate",
                "Activate in this terminal",
                "conda activate",
            )
        add(0, f"{python} main.py", "Run a script without activation", "python run")
        add(0, f"{python} --version", "Check the selected Python version")
    add(0, "ls -1 ~/.venvs", "List your environment folders", "conda env list")
    add(
        0,
        f"uv venv ~/.venvs/{example} --python 3.10",
        "Create a new environment · rename the example",
        "conda create",
    )
    add(
        0, "echo $VIRTUAL_ENV", "Show the terminal’s active environment", "which python"
    )
    add(0, "deactivate", "Leave the active environment", "conda deactivate")
    if name:
        add(
            0,
            f"rm -ri -- {path}",
            "Delete environment · prompts for each file",
            "conda env remove",
            True,
        )
        target = f" --python {python}"
        for action, args, hint in [
            ("install", " fastapi", "Install a package"),
            ("install", " numpy pandas", "Install several packages"),
            ("install", " fastapi==0.115.2", "Install an exact version"),
            ("install", " -U fastapi", "Upgrade a package"),
            ("install", " -r requirements.txt", "Install from requirements.txt"),
            ("list", "", "List installed packages"),
            ("list", " --outdated", "Check for updates"),
            ("show", " fastapi", "Inspect a package"),
            ("tree", "", "Explore dependencies"),
            ("check", "", "Check dependency compatibility"),
            ("freeze", "", "Export versions · overwrites requirements.txt"),
            ("uninstall", " fastapi", "Remove a package"),
        ]:
            add(
                1,
                f"uv pip {action}{args}{target}"
                + (" > requirements.txt" if action == "freeze" else ""),
                hint,
                "conda " + action,
                action in ("uninstall", "freeze"),
            )
    add(2, "uv python list --only-installed", "Show installed interpreters")
    add(2, "uv python list", "Browse available Python versions")
    add(2, "uv python install 3.12", "Install Python 3.12")
    add(2, "uv python find 3.10", "Locate a Python interpreter")
    add(
        2,
        "uv python uninstall 3.12",
        "Remove Python · check dependent environments first",
        caution=True,
    )
    add(3, "uv --version", "Show the uv version")
    add(3, "uv cache dir", "Locate the download cache")
    add(3, "uv cache prune", "Remove unused cache entries", caution=True)
    add(3, "uv cache clean", "Clear the entire uv cache", caution=True)
    add(3, "uv self update", "Update a standalone uv installation")
    return rows


def catalog(root):
    try:
        folders = list(root.iterdir())
    except FileNotFoundError:
        folders = []
    names = sorted(
        (
            p.name
            for p in folders
            if p.name.isprintable()
            and (p / "pyvenv.cfg").is_file()
            and (p / "bin/python").is_file()
            and os.access(p / "bin/python", os.X_OK)
        ),
        key=str.casefold,
    )
    example = "myenv"
    while os.path.lexists(root / example):
        example += "-new"
    return {
        "names": names,
        "rows": [commands(root, name, example) for name in names or [None]],
    }


if __name__ == "__main__":
    print(json.dumps(catalog(Path.home() / ".venvs")))
