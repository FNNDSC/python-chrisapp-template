# How to

Short recipes for one thing at a time. They use the placeholder names `plname` (the package and command) and `pl-plname` (the plugin and image); read your own names in their place.

- [Add a flag](#add-a-flag)
- [Add a Python dependency](#add-a-python-dependency)
- [Add a module or a subpackage](#add-a-module-or-a-subpackage)
- [Ship a data file with the plugin](#ship-a-data-file-with-the-plugin)
- [Add a program that is not Python](#add-a-program-that-is-not-python)
- [Process files in parallel](#process-files-in-parallel)
- [Ask for memory, CPUs or a GPU](#ask-for-memory-cpus-or-a-gpu)
- [Write a plugin with no input directory](#write-a-plugin-with-no-input-directory)
- [Report failure](#report-failure)
- [Try a change in the container without rebuilding](#try-a-change-in-the-container-without-rebuilding)
- [Test inside the image](#test-inside-the-image)
- [Release](#release)
- [Build for other architectures](#build-for-other-architectures)

## Add a flag

Add it to the parser in `plname/__main__.py`, and carry its value into the body through the options record in `plname/models.py`.

```python
parser.add_argument(
    "-m", "--minimum", type=int, default=0, help="ignore files with fewer occurrences"
)
```

Every flag becomes a field in the form _ChRIS_ shows its users, which limits what a flag can be:

- the action is `store` (the default), `store_true` or `store_false`;
- the type is `str`, `int`, `float` or `bool`;
- it has a default of that same type, and is not `required=True`;
- its help text is the label a user reads, so write it for them.

`tests/test_plname.py` has a test, `test_parser_isWhatChrisAccepts`, that fails if a flag breaks these rules. Add the new flag's name to the set it expects.

## Add a Python dependency

```shell
uv add "nibabel>=5.2"
```

That adds it to `dependencies` in `pyproject.toml`, records the exact version chosen in `uv.lock`, and installs it. Commit both files.

```toml
dependencies = ["chris_plugin>=0.4.0", "nibabel>=5.2"]
```

`pyproject.toml` says what the plugin needs; `uv.lock` says which versions were tested. Your environment, CI and the image are all built from the pair, and CI fails if they disagree. There is no `requirements.txt` to keep in step. If you edit `pyproject.toml` by hand, run `uv lock` afterwards.

A tool needed only for development (a test helper, a type checker) is left out of the image: `uv add --optional dev mypy`.

To move every dependency to its newest allowed version: `uv lock --upgrade`, run the tests, commit `uv.lock`.

## Add a module or a subpackage

A module is a file beside the others:

```
plname/
├── plname.py
└── geometry.py        ← new
```

```python
from plname.geometry import volume_compute
```

A subpackage is a directory with an `__init__.py`:

```
plname/
├── plname.py
└── segmentation/      ← new
    ├── __init__.py
    ├── model.py
    └── postprocess.py
```

```python
from plname.segmentation.model import mask_predict
```

That is all. `pyproject.toml` installs every package it finds under `plname/`, so there is no list to update. `plname/counting/` in the template is a working example to copy.

Two things go wrong, and both are caught by the tests that CI runs inside the image:

- **A directory without `__init__.py`** imports correctly from your checkout and is silently left out of the installed package.
- **Code placed outside the package directory**, for example a top-level `utils/` beside `plname/`, is not part of the package at all. Put it inside: `plname/utils/`.

Always import by the full name, `from plname.something import …`, not `from something import …`. The short form works only when you happen to run from inside the package directory.

## Ship a data file with the plugin

For anything that is not Python and that the plugin needs at run time: a lookup table, an atlas, a template, a small model.

1. Put the file under `plname/data/` (or another directory inside the package).
2. Make sure a pattern in `pyproject.toml` matches it. `data/*` is already there; a new directory or a nested one needs its own line.

    ```toml
    [tool.setuptools.package-data]
    plname = ["data/*", "atlases/*.nii.gz"]
    ```

3. Read it through `importlib.resources`, as `plname/resources.py` does:

    ```python
    from importlib.resources import as_file, files

    text = files("plname").joinpath("data", "labels.csv").read_text(encoding="utf-8")

    # for a library that needs a real path on disk
    with as_file(files("plname").joinpath("atlases", "mni.nii.gz")) as atlasPath:
        image = nibabel.load(atlasPath)
    ```

Do not build a path from `__file__`, the working directory, or the repository layout. Those work in a checkout and fail in the image.

Large files (model weights of hundreds of megabytes) do not belong in git or in the Python package. Download them in the `Dockerfile` into a fixed directory such as `/opt/pl-plname/`, and read that path from an environment variable the `Dockerfile` sets, with a flag to override it.

## Add a program that is not Python

A plugin often wraps a program: `dcm2niix`, an FSL tool, a compiled binary of your own. The program has to be in the image.

If it is a Debian package, install it in the `Dockerfile`, where the commented block shows:

```dockerfile
RUN apt-get update \
    && apt-get install -y --no-install-recommends dcm2niix \
    && rm -rf /var/lib/apt/lists/*
```

If it is large or hard to install (FreeSurfer, a CUDA runtime, a conda environment), do not install it yourself. Change the `FROM` line to an image that already has it, add a step that installs Python 3.11 or later with that image's own package manager if it has none, and leave the rest of the `Dockerfile` as it is. [pl-freesurfer](https://github.com/FNNDSC/pl-freesurfer) is a plugin built this way.

Call the program with `subprocess.run`, passing the arguments as a list, checking the return code, and writing the program's output where the user can find it:

```python
result = subprocess.run(
    ["dcm2niix", "-o", str(outputDir), str(inputDir)],
    capture_output=True,
    text=True,
    check=False,
)
(outputDir / "dcm2niix.log").write_text(result.stdout + result.stderr)
if result.returncode != 0:
    return EXIT_FAILED
```

Your unit tests will not have the program unless they run in the image, which is one more reason CI runs them there. A test that needs it can skip itself when `shutil.which("dcm2niix")` is `None`.

If wrapping a program over every subject of a tree is all your plugin does, look at [pl-shexec](https://github.com/FNNDSC/pl-shexec) before writing it yourself.

## Process files in parallel

`PathMapper` yields pairs of input and output paths, which is what an executor wants. For work done by an external program or a library that releases the interpreter lock, threads are enough:

```python
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=options.threads) as pool:
    records = list(pool.map(lambda pair: file_process(*pair, options), mapper))
```

For work done in Python itself, use `ProcessPoolExecutor` with a module-level function. Either way, make the number of workers a flag, default it to 1, and remember that every worker's memory counts against the one limit the container was given.

## Ask for memory, CPUs or a GPU

The decorator in `plname/__main__.py` states what one run needs, and the compute resource reserves it.

```python
MIN_MEMORY: str = "8Gi"  # Mi or Gi
MIN_CPU: str = "4000m"  # millicores: 4000m is four cores
MIN_GPU: int = 1  # 0 means no GPU
```

For a GPU plugin, also start the `Dockerfile` from an image with the right CUDA runtime for your framework, and say in the README which GPUs it was tested on. Ask for what the plugin needs to finish on typical data, not the most it could use: a run that exceeds its memory limit is killed, and a plugin that asks for more than any node has never starts.

## Write a plugin with no input directory

An `fs` plugin creates or fetches data and so has only an output directory. Give `main` two parameters instead of three:

```python
@chris_plugin(parser=parser, title=TITLE, category=CATEGORY)
def main(options: Namespace, outputDir: Path) -> int: ...
```

`chris_plugin` sees the signature and registers the plugin as type `fs`. Its command line is then `plname [--flags] outputdir/`.

## Report failure

Return an integer from `main`. The console command passes it to the shell as the exit status, and _ChRIS_ marks a run with a non-zero status as failed.

| Status | Meaning |
|---|---|
| 0 | The run did its job. |
| 1 | The run failed: nothing to process, or the work went wrong. |
| 2 | The plugin was called wrongly: a flag's value cannot be used. |

Print the reason to standard error before returning, in one line that names the plugin and says what to change. Let unexpected exceptions propagate: the traceback goes to standard error, the status is non-zero, and the log _ChRIS_ keeps shows where it happened. Do not catch an exception only to print it and return 0.

When some inputs succeed and others fail, decide and document which it is. A reasonable rule is: 0 if at least one input was processed, with a line per failure on standard error and a summary file in the output directory.

## Try a change in the container without rebuilding

Mount the package directory over the installed one. Find where it is installed, then mount:

```shell
docker build -t localhost/fnndsc/pl-plname .
site=$(docker run --rm localhost/fnndsc/pl-plname python -c "import plname, os; print(os.path.dirname(plname.__file__))")
docker run --rm -u "$(id -u):$(id -g)" \
    -v "$PWD/plname:$site:ro" \
    -v "$PWD/incoming:/incoming:ro" -v "$PWD/outgoing:/outgoing:rw" \
    localhost/fnndsc/pl-plname plname /incoming /outgoing
```

This is for a quick look only. It shows your checkout, not the image, so it hides exactly the packaging mistakes the next recipe finds. Rebuild if you changed `pyproject.toml` or the `Dockerfile`.

## Test inside the image

This is what CI does, and the one test that tells you the image itself is right.

```shell
docker build -t localhost/fnndsc/pl-plname .
docker run --rm -v "$PWD/tests:/tests:ro" -w /tmp localhost/fnndsc/pl-plname \
    sh -c "pip install -q pytest && pytest -p no:cacheprovider /tests --pyargs plname --doctest-modules"
```

Only `tests/` is mounted, and the working directory is `/tmp`. `import plname` can therefore find nothing except what `pip install .` put in the image. A subpackage without `__init__.py`, a data file with no `package-data` pattern, or a dependency missing from `pyproject.toml` fails here, and CI will not publish the image until it passes.

## Release

A release is a version number, an image with that tag, and a registration with _ChRIS_. CI does all three when you push a tag.

1. Set the version in `plname/__init__.py`:

    ```python
    __version__: str = "1.1.0"
    ```

2. Commit, open a pull request, and merge it once CI is green.
3. Tag the merge and push the tag. The tag is `v` followed by exactly that version; CI stops if they differ.

    ```shell
    git switch main && git pull
    git tag -a v1.1.0 -m "pl-plname 1.1.0"
    git push origin v1.1.0
    ```

4. Watch the workflow run through, then pull the image and run it once.

What gets published depends on which secrets the repository has (**Settings → Secrets and variables → Actions**). Repositories in the FNNDSC organization are normally given all four by the organization.

| Secrets | What CI then does |
|---|---|
| none | Pushes the image to `ghcr.io/<owner>/<repository>`. |
| `DOCKERHUB_USERNAME`, `DOCKERHUB_PASSWORD` | Also pushes to `docker.io/<owner>/<repository>`, and uses that name when registering. |
| `CHRISPROJECT_USERNAME`, `CHRISPROJECT_PASSWORD` | On a tag, registers the plugin with <https://cube.chrisproject.org>. The account must be an administrator there. |

To register with a different _ChRIS_, change `chris_url` and `compute_names` in the last steps of `.github/workflows/ci.yml`. To register by hand, produce the description and give it to that _ChRIS_'s administrator:

```shell
docker run --rm ghcr.io/fnndsc/pl-plname:1.1.0 \
    chris_plugin_info --dock-image ghcr.io/fnndsc/pl-plname:1.1.0 > description.json
```

A tag publishes to the world and a registered version cannot be replaced. If a release is wrong, fix it and release the next version.

## Build for other architectures

The workflow builds for `linux/amd64`. To add others, put `docker/setup-qemu-action` before the build steps in `ci.yml` and list the platforms in the **Push** step:

```yaml
platforms: linux/amd64,linux/arm64
```

Emulated builds are slow, and the in-image tests still run only on the runner's own architecture.
