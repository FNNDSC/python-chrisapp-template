"""Lets ``python -m plname`` run the plugin. Nothing to edit here.

The plugin, its flags and ``main`` are in ``plname.py``.

Key components:
    - None of its own: it calls ``main``.

Typical usage:
    python -m plname --help

Dependencies:
    The package itself.
"""

from __future__ import annotations

import sys

from plname.plname import main

if __name__ == "__main__":
    # The decorator parses the command line and supplies the three arguments.
    sys.exit(main())  # pylint: disable=no-value-for-parameter
