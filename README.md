# python-chrisapp-template

**Start here to write a [_ChRIS_](https://chrisproject.org) plugin in Python.** This repository is a working plugin with placeholder names. Copy it, rename it with one command, replace the example's logic with yours, and you have a program that runs the same way on your laptop, in a container on a cluster, and as a step in a _ChRIS_ analysis.

## What a ChRIS plugin is

A _ChRIS_ plugin is a command-line program with one fixed habit: it reads files from an input directory and writes files to an output directory.

```shell
commandname [--flags] inputdir/ outputdir/
```

That is the whole contract. _ChRIS_ puts the program in a container, hands it a directory of data, keeps what it writes, and offers the result as the input of the next plugin. Because the contract is this small, a plugin is also just a program: you can run and debug it by hand, with no _ChRIS_ anywhere. [docs/concepts.md](docs/concepts.md) explains the rest of the model in ten minutes.

## Quickstart

You need Python 3.11 or later and git. Docker is needed only when you build the image.

1. On GitHub, open <https://github.com/FNNDSC/python-chrisapp-template>, click **Use this template**, and name the new repository `pl-` followed by your plugin's name, for example `pl-brain-volume`.
2. Clone it, give it its names, and install it:

    ```shell
    git clone https://github.com/YOU/pl-brain-volume.git && cd pl-brain-volume
    python bootstrap.py --title "Brain volume" --description "A ChRIS plugin that measures brain volume"
    python -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"
    ruff check --fix . && ruff format .
    ```

3. Run the tests, then the plugin itself:

    ```shell
    pytest
    mkdir incoming && echo "hello ChRIS, I am a ChRIS plugin" > incoming/hello.txt
    brain_volume --word ChRIS incoming/ outgoing/
    cat outgoing/hello.count.txt
    ```

It prints `2`. You now have a working plugin called `brain_volume` that counts words. Open `brain_volume/brain_volume.py` and make it do your work instead; [docs/tutorial.md](docs/tutorial.md) walks through that, through building the image, and through releasing it to _ChRIS_.

`bootstrap.py` is optional. Without it everything works under the placeholder names `pl-plname` and `plname`. `python bootstrap.py --help` lists what it can set, and `--dry-run` shows what it would change.

## What you get

| Path | What it is |
|---|---|
| `plname/__main__.py` | The command: its flags, and the `main` that _ChRIS_ runs. |
| `plname/plname.py` | The work itself, as plain functions you can test. **Start editing here.** |
| `plname/models.py` | The records the functions take and return. |
| `plname/counting/` | A subpackage, to show that a plugin can have as many directories of code as it needs. |
| `plname/data/`, `plname/resources.py` | A data file shipped inside the package, and the one right way to read it. |
| `tests/` | Tests of the logic, the command, and the description _ChRIS_ will register. |
| `pyproject.toml`, `setup.cfg` | The package's name, dependencies and metadata. |
| `Dockerfile` | The container image recipe. |
| `.github/workflows/ci.yml` | Lint and test on every push; build the image and test inside it; publish on a version tag. |
| `ruff.toml`, `style_check.py` | The lint rules and the checker for what a linter cannot express. |

Three things are built in so that you do not have to discover them:

- **More than one file works from the start.** The plugin is a Python package. Add a module or a directory beside the others and import it; nothing else needs to change. See [how to add a subpackage](docs/how-to.md#add-a-module-or-a-subpackage).
- **"Works on my machine, broken in the image" is caught before release.** The usual cause is a file that exists in your checkout but was never installed into the image. CI builds the image and runs the tests inside it with only the installed package visible, and nothing is published unless they pass.
- **CI is on from the first push and green without any setup.** Steps that need a secret your repository does not have yet are skipped, not failed.

## Documentation

| If you want to | Read |
|---|---|
| Understand what _ChRIS_ does with a plugin | [docs/concepts.md](docs/concepts.md) |
| Build a real plugin step by step, from empty repository to released | [docs/tutorial.md](docs/tutorial.md) |
| Do one specific thing: add a dependency, a subpackage, a data file, a non-Python program, a GPU; release | [docs/how-to.md](docs/how-to.md) |
| Fix an error | [docs/troubleshooting.md](docs/troubleshooting.md) |

## Going further

This template depends on one library, [`chris_plugin`](https://github.com/FNNDSC/chris_plugin), and makes no other choices for you. If your plugin's job is to run an existing command-line program (FreeSurfer, ANTs, FSL, dcm2niix) over every subject of a tree, most of what you would write already exists in the pf\* stack: see [pl-shexec](https://github.com/FNNDSC/pl-shexec), [pl-freesurfer](https://github.com/FNNDSC/pl-freesurfer) built on it in a few lines, and the skeletons in [pfstack](https://github.com/FNNDSC/pfstack).

## Working on the template itself

Changes go to `main` by pull request. Two workflows run: `ci.yml`, which is the plugin's own and tests the template under its placeholder names, and `template.yml`, which runs `bootstrap.py` and checks that the generated plugin lints, passes its tests, builds, and registers with a real _ChRIS_. `template.yml` is skipped in every other repository and deleted by `bootstrap.py`, as are `docs/` and this README, which is replaced by `README.plugin.md`.

```shell
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
ruff check . && ruff format --check . && python style_check.py bootstrap.py plname tests && pytest
```

The code follows the [Python style guide](https://github.com/rudolphpienaar/style-guides/blob/main/python/STYLE-GUIDE.md) that `ruff.toml` and `style_check.py` come from.
