"""Counting: the part of plname that knows nothing about files or ChRIS.

An example, here to show that a plugin may have as many directories of code as
it needs. Nothing lists it anywhere: ``pyproject.toml`` installs every package
under the plugin's own, so a new directory with an ``__init__.py`` is part of
the plugin as soon as it exists. Delete it once your plugin does not use it.

Key components:
    - occurrences_count: count a whole word in a string.

Typical usage:
    from plname.counting import occurrences_count

    occurrences_count("a ChRIS plugin", "ChRIS")

Dependencies:
    Standard library only.
"""

from __future__ import annotations

from plname.counting.words import occurrences_count

__all__: list[str] = ["occurrences_count"]
