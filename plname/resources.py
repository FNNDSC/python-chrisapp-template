"""Read the data files that ship inside the package.

An example of shipping a data file. Delete it, and ``data/``, if your plugin
ships none. A file that is not Python (a banner, an atlas, a lookup table,
model weights) is installed only if ``pyproject.toml`` names it under
``[tool.setuptools.package-data]``, and is found at run time only through
``importlib.resources``. A path built from ``__file__`` or the working
directory works in a checkout and breaks in the image.

Key components:
    - DATA_DIRECTORY: where the data files live, relative to the package.
    - resource_read: read one data file as text.
    - banner_read: read the banner the plugin prints when it starts.

Typical usage:
    print(banner_read())

Dependencies:
    Standard library only.
"""

from __future__ import annotations

from importlib.resources import files

PACKAGE_NAME: str = "plname"
DATA_DIRECTORY: str = "data"
BANNER_FILE: str = "banner.txt"


def resource_read(name: str) -> str:
    """Read one of the package's data files as text.

    Args:
        name: File name inside the package's ``data`` directory.

    Returns:
        The file's contents, decoded as UTF-8.

    Example:
        >>> resource_read("banner.txt").strip() != ""
        True
    """
    return files(PACKAGE_NAME).joinpath(DATA_DIRECTORY, name).read_text(encoding="utf-8")


def banner_read() -> str:
    """Read the banner the plugin prints when it starts.

    Returns:
        The banner, ending in a newline.

    Example:
        >>> len(banner_read().splitlines()) > 1
        True
    """
    return resource_read(BANNER_FILE)
