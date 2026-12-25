# Tutorial: a plugin from empty repository to released

In about an hour you will build `pl-checksum`, a plugin that writes a checksum file beside every file it is given, and take it from the template to a released image registered with _ChRIS_. It is small on purpose: the steps are the same for a plugin that segments a brain.

You need git, [uv](https://docs.astral.sh/uv/getting-started/installation/), a GitHub account, and Docker for parts 6 and 7. uv fetches Python 3.11 or later itself if your machine has none. If _ChRIS_ itself is new to you, read [concepts.md](concepts.md) first; it takes ten minutes.

Every Python file on this page is shown whole and passes the lint and the tests the page describes.

## 1. Create the repository

On GitHub, open <https://github.com/FNNDSC/python-chrisapp-template> and click **Use this template → Create a new repository**. Name it `pl-checksum`. Plugin repositories are named `pl-` and then the plugin's name. Then clone it:

```shell
git clone https://github.com/YOU/pl-checksum.git
cd pl-checksum
```

## 2. Give it its names

The template works under the placeholder names `pl-plname` and `plname`. `bootstrap.py` replaces them everywhere, renames the package directory, and removes the files that belong to the template alone, itself included.

```shell
python bootstrap.py --title "File checksums" \
    --description "A ChRIS plugin that writes a checksum for every file of its input"
```

It takes the plugin's name from the directory, `pl-checksum`, and derives the Python package and command name from it: `checksum`. It prints each file it changed. `git status` shows the same, and nothing has been committed, so `git checkout . && git clean -fd` would undo it.

Now make an environment, install the plugin into it, and tidy up after the renaming:

```shell
uv sync --extra dev
source .venv/bin/activate
ruff check --fix . && ruff format .
```

`uv sync` makes `.venv/` and installs into it the plugin and everything it depends on, at the versions `uv.lock` records. The plugin is installed in "editable" mode: the `checksum` command runs the code in your checkout, so an edit takes effect without reinstalling. `--extra dev` adds the test and lint tools. On Windows the second line is `.venv\Scripts\activate`. The `ruff` line is needed once, because a new package name changes how imports sort and where long lines wrap.

Check that everything works, and commit:

```shell
pytest
checksum --help
git add -A && git commit -m "Bootstrap from python-chrisapp-template"
```

## 3. Look around

```
pl-checksum/
├── checksum/
│   ├── __init__.py      the version number, and what the package exports
│   ├── __main__.py      the command: flags, and the main that ChRIS runs
│   ├── checksum.py      the work: plain functions
│   ├── models.py        the records those functions take and return
│   ├── resources.py     reads data files shipped in the package
│   ├── counting/        a subpackage
│   └── data/banner.txt  a data file
├── tests/test_checksum.py
├── pyproject.toml       name, dependencies, what gets installed
├── setup.cfg            three metadata fields ChRIS needs
├── Dockerfile
└── .github/workflows/ci.yml
```

At the moment it is still the template's example, which counts a word in text files. Run it once to see the shape of a plugin run:

```shell
mkdir -p incoming/sub
echo "hello ChRIS" > incoming/a.txt
echo "more ChRIS"  > incoming/sub/b.txt
checksum --word ChRIS incoming/ outgoing/
find outgoing -type f
```

One output file per input file, at the same relative path. That mirroring is what most plugins do, and the template's `PathMapper` does the bookkeeping.

The division of labour between the files is the thing to keep as you change them:

- **`__main__.py` knows about the command line and _ChRIS_** and nothing about the work.
- **`checksum.py` knows about the work** and nothing about the command line, so a test can call it directly.
- **`models.py` holds the records** that pass between them, so no function hands another a bare dictionary.

## 4. Write the logic

### The part that knows nothing about directories

Hashing a file is a self-contained job, so it gets its own subpackage. Rename the example's subpackage and replace its module:

```shell
git mv checksum/counting checksum/hashing
git rm -q checksum/hashing/words.py
```

Create `checksum/hashing/digest.py`:

```python
"""Compute the digest of a file.

Key components:
    - ALGORITHMS: the digest algorithms the plugin offers.
    - file_digest: digest one file without reading it into memory at once.

Typical usage:
    file_digest(Path("scan.nii.gz"), "sha256")

Dependencies:
    Standard library only.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

ALGORITHMS: tuple[str, ...] = ("sha256", "sha1", "md5")
CHUNK_BYTES: int = 1_048_576


def file_digest(path: Path, algorithm: str = "sha256") -> str:
    """Compute the digest of one file, reading it a chunk at a time.

    Args:
        path: The file to read.
        algorithm: One of ``ALGORITHMS``.

    Returns:
        The digest as lowercase hexadecimal.

    Raises:
        ValueError: If ``algorithm`` is not one of ``ALGORITHMS``.

    Example:
        >>> import tempfile
        >>> path = Path(tempfile.mkdtemp()) / "hello.txt"
        >>> _ = path.write_text("hello")
        >>> file_digest(path, "md5")
        '5d41402abc4b2a76b9719d911017c592'
    """
    if algorithm not in ALGORITHMS:
        raise ValueError(f"unknown algorithm {algorithm!r}: choose one of {', '.join(ALGORITHMS)}")
    digest = hashlib.new(algorithm)
    with path.open("rb") as stream:
        while chunk := stream.read(CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()
```

Replace `checksum/hashing/__init__.py`, which says what the subpackage offers:

```python
"""Hashing: the part of the plugin that knows nothing about directories or ChRIS.

Key components:
    - ALGORITHMS: the digest algorithms the plugin offers.
    - file_digest: digest one file.

Typical usage:
    from checksum.hashing import file_digest

Dependencies:
    Standard library only.
"""

from __future__ import annotations

from checksum.hashing.digest import ALGORITHMS, file_digest

__all__: list[str] = ["ALGORITHMS", "file_digest"]
```

Notice what you did not do: nothing in `pyproject.toml` names `counting` or `hashing`. Every directory with an `__init__.py` under `checksum/` is installed.

The `Example:` in the docstring is a test. `pytest` runs every example it finds in the package, so the documentation cannot drift from the code.

### The records

Replace `checksum/models.py`:

```python
"""The records the plugin takes and returns.

Key components:
    - ChecksumOptions: what one run is told to do.
    - FileDigest: what happened to one input file.
    - RunSummary: what happened in the whole run.

Typical usage:
    options = ChecksumOptions(algorithm="sha1")

Dependencies:
    Standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_ALGORITHM: str = "sha256"
DEFAULT_PATTERN: str = "**/*"


@dataclass(frozen=True)
class ChecksumOptions:
    """What one run of the plugin is told to do.

    Attributes:
        algorithm: Digest algorithm, one of ``checksum.hashing.ALGORITHMS``.
        pattern: Glob, relative to the input directory, selecting the files to read.

    Example:
        >>> ChecksumOptions().algorithm
        'sha256'
    """

    algorithm: str = DEFAULT_ALGORITHM
    pattern: str = DEFAULT_PATTERN


@dataclass(frozen=True)
class FileDigest:
    """What happened to one input file.

    Attributes:
        inputFile: The file that was read.
        outputFile: The file the digest was written to.
        digest: The digest of ``inputFile``, as lowercase hexadecimal.

    Example:
        >>> FileDigest(Path("in/a.dat"), Path("out/a.dat.sha256"), "ab12").digest
        'ab12'
    """

    inputFile: Path
    outputFile: Path
    digest: str


@dataclass(frozen=True)
class RunSummary:
    """What happened in the whole run.

    Attributes:
        files: One record per input file, in the order they were read.

    Example:
        >>> RunSummary().files
        []
    """

    files: list[FileDigest] = field(default_factory=list)
```

### The work

Replace `checksum/checksum.py`:

```python
"""What the plugin does: write a checksum file for every selected file of the input tree.

Key components:
    - file_process: digest one file and write the digest.
    - run_execute: do that for every selected file.

Typical usage:
    summary = run_execute(ChecksumOptions(), Path("in"), Path("out"))

Dependencies:
    chris_plugin, for ``PathMapper``.
"""

from __future__ import annotations

from pathlib import Path

from chris_plugin import PathMapper

from checksum.hashing import file_digest
from checksum.models import ChecksumOptions, FileDigest, RunSummary


def file_process(inputFile: Path, outputFile: Path, options: ChecksumOptions) -> FileDigest:
    """Digest one file and write the digest, in the format ``sha256sum`` writes.

    Args:
        inputFile: File to read.
        outputFile: File to write the digest to. Its directory must exist.
        options: The algorithm to use.

    Returns:
        The record of what was read, written and computed.

    Example:
        >>> import tempfile
        >>> work = Path(tempfile.mkdtemp())
        >>> _ = (work / "a.txt").write_text("hello")
        >>> record = file_process(work / "a.txt", work / "a.txt.md5", ChecksumOptions("md5"))
        >>> (work / "a.txt.md5").read_text().split()
        ['5d41402abc4b2a76b9719d911017c592', 'a.txt']
    """
    digest: str = file_digest(inputFile, options.algorithm)
    outputFile.write_text(f"{digest}  {inputFile.name}\n", encoding="utf-8")
    return FileDigest(inputFile=inputFile, outputFile=outputFile, digest=digest)


def run_execute(options: ChecksumOptions, inputDir: Path, outputDir: Path) -> RunSummary:
    """Write a checksum file for every file of the input tree that the pattern selects.

    Args:
        options: The algorithm and the file pattern.
        inputDir: Directory to read. Never written to.
        outputDir: Directory to write. Created by the caller.

    Returns:
        One record per file read. No records if the pattern selected nothing.

    Example:
        >>> import tempfile
        >>> work = Path(tempfile.mkdtemp())
        >>> (work / "in").mkdir(); (work / "out").mkdir()
        >>> _ = (work / "in" / "a.txt").write_text("hello")
        >>> len(run_execute(ChecksumOptions(), work / "in", work / "out").files)
        1
    """
    mapper: PathMapper = PathMapper.file_mapper(
        inputDir,
        outputDir,
        glob=options.pattern,
        name_mapper=lambda relative, output: output / f"{relative}.{options.algorithm}",
        fail_if_empty=False,
    )
    records: list[FileDigest] = [
        file_process(inputFile, outputFile, options) for inputFile, outputFile in mapper
    ]
    return RunSummary(files=records)
```

`PathMapper.file_mapper` walks `inputDir`, selects the files the glob matches, and yields each with its counterpart under `outputDir`, creating directories as needed. The `name_mapper` says how an input path becomes an output path; here it appends the algorithm's name, so `sub/b.txt` becomes `sub/b.txt.sha256`. `fail_if_empty=False` lets the function return an empty summary, so that `main` decides what an empty run means.

In `checksum/__init__.py`, update the names the package exports: replace `CountOptions` with `ChecksumOptions` and `FileCount` with `FileDigest` throughout, and bring the docstring's first line and its usage example up to date.

### The command

In `checksum/__main__.py`, three things change.

The imports from the package become:

```python
from checksum import __version__
from checksum.checksum import run_execute
from checksum.hashing import ALGORITHMS
from checksum.models import DEFAULT_ALGORITHM, DEFAULT_PATTERN, ChecksumOptions, RunSummary
from checksum.resources import banner_read
```

The flags `--word`, `--pattern` and `--ignoreCase` are replaced by:

```python
parser.add_argument(
    "-a",
    "--algorithm",
    type=str,
    default=DEFAULT_ALGORITHM,
    choices=ALGORITHMS,
    help="digest algorithm",
)
parser.add_argument(
    "-p", "--pattern", type=str, default=DEFAULT_PATTERN, help="glob selecting the input files"
)
```

`choices` is the one extra that _ChRIS_ understands: the allowed values are added to the flag's help text in the form.

And the body of `main`, after its docstring, becomes:

```python
    print(banner_read(), end="", flush=True)
    checksumOptions: ChecksumOptions = ChecksumOptions(
        algorithm=options.algorithm, pattern=options.pattern
    )
    summary: RunSummary = run_execute(checksumOptions, inputDir, outputDir)
    if not summary.files:
        print(f"{parser.prog}: no file in {inputDir} matches {options.pattern!r}", file=sys.stderr)
        return EXIT_FAILED

    for record in summary.files:
        print(f"{record.digest}  {record.inputFile.relative_to(inputDir)}")
    print(f"{len(summary.files)} file(s), {options.algorithm}")
    return EXIT_OK
```

Update `main`'s docstring to match, and delete the `EXIT_USAGE` constant, which nothing uses now. Leave the comment at the top of the file about `from __future__ import annotations` alone, and do not add that import here: [troubleshooting.md](troubleshooting.md#a-chris-plugins-main-function-must-accept-its-options-as-its-first-argument) says why.

Try it:

```shell
rm -rf outgoing
checksum incoming/ outgoing/
cat outgoing/sub/b.txt.sha256
```

## 5. Test it

Replace `tests/test_checksum.py`:

```python
"""The plugin, tested three ways: its logic, its command, and its ChRIS description."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from chris_plugin.parameters import serialize

from checksum import ChecksumOptions, __version__, run_execute
from checksum.__main__ import EXIT_FAILED, EXIT_OK, main, parser
from checksum.hashing import file_digest
from checksum.resources import banner_read

IMAGE: str = f"docker.io/you/pl-checksum:{__version__}"
CONTENT: bytes = b"hello ChRIS"


@pytest.fixture(name="tree")
def _tree_make(tmp_path: Path) -> tuple[Path, Path]:
    """Make an input tree with two files, one in a subdirectory, and an output directory.

    Args:
        tmp_path: pytest's per-test temporary directory.

    Returns:
        The input directory and the output directory.
    """
    inputDir: Path = tmp_path / "incoming"
    outputDir: Path = tmp_path / "outgoing"
    (inputDir / "sub").mkdir(parents=True)
    outputDir.mkdir()
    (inputDir / "top.dat").write_bytes(CONTENT)
    (inputDir / "sub" / "deep.dat").write_bytes(CONTENT)
    return inputDir, outputDir


def test_file_digest_matchesHashlib(tmp_path: Path) -> None:
    """The digest is the one hashlib computes for the same bytes."""
    path: Path = tmp_path / "file.dat"
    path.write_bytes(CONTENT)
    assert file_digest(path, "sha256") == hashlib.sha256(CONTENT).hexdigest()


def test_file_digest_refusesUnknownAlgorithm(tmp_path: Path) -> None:
    """An algorithm the plugin does not offer is an error."""
    with pytest.raises(ValueError, match="unknown algorithm"):
        file_digest(tmp_path, "crc32")


def test_run_execute_mirrorsTheTree(tree: tuple[Path, Path]) -> None:
    """Each input file gets a checksum file at the same relative path."""
    inputDir, outputDir = tree
    summary = run_execute(ChecksumOptions(algorithm="md5"), inputDir, outputDir)
    expected: str = hashlib.md5(CONTENT).hexdigest()
    assert (outputDir / "top.dat.md5").read_text() == f"{expected}  top.dat\n"
    assert (outputDir / "sub" / "deep.dat.md5").exists()
    assert len(summary.files) == 2


def test_main_succeeds(tree: tuple[Path, Path], capsys: pytest.CaptureFixture[str]) -> None:
    """The decorated main, called as ChRIS calls it, returns 0 and reports what it did."""
    inputDir, outputDir = tree
    assert main(parser.parse_args([]), inputDir, outputDir) == EXIT_OK
    assert "2 file(s), sha256" in capsys.readouterr().out


def test_main_failsWhenNothingMatches(tree: tuple[Path, Path]) -> None:
    """A pattern that selects no file is a failed run."""
    inputDir, outputDir = tree
    assert main(parser.parse_args(["--pattern", "*.nii"]), inputDir, outputDir) == EXIT_FAILED


def test_parser_isWhatChrisAccepts() -> None:
    """Every flag serialises into the plugin description, and none is required."""
    specs = serialize(parser)
    assert {spec["name"] for spec in specs} == {"algorithm", "pattern"}
    assert all(spec["optional"] for spec in specs)


def test_dataFile_isInstalled() -> None:
    """The banner is read from inside the package, wherever the package is installed."""
    assert banner_read().strip()


def test_chris_plugin_info_describesThePlugin() -> None:
    """The description ChRIS registers names the command and the version."""
    binDir: Path = Path(sys.executable).parent
    environment: dict[str, str] = {
        **os.environ,
        "PATH": f"{binDir}{os.pathsep}{os.environ.get('PATH', '')}",
    }
    result = subprocess.run(
        [str(binDir / "chris_plugin_info"), "--dock-image", IMAGE],
        capture_output=True,
        text=True,
        env=environment,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    description = json.loads(result.stdout)
    assert description["type"] == "ds"
    assert description["selfexec"] == "checksum"
    assert description["version"] == __version__
```

Three kinds of test are in that file, and a plugin wants all three:

- **The logic**, called as functions, with no command line involved.
- **The command**, by calling the decorated `main` with parsed flags and two directories, exactly as _ChRIS_ does. No subprocess is needed.
- **The description**: `test_parser_isWhatChrisAccepts` fails if a flag cannot become a form field, and `test_chris_plugin_info_describesThePlugin` runs the tool that produces what _ChRIS_ registers.

Run the checks CI will run:

```shell
ruff check . && ruff format --check .
python style_check.py checksum tests
pytest
```

`ruff` checks formatting, imports, type hints and docstrings. `style_check.py` checks the conventions a linter cannot express: how functions are named and which sections a docstring has. If either complains, the message names the file, the line and the rule. Commit when all three are quiet:

```shell
git add -A && git commit -m "Checksum every file"
```

## 6. Build the image and test inside it

Edit the plugin's `README.md` first: its description, example and options table still describe word counting. Then build:

```shell
docker build -t localhost/you/pl-checksum .
```

Run the tests again, this time inside the image:

```shell
docker run --rm -v "$PWD/tests:/tests:ro" -w /tmp localhost/you/pl-checksum \
    sh -c "pip install -q pytest && pytest -p no:cacheprovider /tests --pyargs checksum --doctest-modules"
```

This is the test that matters most. Until now, `import checksum` has found the directory in your checkout. In this container only `tests/` is mounted, so `import checksum` can find only what `pip install .` put into the image. If you had forgotten an `__init__.py`, or added a data file without a `package-data` pattern, everything would have passed on your machine and failed here. CI runs this same command and will not publish an image that fails it.

Now run the plugin the way _ChRIS_ will, as an ordinary user with the input mounted read-only:

```shell
rm -rf outgoing && mkdir outgoing
docker run --rm -u "$(id -u):$(id -g)" \
    -v "$PWD/incoming:/incoming:ro" -v "$PWD/outgoing:/outgoing:rw" \
    localhost/you/pl-checksum checksum /incoming /outgoing
```

And look at what _ChRIS_ will be told about it:

```shell
docker run --rm localhost/you/pl-checksum \
    chris_plugin_info --dock-image docker.io/you/pl-checksum:1.0.0
```

That JSON is the plugin's registration: its name, version, image, resource needs, and one entry per flag. You never write it; it is read from your code.

## 7. Push, and let CI do it again

```shell
git push
```

Open the repository's **Actions** tab. The `ci` workflow runs two jobs:

1. **Lint and test**, on Python 3.11, 3.12, 3.13 and 3.14.
2. **Build, test and publish the image**: builds the image, runs the tests inside it, runs the installed command as an unprivileged user, and prints the description. On a push to `main` it then pushes the image to `ghcr.io/you/pl-checksum:latest`.

The second job does not start unless the first passes, and nothing is pushed unless the tests inside the image pass. Steps that need a secret your repository does not have are skipped, so the run is green without any configuration.

## 8. Release

The version is written in one place, `checksum/__init__.py`. It is `1.0.0`, which is right for a first release, so tag it:

```shell
git tag -a v1.0.0 -m "pl-checksum 1.0.0"
git push origin v1.0.0
```

The tag must be `v` followed by exactly the version in the file; CI checks, and stops if they differ. For the tag, the workflow also pushes the image as `:1.0.0`, and if the repository has the _ChRIS_ secrets, registers the plugin with <https://cube.chrisproject.org>. [How to release](how-to.md#release) lists the secrets and what each enables, and how to register with a different _ChRIS_.

For the next release, change `__version__`, merge, and tag again. A released version is never replaced.

## 9. Use it

Anyone can now run your plugin without installing anything:

```shell
apptainer exec docker://ghcr.io/you/pl-checksum:1.0.0 checksum incoming/ outgoing/
```

and once it is registered, a _ChRIS_ user can add **File checksums** to a feed after any other plugin, with `--algorithm` and `--pattern` offered as fields of a form.

## Where to go next

- Your real plugin probably needs a library, a data file, or a program that is not Python. Each is a short recipe in [how-to.md](how-to.md).
- When something fails with a message you do not recognise, look it up in [troubleshooting.md](troubleshooting.md).
- To try a plugin inside a complete _ChRIS_ on your own machine, see [miniChRIS](https://github.com/FNNDSC/miniChRIS-docker).
