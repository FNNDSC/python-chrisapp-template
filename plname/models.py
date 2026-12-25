"""The records plname returns.

Every value that crosses a function boundary and is more than a number or a
string is one of these, so a caller reads field names instead of remembering
what a tuple position or a dictionary key means. The options record is not
here: it lives in ``plname.py``, beside the function that reads it.

Key components:
    - WordFrequency: one word and how often it occurs.
    - FileCount: what was counted in one input file.
    - RunSummary: what was counted in the whole run.
    - percent_compute: a count as a percentage of a total.

Typical usage:
    summary = RunSummary([FileCount(inputFile, outputFile, count=2, total=7)])
    print(summary.count, summary.total, summary.percent)

Dependencies:
    Standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


def percent_compute(count: int, total: int) -> float:
    """Express a count as a percentage of a total.

    Args:
        count: The part.
        total: The whole.

    Returns:
        The percentage, rounded to two decimal places. Zero if ``total`` is zero.

    Example:
        >>> percent_compute(2, 7)
        28.57
        >>> percent_compute(0, 0)
        0.0
    """
    if total == 0:
        return 0.0
    return round(100 * count / total, 2)


@dataclass(frozen=True)
class WordFrequency:
    """One word and how often it occurs.

    Attributes:
        word: The word.
        count: How many times it occurs.

    Example:
        >>> WordFrequency("ChRIS", 2).count
        2
    """

    word: str
    count: int


@dataclass(frozen=True)
class FileCount:
    """What was counted in one input file.

    Attributes:
        inputFile: The file that was read.
        outputFile: The file the report was written to.
        count: How many times the word occurs in ``inputFile``.
        total: How many words ``inputFile`` holds.
        frequencies: The most frequent words, if they were asked for.

    Example:
        >>> record = FileCount(Path("in/a.txt"), Path("out/a.count.txt"), count=2, total=7)
        >>> record.count, record.total, record.percent
        (2, 7, 28.57)
    """

    inputFile: Path
    outputFile: Path
    count: int
    total: int = 0
    frequencies: list[WordFrequency] = field(default_factory=list)

    @property
    def percent(self) -> float:
        """The word's share of all the words in the file, as a percentage."""
        return percent_compute(self.count, self.total)


@dataclass(frozen=True)
class RunSummary:
    """What was counted in the whole run.

    Attributes:
        files: One record per input file, in the order they were read.

    Example:
        >>> first = FileCount(Path("in/a.txt"), Path("out/a.count.txt"), count=2, total=7)
        >>> second = FileCount(Path("in/b.txt"), Path("out/b.count.txt"), count=3, total=13)
        >>> summary = RunSummary([first, second])
        >>> summary.count, summary.total, summary.percent
        (5, 20, 25.0)
    """

    files: list[FileCount] = field(default_factory=list)

    @property
    def count(self) -> int:
        """Occurrences of the word across every file."""
        return sum(record.count for record in self.files)

    @property
    def total(self) -> int:
        """Words across every file."""
        return sum(record.total for record in self.files)

    @property
    def percent(self) -> float:
        """The word's share of all the words in every file, as a percentage."""
        return percent_compute(self.count, self.total)
