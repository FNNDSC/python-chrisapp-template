#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyfiglet>=1.0"]
# ///
"""Turn a fresh copy of python-chrisapp-template into your own ChRIS plugin.

The template works as it is, under the placeholder names ``pl-plname`` (the
plugin) and ``plname`` (its Python package and command). This script replaces
those names, and the placeholder title, description, organization and email,
everywhere they occur; renames the package directory to match; swaps the
template's README for the plugin's; and removes what belongs to the template
alone, itself included. It needs nothing but Python, touches nothing outside
this directory, and makes no commit: ``git diff`` shows what it did and
``git checkout . && git clean -fd`` undoes it.

Key components:
    - PluginIdentity: the names and words that replace the placeholders.
    - packageName_derive: the Python package name a plugin name implies.
    - identity_validate: refuse names that would not work.
    - text_rewrite: replace the placeholders in one file's text.
    - slant_render: a name in the slanted figlet font.
    - banner_render: the banner the plugin prints when it starts.
    - template_apply: rewrite, rename and remove files on disk.
    - main: command-line entry point.

Typical usage:
    python bootstrap.py --name pl-brain_volume --title "Brain volume" \
        --description "A ChRIS plugin that measures brain volume"
    python bootstrap.py --name pl-brain_volume --dry-run

Dependencies:
    Python 3.11 or later, and optionally ``pyfiglet``, which draws the plugin's
    name in the slanted figlet font that ChRIS plugins show by convention.
    ``uv run --no-project bootstrap.py`` reads the block at the top of this file
    and supplies it; run with plain ``python`` and without it, the banner is a
    plain box. Run from a copy of the template that has not been bootstrapped yet.
"""

from __future__ import annotations

import argparse
import keyword
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

PLACEHOLDER_PLUGIN: str = "pl-plname"
PLACEHOLDER_PACKAGE: str = "plname"
PLACEHOLDER_ORGANIZATION: str = "FNNDSC"
PLACEHOLDER_EMAIL: str = "dev@babyMRI.org"
PLACEHOLDER_TITLE: str = "Count a word in text files"
PLACEHOLDER_DESCRIPTION: str = (
    "A ChRIS plugin that counts occurrences of a word in every text file of its input"
)

# The description as plname/plname.py holds it. It is replaced as a whole, so
# that a longer one can be written over several lines.
PLACEHOLDER_ASSIGNMENT: str = f'DESCRIPTION: str = (\n    "{PLACEHOLDER_DESCRIPTION}"\n)\n'
DESCRIPTION_NAME: str = "DESCRIPTION: str = "
# The longest line the lint rules of the generated plugin allow.
LINE_MAX: int = 100
INDENT: str = "    "
# A title is written on one line of Python, and must fit it.
TITLE_MAX: int = 80
# The longest description GitHub accepts for a repository.
DESCRIPTION_MAX: int = 350

PLUGIN_README: str = "README.plugin.md"
README: str = "README.md"
BANNER: str = "data/banner.txt"
BANNER_WIDTH: int = 44
# Wide enough that a long plugin name is drawn on one row.
SLANT_WIDTH: int = 200
# The last entry is what an editable install of the template leaves behind.
TEMPLATE_ONLY: tuple[str, ...] = (
    "docs",
    ".github/workflows/template.yml",
    "bootstrap.py",
    "plname.egg-info",
)
SKIPPED_DIRECTORIES: frozenset[str] = frozenset(
    {".git", ".venv", "venv", "__pycache__", ".ruff_cache", ".pytest_cache", "build", "dist"}
)
# Never rewritten: this script, and the checker, which is the same in every plugin.
SKIPPED_FILES: frozenset[str] = frozenset({"bootstrap.py", "style_check.py"})
PLUGIN_PREFIXES: tuple[str, ...] = ("pl-", "dbg-", "ep-")
PLUGIN_NAME_PATTERN: re.Pattern[str] = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
PACKAGE_BOUNDARY: re.Pattern[str] = re.compile(
    rf"(?<![A-Za-z0-9_]){PLACEHOLDER_PACKAGE}(?![A-Za-z0-9])"
)

EXIT_OK: int = 0
EXIT_USAGE: int = 2


@dataclass(frozen=True)
class PluginIdentity:
    """The names and words that replace the template's placeholders.

    Attributes:
        pluginName: Name of the plugin and of its repository and image, e.g. ``pl-brain_volume``.
        packageName: Name of the Python package and of the command, e.g. ``brain_volume``.
        title: A few words shown as the plugin's title in ChRIS.
        description: One sentence saying what the plugin does.
        organization: GitHub organization or user that owns the repository.
        email: Contact address of the authors.

    Example:
        >>> PluginIdentity("pl-x", "x", "X", "Does x", "me", "me@example.org").packageName
        'x'
    """

    pluginName: str
    packageName: str
    title: str
    description: str
    organization: str
    email: str


def packageName_derive(pluginName: str) -> str:
    """Work out the Python package name a plugin name implies.

    The ``pl-`` prefix is dropped, and anything that cannot be part of a Python
    name becomes an underscore.

    Args:
        pluginName: Name of the plugin, e.g. ``pl-brain_volume``.

    Returns:
        A lowercase name, e.g. ``brain_volume``. Not checked for validity; see
        ``identity_validate``.

    Example:
        >>> packageName_derive("pl-Brain-Volume")
        'brain_volume'
        >>> packageName_derive("dcm2niix")
        'dcm2niix'
    """
    stem: str = pluginName
    for prefix in PLUGIN_PREFIXES:
        if stem.startswith(prefix):
            stem = stem[len(prefix) :]
            break
    return re.sub(r"[^a-z0-9]+", "_", stem.lower()).strip("_")


def identity_validate(identity: PluginIdentity) -> list[str]:
    """Find what is wrong with a set of names, before anything is changed.

    Args:
        identity: The names to check.

    Returns:
        One sentence per problem. Empty if the names can be used.

    Example:
        >>> identity_validate(PluginIdentity("pl-x", "json", "X", "Does x", "me", "a@b.c"))
        ['package name "json" is a module of the Python standard library; choose another']
        >>> identity_validate(PluginIdentity("pl-x", "x", "X", "Does x", "me", "a@b.c"))
        []
        >>> identity_validate(PluginIdentity("pl-x", "x", "X", "d" * 351, "me", "a@b.c"))
        ['description is 351 characters long; the most allowed is 350']
    """
    problems: list[str] = []
    package: str = identity.packageName
    if not PLUGIN_NAME_PATTERN.match(identity.pluginName):
        problems.append(f'plugin name "{identity.pluginName}" may hold only letters, digits, . _ -')
    if not package.isidentifier() or keyword.iskeyword(package) or package != package.lower():
        problems.append(f'package name "{package}" is not a lowercase Python name')
    elif package in sys.stdlib_module_names:
        problems.append(
            f'package name "{package}" is a module of the Python standard library; choose another'
        )
    limits: tuple[tuple[str, str, int], ...] = (
        ("title", identity.title, TITLE_MAX),
        ("description", identity.description, DESCRIPTION_MAX),
    )
    for label, value, most in limits:
        if not value.strip() or any(char in value for char in '\n"\\'):
            problems.append(
                f"{label} must be one line, not empty, without double quotes or backslashes"
            )
        if len(value) > most:
            problems.append(f"{label} is {len(value)} characters long; the most allowed is {most}")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", identity.organization):
        problems.append(f'organization "{identity.organization}" is not a GitHub owner name')
    if not re.fullmatch(r"[^@\s]+@[^@\s]+", identity.email):
        problems.append(f'email "{identity.email}" is not an address')
    return problems


def text_split(text: str, width: int) -> list[str]:
    """Cut a text into pieces no longer than a width, at spaces where it can.

    A space stays at the end of the piece before the cut, so the pieces joined
    with nothing between them are the text again.

    Args:
        text: The text to cut.
        width: The most characters a piece may hold. At least 1.

    Returns:
        The pieces, in order. One piece if the text fits.

    Example:
        >>> text_split("counts every word", 8)
        ['counts ', 'every ', 'word']
        >>> text_split("abcdefghij", 4)
        ['abcd', 'efgh', 'ij']
    """
    pieces: list[str] = []
    rest: str = text
    while len(rest) > width:
        cut: int = rest.rfind(" ", 0, width) + 1
        if cut == 0:
            cut = width
        pieces.append(rest[:cut])
        rest = rest[cut:]
    pieces.append(rest)
    return pieces


def description_render(description: str) -> str:
    """Write the plugin's description as the Python assignment the plugin's file holds.

    The result is laid out as ``ruff format`` would lay it out, and no line of
    it is longer than the lint rules allow, whatever the description's length:
    on one line if it fits, in parentheses if not, and as several string
    literals, which Python joins, if it is longer than a line.

    Args:
        description: One sentence on what the plugin does. No quotes or backslashes.

    Returns:
        The assignment to ``DESCRIPTION``, ending in a newline.

    Example:
        >>> print(description_render("Measures brains"), end="")
        DESCRIPTION: str = "Measures brains"
        >>> block = description_render("word " * 30)
        >>> block.splitlines()[0], block.splitlines()[-1]
        ('DESCRIPTION: str = (', ')')
        >>> len(block.splitlines()), max(len(line) for line in block.splitlines())
        (4, 96)
    """
    quotes: int = 2
    if len(DESCRIPTION_NAME) + len(description) + quotes <= LINE_MAX:
        return f'{DESCRIPTION_NAME}"{description}"\n'
    pieces: list[str] = text_split(description, LINE_MAX - len(INDENT) - quotes)
    lines: str = "".join(f'{INDENT}"{piece}"\n' for piece in pieces)
    return f"{DESCRIPTION_NAME}(\n{lines})\n"


def text_rewrite(text: str, identity: PluginIdentity) -> str:
    """Replace every placeholder in one file's text.

    The organization is replaced only where it names the plugin's owner or
    author. ``FNNDSC/upload-chris-plugin`` and the other FNNDSC projects the
    template refers to are left alone.

    Args:
        text: Contents of a template file.
        identity: The names and words to put in.

    Returns:
        The text with the placeholders replaced. Unchanged if it held none.

    Example:
        >>> me = PluginIdentity("pl-bv", "bv", "Brain volume", "Measures", "acme", "a@b.c")
        >>> text_rewrite("uses: FNNDSC/upload-chris-plugin@v1", me)
        'uses: FNNDSC/upload-chris-plugin@v1'
        >>> text_rewrite("docker.io/fnndsc/pl-plname: plname.__main__", me)
        'docker.io/acme/pl-bv: bv.__main__'
    """
    owner: str = PLACEHOLDER_ORGANIZATION
    plugin: str = PLACEHOLDER_PLUGIN
    literal: list[tuple[str, str]] = [
        (f"{owner}/{plugin}", f"{identity.organization}/{identity.pluginName}"),
        (
            f"{owner.lower()}/{plugin}",
            f"{identity.organization.lower()}/{identity.pluginName.lower()}",
        ),
        (f"{owner} <{PLACEHOLDER_EMAIL}>", f"{identity.organization} <{identity.email}>"),
        (f"author = {owner}", f"author = {identity.organization}"),
        (PLACEHOLDER_EMAIL, identity.email),
        (PLACEHOLDER_DESCRIPTION, identity.description),
        (PLACEHOLDER_TITLE, identity.title),
        (plugin, identity.pluginName),
    ]
    text = text.replace(PLACEHOLDER_ASSIGNMENT, description_render(identity.description))
    for old, new in literal:
        text = text.replace(old, new)
    return PACKAGE_BOUNDARY.sub(identity.packageName, text)


def slant_render(text: str) -> str:
    """Draw text in the slanted figlet font, the convention for a ChRIS plugin's title.

    Args:
        text: What to draw, usually the plugin's name.

    Returns:
        Several lines of text ending in a newline, with no trailing spaces; or
        an empty string when ``pyfiglet`` is not installed.

    Example:
        >>> len(slant_render("pl-bv").splitlines()) in (0, 6)
        True
    """
    try:
        import pyfiglet
    except ImportError:
        return ""
    drawn: str = pyfiglet.figlet_format(text, font="slant", width=SLANT_WIDTH)
    lines: list[str] = [line.rstrip() for line in drawn.splitlines()]
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines) + "\n"


def banner_render(identity: PluginIdentity, slant: str = "") -> str:
    """Draw the banner the plugin prints when it starts.

    Args:
        identity: Supplies the plugin's name and title.
        slant: The plugin's name already drawn by ``slant_render``, if it could be.

    Returns:
        The slanted name with the title beneath it; or, with no slanted name,
        a box holding the name and the title. Either ends in a newline.

    Example:
        >>> me = PluginIdentity("pl-bv", "bv", "Brain volume", "Measures", "acme", "a@b.c")
        >>> print(banner_render(me), end="")
        +--------------------------------------------+
        |  pl-bv                                     |
        |  Brain volume                              |
        +--------------------------------------------+
        >>> print(banner_render(me, "/pl-bv/" + chr(10)), end="")
        /pl-bv/
        <BLANKLINE>
        Brain volume
    """
    if slant:
        return f"{slant}\n{identity.title}\n"
    width: int = max(BANNER_WIDTH, len(identity.pluginName) + 4, len(identity.title) + 4)
    rule: str = "+" + "-" * width + "+"
    rows: list[str] = [f"|  {line:<{width - 2}}|" for line in (identity.pluginName, identity.title)]
    return "\n".join([rule, *rows, rule]) + "\n"


def files_list(root: Path) -> list[Path]:
    """List the template's files that may hold a placeholder.

    Args:
        root: The template's directory.

    Returns:
        Every regular file under ``root``, sorted, leaving out version control,
        virtual environments, caches, and the files this script never rewrites.

    Example:
        >>> import tempfile
        >>> work = Path(tempfile.mkdtemp())
        >>> (work / ".git").mkdir()
        >>> _ = (work / ".git" / "config").write_text("")
        >>> _ = (work / "pyproject.toml").write_text("")
        >>> [path.name for path in files_list(work)]
        ['pyproject.toml']
    """
    found: list[Path] = []
    for path in sorted(root.rglob("*")):
        relative: Path = path.relative_to(root)
        if SKIPPED_DIRECTORIES.intersection(relative.parts) or path.name in SKIPPED_FILES:
            continue
        if any(part.endswith(".egg-info") for part in relative.parts):
            continue
        if path.is_file() and not path.is_symlink():
            found.append(path)
    return found


def renamedPath_derive(relative: Path, identity: PluginIdentity) -> Path:
    """Work out where a template file lives once the package is renamed.

    Args:
        relative: Path of a file, relative to the template's directory.
        identity: Supplies the package name.

    Returns:
        The path with ``plname`` replaced in every part that is exactly
        ``plname``, ``plname.py`` or ``test_plname.py``; and ``README.md`` for
        the plugin's README.

    Example:
        >>> me = PluginIdentity("pl-bv", "bv", "Brain volume", "Measures", "acme", "a@b.c")
        >>> renamedPath_derive(Path("plname/plname.py"), me).as_posix()
        'bv/bv.py'
        >>> renamedPath_derive(Path("README.plugin.md"), me).as_posix()
        'README.md'
    """
    if relative.as_posix() == PLUGIN_README:
        return Path(README)
    renames: dict[str, str] = {
        PLACEHOLDER_PACKAGE: identity.packageName,
        f"{PLACEHOLDER_PACKAGE}.py": f"{identity.packageName}.py",
        f"test_{PLACEHOLDER_PACKAGE}.py": f"test_{identity.packageName}.py",
    }
    return Path(*[renames.get(part, part) for part in relative.parts])


def template_apply(root: Path, identity: PluginIdentity, dryRun: bool = False) -> list[str]:
    """Rewrite, rename and remove the template's files so they become the plugin's.

    Args:
        root: The template's directory.
        identity: The names and words to put in.
        dryRun: Report what would change and change nothing.

    Returns:
        One line per file changed, moved or removed, in the order it was done.

    Example:
        >>> import tempfile
        >>> work = Path(tempfile.mkdtemp())
        >>> (work / "plname" / "data").mkdir(parents=True)
        >>> _ = (work / "plname" / "plname.py").write_text('NAME = "plname"')
        >>> _ = (work / "README.md").write_text("the template")
        >>> _ = (work / "README.plugin.md").write_text("# pl-plname")
        >>> me = PluginIdentity("pl-bv", "bv", "Brain volume", "Measures", "acme", "a@b.c")
        >>> for line in template_apply(work, me): print(line.split("  (")[0])
        remove   README.md
        move     README.plugin.md -> README.md
        move     plname/plname.py -> bv/bv.py
        write    bv/data/banner.txt
        >>> (work / "bv" / "bv.py").read_text(), (work / "README.md").read_text()
        ('NAME = "bv"', '# pl-bv')
    """
    actions: list[str] = []
    removals: list[Path] = [root / README, *(root / name for name in TEMPLATE_ONLY)]
    for path in removals:
        if not path.exists():
            continue
        actions.append(f"remove   {path.relative_to(root).as_posix()}")
        if dryRun:
            continue
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()

    removed: set[Path] = set(removals)
    for path in files_list(root):
        if path in removed or removed.intersection(path.parents):
            continue
        actions.extend(_file_convert(root, path, identity, dryRun))

    banner: Path = Path(identity.packageName) / BANNER
    slant: str = slant_render(identity.pluginName)
    note: str = "" if slant else "  (a plain box: run with uv for the slanted figlet title)"
    actions.append(f"write    {banner.as_posix()}{note}")
    if not dryRun:
        (root / banner).parent.mkdir(parents=True, exist_ok=True)
        (root / banner).write_text(banner_render(identity, slant), encoding="utf-8")
        _emptyDirectories_remove(root / PLACEHOLDER_PACKAGE)
    return actions


def _file_convert(root: Path, path: Path, identity: PluginIdentity, dryRun: bool) -> list[str]:
    """Rewrite one file's placeholders and move it to its new name.

    Args:
        root: The template's directory.
        path: The file, under ``root``.
        identity: The names and words to put in.
        dryRun: Report and change nothing.

    Returns:
        A line if the file's text changes and a line if it moves; empty if neither.
    """
    relative: Path = path.relative_to(root)
    target: Path = renamedPath_derive(relative, identity)
    actions: list[str] = []
    try:
        text: str | None = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = None
    rewritten: str | None = None if text is None else text_rewrite(text, identity)
    if target != relative:
        actions.append(f"move     {relative.as_posix()} -> {target.as_posix()}")
    elif rewritten != text:
        actions.append(f"rewrite  {relative.as_posix()}")
    if dryRun:
        return actions
    if rewritten is not None and rewritten != text:
        path.write_text(rewritten, encoding="utf-8")
    if target != relative:
        (root / target).parent.mkdir(parents=True, exist_ok=True)
        path.rename(root / target)
    return actions


def _emptyDirectories_remove(directory: Path) -> None:
    """Remove a directory tree that holds no files, such as the old package directory.

    Args:
        directory: Top of the tree. Left alone if it is missing or holds a file.
    """
    if not directory.is_dir():
        return
    if any(path.is_file() for path in directory.rglob("*")):
        return
    shutil.rmtree(directory)


def organization_guess(root: Path) -> str:
    """Guess who owns the repository from the address of its ``origin`` remote.

    Args:
        root: The repository's directory.

    Returns:
        The owner in ``github.com/<owner>/<repository>``, or the template's
        own organization if there is no remote or git is not installed.

    Example:
        >>> import tempfile
        >>> organization_guess(Path(tempfile.mkdtemp()))
        'FNNDSC'
    """
    try:
        result: subprocess.CompletedProcess[str] = subprocess.run(
            ["git", "-C", str(root), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return PLACEHOLDER_ORGANIZATION
    match: re.Match[str] | None = re.search(
        r"[:/]([^/:]+)/[^/]+?(?:\.git)?$", result.stdout.strip()
    )
    return match.group(1) if result.returncode == 0 and match else PLACEHOLDER_ORGANIZATION


def parser_build(root: Path) -> argparse.ArgumentParser:
    """Build the command line, with defaults taken from the directory the script is in.

    Args:
        root: The template's directory; its name is the default plugin name.

    Returns:
        The parser.

    Example:
        >>> parser_build(Path("/src/pl-brain_volume")).parse_args([]).name
        'pl-brain_volume'
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description="Turn this copy of python-chrisapp-template into your own ChRIS plugin.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--name", default=root.name, help="plugin, repository and image name")
    parser.add_argument(
        "--package", default=None, help="Python package and command name (default: from --name)"
    )
    parser.add_argument(
        "--title", default=None, help="a few words shown as the title in ChRIS (default: --name)"
    )
    parser.add_argument(
        "--description", default=PLACEHOLDER_DESCRIPTION, help="one sentence on what it does"
    )
    parser.add_argument(
        "--organization", default=organization_guess(root), help="GitHub owner of the repository"
    )
    parser.add_argument("--email", default=PLACEHOLDER_EMAIL, help="contact address of the authors")
    parser.add_argument(
        "--dry-run", action="store_true", help="show what would change and change nothing"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the script.

    Args:
        argv: Command-line arguments; the process's own if omitted.

    Returns:
        0 when the template was converted (or would be, with ``--dry-run``), 2
        when the names cannot be used or the template was already converted.

    Example:
        >>> main(["--name", "not a name", "--dry-run"])
        2
    """
    root: Path = Path(__file__).resolve().parent
    arguments: argparse.Namespace = parser_build(root).parse_args(argv)
    identity: PluginIdentity = PluginIdentity(
        pluginName=arguments.name,
        packageName=arguments.package or packageName_derive(arguments.name),
        title=arguments.title or arguments.name,
        description=arguments.description,
        organization=arguments.organization,
        email=arguments.email,
    )

    problems: list[str] = identity_validate(identity)
    if not (root / PLACEHOLDER_PACKAGE).is_dir():
        problems.append(f"no {PLACEHOLDER_PACKAGE}/ directory here: already bootstrapped?")
    if identity.pluginName == "python-chrisapp-template":
        problems.append("give your plugin a name: --name pl-something")
    if problems:
        for problem in problems:
            print(f"bootstrap: {problem}", file=sys.stderr)
        return EXIT_USAGE

    print(f"plugin   {identity.organization}/{identity.pluginName}")
    print(f"command  {identity.packageName}")
    print(f"title    {identity.title}")
    print()
    for action in template_apply(root, identity, dryRun=arguments.dry_run):
        print(action)
    print()
    if arguments.dry_run:
        print("Dry run: nothing was changed.")
        return EXIT_OK
    print("Done. Next:")
    print("  uv sync --extra dev && . .venv/bin/activate")
    print("  ruff check --fix . && ruff format .   # re-sort and re-wrap for the new names")
    print(f"  pytest && {identity.packageName} --help")
    print(f"Then make it yours: edit {identity.packageName}/{identity.packageName}.py")
    print('  git add -A && git commit -m "Bootstrap from python-chrisapp-template"')
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
