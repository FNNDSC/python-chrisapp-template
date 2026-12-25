# python-chrisapp-template

A starting point for a Python command-line app that is also a [_ChRIS_](https://chrisproject.org) plugin.

What you get is an ordinary Python project: a package with a console command, `pyproject.toml`, a lock file, tests, lint, a style check and CI, all managed with [uv](https://docs.astral.sh/uv/). You write it, run it and debug it on the metal. No container and no _ChRIS_ are involved until you want to ship, and then CI builds the image for you.

The _ChRIS_ part is one rule about the command line. A plugin reads files from one directory and writes files to another:

```shell
commandname [--flags] inputdir/ outputdir/
```

[docs/concepts.md](docs/concepts.md) covers what _ChRIS_ does with such a program.

## Install uv

uv makes the environment, installs the dependencies at locked versions, and fetches Python itself if your machine has none that fits (3.11 or later).

Linux and macOS:

```shell
curl -LsSf https://astral.sh/uv/install.sh | sh
```

macOS with Homebrew: `brew install uv`.

Windows, in PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

or `winget install --id=astral-sh.uv -e`.

Other ways are in [uv's installation guide](https://docs.astral.sh/uv/getting-started/installation/). On Windows the app itself is developed the same way, but this template is tested on Linux only, and building the image needs Docker Desktop or WSL.

## Quickstart

1. On GitHub, open <https://github.com/FNNDSC/python-chrisapp-template>, click **Use this template**, and name the new repository `pl-` plus your plugin's name, say `pl-brain-volume`.
2. Clone it, name it, install it:

    ```shell
    git clone https://github.com/YOU/pl-brain-volume.git && cd pl-brain-volume
    python3 bootstrap.py --title "Brain volume" --description "A ChRIS plugin that measures brain volume"
    uv sync --extra dev
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    ruff check --fix . && ruff format .
    ```

3. Test it and run it:

    ```shell
    pytest
    mkdir incoming && echo "hello ChRIS, I am a ChRIS plugin" > incoming/hello.txt
    brain_volume --word ChRIS incoming/ outgoing/
    cat outgoing/hello.count.txt
    ```

That prints `2`. The app is called `brain_volume` and, for now, counts words. Its logic is in `brain_volume/brain_volume.py`; replace it with yours. [docs/tutorial.md](docs/tutorial.md) does exactly that with a small real plugin, then builds the image and releases it.

Notes:

- No Python on the machine yet? `uv run --no-project bootstrap.py …` in place of `python3 bootstrap.py …`.
- `bootstrap.py` is optional. Skip it and everything works under the placeholder names `pl-plname` and `plname`. `--help` lists its flags; `--dry-run` shows what it would change.
- Without uv, `python -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]"` also works. It ignores `uv.lock`, so you get whatever versions are newest that day.

## What is in the box

| Path | What it is |
|---|---|
| `plname/__main__.py` | The command: its flags, and the `main` that _ChRIS_ runs. |
| `plname/plname.py` | The work, as plain functions you can test. Start here. |
| `plname/models.py` | The records those functions take and return. |
| `plname/counting/` | A subpackage, as an example of code in its own directory. |
| `plname/data/`, `plname/resources.py` | A data file shipped inside the package, and how to read it. |
| `tests/` | Tests of the logic, the command, and the description _ChRIS_ registers. |
| `pyproject.toml`, `setup.cfg` | Name, dependencies, metadata. |
| `uv.lock` | The exact versions the tests ran against. Commit it. |
| `Dockerfile` | The image. Installs the versions in `uv.lock`. |
| `.github/workflows/ci.yml` | Lint and test on every push, build the image, test inside it, publish on a version tag. |
| `ruff.toml`, `style_check.py` | Lint rules, and a checker for the naming rules a linter cannot express. |

Some things worth knowing before you find them out the hard way:

- An app that grows past one file needs no extra setup. Put a module or a directory with an `__init__.py` under the package and import it. See [docs/how-to.md](docs/how-to.md#add-a-module-or-a-subpackage).
- CI runs the tests a second time inside the built image, where only the installed package can be imported. A file that sits in your checkout but never reached the image fails there, and nothing is published until it passes.
- CI works on the first push with nothing configured. A step that needs a secret you have not added is skipped.
- The lint and naming rules are strict and opinionated; they come from [this style guide](https://github.com/rudolphpienaar/style-guides/blob/main/python/STYLE-GUIDE.md). They are yours to change: edit `ruff.toml`, or take `style_check.py` out of `ci.yml`.

## Documentation

- [docs/concepts.md](docs/concepts.md): what _ChRIS_ does with a plugin.
- [docs/tutorial.md](docs/tutorial.md): one plugin, from empty repository to released.
- [docs/how-to.md](docs/how-to.md): single tasks, such as adding a dependency, a data file, a program that is not Python, a GPU, or making a release.
- [docs/troubleshooting.md](docs/troubleshooting.md): error messages and what to do about them.

## When this is not enough

The template depends on one library, [`chris_plugin`](https://github.com/FNNDSC/chris_plugin). If the job is to run an existing program (FreeSurfer, ANTs, FSL, dcm2niix) over every subject in a tree, most of that is already written in the pf\* stack: [pl-shexec](https://github.com/FNNDSC/pl-shexec), [pl-freesurfer](https://github.com/FNNDSC/pl-freesurfer) which is built on it, and the skeletons in [pfstack](https://github.com/FNNDSC/pfstack).

## Working on the template itself

Changes reach `main` by pull request. `ci.yml` is the plugin's own workflow and tests the template under its placeholder names. `template.yml` runs `bootstrap.py` and checks that what comes out lints, passes its tests, builds, and registers with a real _ChRIS_. `bootstrap.py` deletes `template.yml`, `docs/` and this README, and puts `README.plugin.md` in its place.

```shell
uv sync --extra dev && source .venv/bin/activate
ruff check . && ruff format --check . && python style_check.py bootstrap.py plname tests && pytest
```
