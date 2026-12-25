# Troubleshooting

Errors you are likely to meet, by the message you will see. Each of these has cost someone an afternoon already.

## Starting the plugin

### `A ChRIS plugin's main function must accept its options as its first argument`

The module that defines `main` contains `from __future__ import annotations`. `chris_plugin` checks that `main`'s parameters are annotated with the classes `Namespace` and `Path`, and that import turns every annotation into a string.

Remove the import from that one module (`__main__.py` in the template; `ruff.toml` already exempts it from the rule that asks for the import). Every other module may keep it.

### `Specified plugin_type="…" but detected "…"`

The decorator says one type and `main`'s signature says another. A `ds` plugin's `main` takes `(options, inputdir, outputdir)`; an `fs` plugin's takes `(options, outputdir)`.

### `ModuleNotFoundError` or `FileNotFoundError` in the container, but not on your machine

A module or data file exists in your checkout and was not installed into the image.

- A directory of Python code needs an `__init__.py`, or it is not a package and is not installed.
- A file that is not Python is installed only if a pattern under `[tool.setuptools.package-data]` in `pyproject.toml` matches it.
- A data file must be read through `importlib.resources`, as `resources.py` does, and never through a path relative to the working directory.

Reproduce it locally the way CI finds it; the command is under [Test inside the image](how-to.md#test-inside-the-image).

### `PluginSingletonException: singleton already registered`

Two functions decorated with `@chris_plugin` were imported into one process, or the module defining `main` was imported under two names. A package has one decorated `main`. If a test needs a second one, give that decorator `singleton=False`.

### The plugin runs but `PermissionError` or `Read-only file system`

The plugin is writing somewhere other than its output directory. In _ChRIS_ the container may run as an arbitrary non-root user and the input directory is read-only. Write to the output directory, or to a directory from `tempfile` for scratch files. Libraries that insist on a cache directory under the home directory can usually be pointed elsewhere with an environment variable set in the `Dockerfile`.

### `uv run yourpackage …` fails with `'yourpackage' is not a package`

The command and the package directory have the same name, and from the repository's top directory `uv run` takes the name to mean the directory and runs it as a script. Activate the environment and call the command directly (`source .venv/bin/activate`, then `yourpackage …`), or use `uv run python -m yourpackage …`.

### `The lockfile at uv.lock needs to be updated, but --locked was provided`

`pyproject.toml` changed and `uv.lock` did not follow. Run `uv lock` and commit the result. The same message from a much older uv than the one that wrote the file means uv itself needs updating: `uv self update`.

## Describing and registering the plugin

### `TypeError: argument should be a str or an os.PathLike object … not 'NoneType'` from `chris_plugin_info`

`chris_plugin_info` looks for your plugin's command on `PATH` and did not find it. The virtual environment is not activated. Activate it, or put its `bin` directory on `PATH`, as the template's test does.

### `Could not find ChRIS plugin` / `Found multiple ChRIS plugin distributions`

`chris_plugin_info` finds the plugin by looking for installed packages that depend on `chris_plugin`.

- None found: the plugin is not installed (`pip install .`), or `chris_plugin` is missing from `dependencies` in `pyproject.toml`.
- Several found: the environment holds more than one plugin, for instance yours and one it is built on. Name yours: `chris_plugin_info --dock-image … yourpackage`. If the extra one is `plname`, the template was installed in this environment before `bootstrap.py` ran: `uv sync --extra dev` removes it, as does `pip uninstall plname`.

### `Action cannot be used with a ChRIS plugin` / `Unsupported parameter type`

A flag cannot be turned into a form field. Flags may use the `store`, `store_true` and `store_false` actions, with values of type `str`, `int`, `float` or `bool`. The `append` and `count` actions and custom actions are refused with this error; `nargs`, subparsers and positional arguments of your own have no form field to become and must not be used either. Pass a list as one comma-separated string and split it yourself. `--version` and `--help` are the exceptions: they are left out of the description.

### `default=… violates type=…`

A flag's default is not of the flag's declared type, for example `type=float, default=1`. Write `default=1.0`.

### Upload fails with HTTP 400: `documentation: This field may not be null`

The installed package has no home page in its metadata, and usually no author either (it shows as `None <…>`). `chris_plugin_info` reads the older `Home-page`, `Author` and `Author-email` metadata fields, which `pyproject.toml` alone does not produce. Keep `setup.cfg` with its `author`, `author_email` and `url` lines.

### The description's `license` is `null`

`pyproject.toml` probably has `license = "MIT"`, which newer build tools write to a different metadata field. Use the table form, `license = { text = "MIT" }`, which writes the metadata field `chris_plugin_info` reads.

### A flag marked `required=True` makes the plugin awkward to use in ChRIS

A required flag has no default, so every user of every form and every pipeline must supply it. Give the flag a default, and if there is truly no sensible one, use an empty default, check for it at the top of `main`, print what is missing, and return 2.

## Continuous integration and release

### `tag v1.2.3 does not match __version__ 1.2.2`

The tag and the version in `yourpackage/__init__.py` must agree. Delete the tag, fix whichever is wrong, and tag again. The check exists so that the image tag, the registered version and the code can never disagree.

### The tests pass in the "Lint and test" job and fail in "Test inside the image"

This is the guard working. The first job tests your checkout; the second tests the image, where only what was installed exists. See [`ModuleNotFoundError` or `FileNotFoundError` in the container](#modulenotfounderror-or-filenotfounderror-in-the-container-but-not-on-your-machine).

### The image is pushed to `ghcr.io` but not to Docker Hub, or the plugin is not registered

Those steps need secrets and were skipped because the repository does not have them. See [Release](how-to.md#release) for the list.

### ChRIS registered the plugin but cannot pull the image

A package pushed to `ghcr.io` is private until you make it public: on GitHub, open the package's settings and change its visibility. Or add the Docker Hub secrets, after which the plugin is registered with its Docker Hub name.

### `ruff` or `style_check.py` complains after `bootstrap.py`

Renaming the package changes how imports sort and how long some lines are. Run `ruff check --fix . && ruff format .` once.

### A dependency is newer on PyPI than in the image

The image contains the versions in `uv.lock`, on purpose: they are the ones the tests ran against. To pick up a new release, run `uv lock --upgrade-package thatpackage`, run the tests, commit `uv.lock`, and release a new version of the plugin. Dependabot opens such pull requests monthly.
