"""A ChRIS DS plugin that counts a word in every text file of its input.

The file to edit is ``plname.py``.

It holds the flags, the analysis and ``main``. The rest is laid out the way a
real plugin grows, and can be left alone until needed: the records in
``models``, a subpackage (``counting``) for logic worth its own directory, and
a data file (``data/banner.txt``) read through ``resources``.

Key components:
    - __version__: the plugin's version, the one place it is written.
    - parser: the plugin's flags.
    - run_execute: the plugin's work, callable without the command line.
    - FileCount, RunSummary: the records it returns.

Typical usage:
    from plname import parser, run_execute

    summary = run_execute(parser.parse_args(["--word", "ChRIS"]), inputDir, outputDir)

Dependencies:
    chris_plugin. Python 3.11 or later.
"""

from __future__ import annotations

# Written before the imports below, which read it, and as a plain literal, so
# that the build and the release check can read it without importing anything.
__version__: str = "1.0.0"

from plname.models import FileCount, RunSummary
from plname.plname import parser, run_execute

__all__: list[str] = [
    "FileCount",
    "RunSummary",
    "__version__",
    "parser",
    "run_execute",
]
