"""The records plname takes and returns.

Every value that crosses a function boundary and is more than a number or a
string is one of these, so a caller reads field names instead of remembering
what a tuple position or a dictionary key means.

Key components:
    - CountOptions: what one run is told to do.
    - FileCount: what happened to one input file.
    - RunSummary: what happened in the whole run.

Typical usage:
    options = CountOptions(word="ChRIS", pattern="**/*.txt")

Dependencies:
    Standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_WORD: str = "ChRIS"
DEFAULT_PATTERN: str = "**/*.txt"


@dataclass(frozen=True)
class CountOptions:
    """What one run of the plugin is told to do.

    Attributes:
        word: The word to count. Must not be empty.
        pattern: Glob, relative to the input directory, selecting the files to read.
        ignoreCase: Count ``chris`` and ``ChRIS`` as the same word.

    Example:
        >>> CountOptions(word="brain").pattern
        '**/*.txt'
    """

    word: str = DEFAULT_WORD
    pattern: str = DEFAULT_PATTERN
    ignoreCase: bool = False


@dataclass(frozen=True)
class FileCount:
    """What happened to one input file.

    Attributes:
        inputFile: The file that was read.
        outputFile: The file the count was written to.
        count: How many times the word occurs in ``inputFile``.

    Example:
        >>> FileCount(Path("in/a.txt"), Path("out/a.count.txt"), 2).count
        2
    """

    inputFile: Path
    outputFile: Path
    count: int


@dataclass(frozen=True)
class RunSummary:
    """What happened in the whole run.

    Attributes:
        files: One record per input file, in the order they were read.

    Example:
        >>> first = FileCount(Path("in/a.txt"), Path("out/a.count.txt"), 2)
        >>> second = FileCount(Path("in/b.txt"), Path("out/b.count.txt"), 3)
        >>> summary = RunSummary([first, second])
        >>> summary.total
        5
    """

    files: list[FileCount] = field(default_factory=list)

    @property
    def total(self) -> int:
        """Occurrences of the word across every file."""
        return sum(record.count for record in self.files)
