"""Count whole words in text.

Key components:
    - occurrences_count: count a whole word in a string.

Typical usage:
    occurrences_count("ChRIS, a ChRIS plugin", "ChRIS")

Dependencies:
    Standard library only.
"""

from __future__ import annotations

import re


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
