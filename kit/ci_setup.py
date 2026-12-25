#!/usr/bin/env python3
"""Give this repository's CI the credentials it needs to publish the plugin.

The workflow in ``.github/workflows/ci.yml`` already tests, builds and pushes
the image to the GitHub registry with no setup at all. Two more things happen
only when the repository holds the matching secrets: pushing the image to
Docker Hub, and registering a release with ChRIS. This script asks for those
credentials and stores them as GitHub Actions secrets through the ``gh``
command, so nobody has to find the right settings page or spell the names.

A value is read from the environment variable of the secret's own name when
that is set, and asked for otherwise. Passwords are not echoed, are passed to
``gh`` on standard input and never on a command line, and are written nowhere
else.

Key components:
    - SecretPair: one username and password that switch on one CI step.
    - secretNames_parse: the names in the output of ``gh secret list``.
    - pair_describe: one line saying whether a pair is set and what it does.
    - pair_collect: the values for one pair, from the environment or the keyboard.
    - main: command-line entry point.

Typical usage:
    ci_setup            # ask, then store
    ci_setup --check    # only say what is set

Dependencies:
    Standard library only, and the GitHub command ``gh`` (https://cli.github.com),
    logged in with ``gh auth login``. Run from inside the plugin's repository.
    ``uv sync --extra dev`` installs this as the command ``ci_setup``.
"""

from __future__ import annotations

import argparse
import getpass
import os
import shutil
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import dataclass

EXIT_OK: int = 0
EXIT_FAILED: int = 1


@dataclass(frozen=True)
class SecretPair:
    """One username and password that together switch on one CI step.

    Attributes:
        service: Who the credentials belong to, as a person would say it.
        usernameSecret: Name of the secret holding the username.
        passwordSecret: Name of the secret holding the password or token.
        effect: What CI does once both are set.
        hint: Where to get the password, shown before asking for it.

    Example:
        >>> PAIRS[0].usernameSecret
        'DOCKERHUB_USERNAME'
    """

    service: str
    usernameSecret: str
    passwordSecret: str
    effect: str
    hint: str


PAIRS: tuple[SecretPair, ...] = (
    SecretPair(
        service="Docker Hub",
        usernameSecret="DOCKERHUB_USERNAME",
        passwordSecret="DOCKERHUB_PASSWORD",
        effect="also push the image to docker.io",
        hint="Use an access token with read and write scope, made on hub.docker.com under "
        "Account settings, Personal access tokens. Not your login password.",
    ),
    SecretPair(
        service="ChRIS (cube.chrisproject.org)",
        usernameSecret="CHRISPROJECT_USERNAME",
        passwordSecret="CHRISPROJECT_PASSWORD",
        effect="register the plugin with ChRIS when a version tag is pushed",
        hint="The account must be an administrator of that ChRIS.",
    ),
)


def gh_run(arguments: list[str], stdinText: str | None = None) -> subprocess.CompletedProcess[str]:
    """Run the ``gh`` command and capture what it prints.

    Args:
        arguments: Everything after ``gh``.
        stdinText: Text to give it on standard input, if any.

    Returns:
        The finished process. A non-zero status is returned, not raised.

    Example:
        >>> gh_run(["--version"]).returncode in (0, 1)  # doctest: +SKIP
        True
    """
    return subprocess.run(
        ["gh", *arguments], input=stdinText, capture_output=True, text=True, check=False
    )


def repository_find() -> tuple[str, str]:
    """Name the GitHub repository this directory belongs to.

    Returns:
        The ``owner/name`` and an empty string; or an empty string and a
        sentence saying why it could not be found and what to do.

    Example:
        >>> repository_find()  # doctest: +SKIP
        ('you/pl-brain-volume', '')
    """
    if shutil.which("gh") is None:
        return "", "the GitHub command `gh` is not installed: see https://cli.github.com"
    if gh_run(["auth", "status"]).returncode != 0:
        return "", "`gh` is not logged in: run `gh auth login` and try again"
    found: subprocess.CompletedProcess[str] = gh_run(
        ["repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"]
    )
    if found.returncode != 0 or not found.stdout.strip():
        return "", "this directory is not a clone of a GitHub repository `gh` can see"
    return found.stdout.strip(), ""


def secretNames_parse(listing: str) -> set[str]:
    """Pick the secret names out of the output of ``gh secret list``.

    Args:
        listing: What the command printed: one secret per line, name first.

    Returns:
        The names. Empty when there are no secrets.

    Example:
        >>> secretNames_parse("DOCKERHUB_USERNAME  Updated 2026-01-02")
        {'DOCKERHUB_USERNAME'}
        >>> secretNames_parse("")
        set()
    """
    names: set[str] = set()
    for line in listing.splitlines():
        fields: list[str] = line.split()
        if fields:
            names.add(fields[0])
    return names


def pair_describe(pair: SecretPair, present: set[str]) -> str:
    """Say in one line whether a pair of secrets is set, and what follows.

    Args:
        pair: The pair to report on.
        present: Names of the secrets the repository has.

    Returns:
        A line for the terminal.

    Example:
        >>> pair_describe(PAIRS[0], {"DOCKERHUB_USERNAME", "DOCKERHUB_PASSWORD"})
        '  set      Docker Hub: CI will also push the image to docker.io'
        >>> pair_describe(PAIRS[0], {"DOCKERHUB_USERNAME"})
        '  half set Docker Hub: DOCKERHUB_PASSWORD is missing, so CI will not also push ...'
        >>> pair_describe(PAIRS[0], set())
        '  not set  Docker Hub: CI will not also push the image to docker.io'
    """
    hasUsername: bool = pair.usernameSecret in present
    hasPassword: bool = pair.passwordSecret in present
    if hasUsername and hasPassword:
        return f"  set      {pair.service}: CI will {pair.effect}"
    if hasUsername or hasPassword:
        missing: str = pair.passwordSecret if hasUsername else pair.usernameSecret
        verb: str = " ".join(pair.effect.split()[:2])
        return f"  half set {pair.service}: {missing} is missing, so CI will not {verb} ..."
    return f"  not set  {pair.service}: CI will not {pair.effect}"


def pair_collect(pair: SecretPair, environment: Mapping[str, str]) -> dict[str, str]:
    """Get the two values of a pair, from the environment or by asking.

    Args:
        pair: The pair to collect.
        environment: Environment variables; a value found here is not asked for.

    Returns:
        Secret name to value, for both secrets; empty if the pair was skipped
        by giving no username, or left incomplete.

    Example:
        >>> pair_collect(PAIRS[0], {"DOCKERHUB_USERNAME": "me", "DOCKERHUB_PASSWORD": "token"})
        {'DOCKERHUB_USERNAME': 'me', 'DOCKERHUB_PASSWORD': 'token'}
    """
    username: str = environment.get(pair.usernameSecret, "")
    password: str = environment.get(pair.passwordSecret, "")
    if not (username and password):
        print(f"\n{pair.service}: lets CI {pair.effect}.")
        print(f"  {pair.hint}")
        username = username or input("  Username (Enter to skip): ").strip()
        if not username:
            return {}
        password = password or getpass.getpass("  Password or token (not shown): ").strip()
    if not password:
        print("  No password given; skipped.")
        return {}
    return {pair.usernameSecret: username, pair.passwordSecret: password}


def secrets_store(repository: str, values: dict[str, str]) -> list[str]:
    """Store values as GitHub Actions secrets of a repository.

    Args:
        repository: The ``owner/name`` to store them on.
        values: Secret name to value.

    Returns:
        One sentence per secret that could not be stored. Empty on success.

    Example:
        >>> secrets_store("you/pl-brain-volume", {})
        []
    """
    problems: list[str] = []
    for name, value in values.items():
        done: subprocess.CompletedProcess[str] = gh_run(
            ["secret", "set", name, "--repo", repository], stdinText=value
        )
        if done.returncode != 0:
            problems.append(f"{name} was not stored: {done.stderr.strip()}")
    return problems


def arguments_parse(argv: list[str] | None) -> argparse.Namespace:
    """Read the command line.

    Args:
        argv: The arguments, or None for those of the running program.

    Returns:
        The parsed flags: ``check`` and ``yes``.

    Example:
        >>> arguments_parse(["--check"]).check
        True
    """
    parser = argparse.ArgumentParser(
        description="Store the credentials this repository's CI publishes with."
    )
    parser.add_argument("--check", action="store_true", help="only say which are set")
    parser.add_argument("--yes", action="store_true", help="store without asking to confirm")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Report which publishing secrets are set, then ask for and store the rest.

    Args:
        argv: The arguments, or None for those of the running program.

    Returns:
        0 on success, 1 if `gh` is unusable or a secret could not be stored.

    Example:
        >>> main(["--check"])  # doctest: +SKIP
        0
    """
    options: argparse.Namespace = arguments_parse(argv)
    repository, problem = repository_find()
    if problem:
        print(f"ci_setup: {problem}", file=sys.stderr)
        return EXIT_FAILED

    present: set[str] = secretNames_parse(gh_run(["secret", "list", "--repo", repository]).stdout)
    print(f"Repository: {repository}")
    print(f"  always   CI pushes the image to ghcr.io/{repository.lower()} (no secret needed)")
    for pair in PAIRS:
        print(pair_describe(pair, present))
    if options.check:
        return EXIT_OK

    values: dict[str, str] = {}
    for pair in PAIRS:
        if not {pair.usernameSecret, pair.passwordSecret} <= present:
            values.update(pair_collect(pair, os.environ))
    if not values:
        print("\nNothing to store.")
        return EXIT_OK

    print(f"\nAbout to store on {repository}: {', '.join(values)}")
    if not options.yes and input("Go ahead? [y/N] ").strip().lower() not in ("y", "yes"):
        print("Nothing stored.")
        return EXIT_OK
    problems: list[str] = secrets_store(repository, values)
    for sentence in problems:
        print(f"ci_setup: {sentence}", file=sys.stderr)
    if problems:
        return EXIT_FAILED
    print("Stored. The next push uses them.")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
