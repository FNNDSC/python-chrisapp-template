"""Count words in text.

Key components:
    - occurrences_count: count a whole word in a string.
    - words_count: count all the words in a string.
    - frequencies_rank: the most frequent words in a string.

Typical usage:
    occurrences_count("ChRIS, a ChRIS plugin", "ChRIS")
    words_count("ChRIS, a ChRIS plugin")
    frequencies_rank("ChRIS, a ChRIS plugin", 1)

Dependencies:
    Standard library only.
"""

from __future__ import annotations

import re
from collections import Counter

from plname.models import WordFrequency

WORD_PATTERN: re.Pattern[str] = re.compile(r"\w+")


def occurrences_count(text: str, word: str, ignoreCase: bool = False) -> int:
    """Count how many times a whole word occurs in a text.

    The word must stand alone: ``brain`` is not counted inside ``brains``.

    Args:
        text: The text to search.
        word: The word to look for. Must not be empty.
        ignoreCase: Treat upper and lower case as the same.

    Returns:
        The number of occurrences. Zero if ``text`` is empty.

    Raises:
        ValueError: If ``word`` is empty.

    Example:
        >>> occurrences_count("hello ChRIS, I am a ChRIS plugin", "ChRIS")
        2
        >>> occurrences_count("Brain, brain, brains", "brain", ignoreCase=True)
        2
    """
    if not word:
        raise ValueError("word must not be empty")
    flags: int = re.IGNORECASE if ignoreCase else 0
    return len(re.findall(rf"(?<!\w){re.escape(word)}(?!\w)", text, flags))


def words_count(text: str) -> int:
    """Count all the words in a text.

    A word is a run of letters, digits and underscores, so punctuation
    separates words and is not counted.

    Args:
        text: The text to count in.

    Returns:
        The number of words. Zero if ``text`` is empty.

    Example:
        >>> words_count("hello ChRIS, I am a ChRIS plugin")
        7
    """
    return len(WORD_PATTERN.findall(text))


def frequencies_rank(text: str, limit: int, ignoreCase: bool = False) -> list[WordFrequency]:
    """Find the most frequent words of a text.

    Args:
        text: The text to count in.
        limit: How many words to return at most. Zero or less returns none.
        ignoreCase: Treat upper and lower case as the same; words are then
            reported in lower case.

    Returns:
        The words, most frequent first. Words that occur equally often are in
        alphabetical order.

    Example:
        >>> [(entry.word, entry.count) for entry in frequencies_rank("b a b c a b", 2)]
        [('b', 3), ('a', 2)]
        >>> frequencies_rank("b a b", 0)
        []
    """
    if limit <= 0:
        return []
    words: list[str] = WORD_PATTERN.findall(text.lower() if ignoreCase else text)
    ranked: list[tuple[str, int]] = sorted(
        Counter(words).items(), key=lambda item: (-item[1], item[0])
    )
    return [WordFrequency(word=word, count=count) for word, count in ranked[:limit]]
