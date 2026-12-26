"""The plugin, tested three ways: its logic, its command, and its ChRIS description.

The last two tests are the guard against "works in the checkout, broken in the
image": one reads a data file and a subpackage through the installed package,
the other asks ``chris_plugin_info`` for the description ChRIS will register.
CI runs this file a second time inside the built image, where only the
installed package can be imported.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from argparse import Namespace
from pathlib import Path

import pytest
from chris_plugin.parameters import serialize

from plname import RunSummary, __version__, run_execute
from plname.counting import frequencies_rank, occurrences_count, words_count
from plname.plname import EXIT_FAILED, EXIT_OK, EXIT_USAGE, main, parser
from plname.resources import banner_read

IMAGE: str = f"docker.io/fnndsc/pl-plname:{__version__}"


@pytest.fixture(name="tree")
def _tree_make(tmp_path: Path) -> tuple[Path, Path]:
    """Make an input tree with two text files, one in a subdirectory, and an output directory.

    Args:
        tmp_path: pytest's per-test temporary directory.

    Returns:
        The input directory and the output directory.
    """
    inputDir: Path = tmp_path / "incoming"
    outputDir: Path = tmp_path / "outgoing"
    (inputDir / "sub").mkdir(parents=True)
    outputDir.mkdir()
    (inputDir / "plain.txt").write_text("hello ChRIS, I am a ChRIS plugin")
    (inputDir / "sub" / "deep.txt").write_text("chris is not ChRISes")
    (inputDir / "skipped.dat").write_text("ChRIS")
    return inputDir, outputDir


def test_occurrences_count_wholeWordsOnly() -> None:
    """A word inside a longer word is not counted."""
    assert occurrences_count("brain brains Brain", "brain") == 1
    assert occurrences_count("brain brains Brain", "brain", ignoreCase=True) == 2


def test_occurrences_count_refusesEmptyWord() -> None:
    """An empty word is an error, not zero."""
    with pytest.raises(ValueError, match="empty"):
        occurrences_count("text", "")


def test_run_execute_mirrorsTheTree(tree: tuple[Path, Path]) -> None:
    """Each selected input file gets an output file at the same relative path."""
    inputDir, outputDir = tree
    summary: RunSummary = run_execute(parser.parse_args(["--word", "ChRIS"]), inputDir, outputDir)
    assert (outputDir / "plain.count.txt").read_text() == "count: 2\n"
    assert (outputDir / "sub" / "deep.count.txt").read_text() == "count: 0\n"
    assert not (outputDir / "skipped.count.txt").exists()
    assert summary.count == 2


def test_run_execute_reportsWhatIsAskedFor(tree: tuple[Path, Path]) -> None:
    """The total, the percentage and the most frequent words are reported on request."""
    inputDir, outputDir = tree
    options: Namespace = parser.parse_args(
        ["--word", "ChRIS", "--total", "--percent", "--top", "2"]
    )
    summary: RunSummary = run_execute(options, inputDir, outputDir)
    report: str = (outputDir / "plain.count.txt").read_text()
    assert report == "count: 2\ntotal: 7\npercent: 28.57\ntop: ChRIS 2, I 1\n"
    assert (summary.count, summary.total, summary.percent) == (2, 11, 18.18)


def test_words_count_ignoresPunctuation() -> None:
    """Punctuation separates words and is not a word."""
    assert words_count("hello ChRIS, I am a ChRIS plugin") == 7
    assert words_count("") == 0


def test_frequencies_rank_ordersByCountThenWord() -> None:
    """The most frequent word is first, and ties are alphabetical."""
    ranked = frequencies_rank("b a B c a b", 2, ignoreCase=True)
    assert [(entry.word, entry.count) for entry in ranked] == [("b", 3), ("a", 2)]
    assert frequencies_rank("b a b", 0) == []


def test_main_succeeds(tree: tuple[Path, Path], capsys: pytest.CaptureFixture[str]) -> None:
    """The decorated main, called as ChRIS calls it, returns 0 and reports the total."""
    inputDir, outputDir = tree
    options = parser.parse_args(["--word", "chris", "--ignoreCase"])
    assert main(options, inputDir, outputDir) == EXIT_OK
    assert "3  total, in 2 file(s)" in capsys.readouterr().out


def test_main_failsWhenNothingMatches(tree: tuple[Path, Path]) -> None:
    """A pattern that selects no file is a failed run."""
    inputDir, outputDir = tree
    assert main(parser.parse_args(["--pattern", "*.nii"]), inputDir, outputDir) == EXIT_FAILED


def test_main_refusesEmptyWord(tree: tuple[Path, Path]) -> None:
    """An unusable flag value is a usage error."""
    inputDir, outputDir = tree
    assert main(parser.parse_args(["--word", ""]), inputDir, outputDir) == EXIT_USAGE
    assert main(parser.parse_args(["--top", "-1"]), inputDir, outputDir) == EXIT_USAGE


def test_parser_isWhatChrisAccepts() -> None:
    """Every flag serialises into the plugin description, and none is required."""
    specs = serialize(parser)
    assert {spec["name"] for spec in specs} == {
        "word",
        "pattern",
        "ignoreCase",
        "total",
        "percent",
        "top",
    }
    assert all(spec["optional"] for spec in specs)


def test_dataFile_isInstalled() -> None:
    """The banner is read from inside the package, wherever the package is installed."""
    assert banner_read().strip()


def test_chris_plugin_info_describesThePlugin() -> None:
    """The description ChRIS registers names the command, the version and the authors."""
    binDir: Path = Path(sys.executable).parent
    # chris_plugin_info finds the plugin's command with shutil.which, so the
    # interpreter's own bin directory must be on PATH even when the venv is not activated.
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
    assert description["selfexec"] == "plname"
    assert description["version"] == __version__
    assert description["documentation"] == "https://github.com/FNNDSC/pl-plname"
    assert description["authors"] == "FNNDSC <dev@babyMRI.org>"
    assert description["license"] == "MIT"
