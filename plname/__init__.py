"""A ChRIS DS plugin that counts a word in every text file of its input.

This package is the template's worked example. It is laid out the way a real
plugin grows: the command in ``__main__``, the body in the module named after
the package, the records in ``models``, a subpackage (``counting``) for logic
worth its own directory, and a data file (``data/banner.txt``) read through
``resources``.

Key components:
    - __version__: the plugin's version, the one place it is written.
    - run_execute: the plugin's work, callable without the ChRIS machinery.
    - CountOptions, FileCount, RunSummary: the records it takes and returns.

Typical usage:
    from plname import CountOptions, run_execute

    summary = run_execute(CountOptions(word="ChRIS"), inputDir, outputDir)

Dependencies:
    chris_plugin. Python 3.11 or later.
"""

from __future__ import annotations

# Written before the imports below, which read it, and as a plain literal, so
# that the build and the release check can read it without importing anything.
__version__: str = "1.0.0"

from plname.models import CountOptions, FileCount, RunSummary
from plname.plname import run_execute

__all__: list[str] = [
    "CountOptions",
    "FileCount",
    "RunSummary",
    "__version__",
    "run_execute",
]
