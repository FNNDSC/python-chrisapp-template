# python-chrisapp-template

## What this is

[_ChRIS_](https://chrisproject.org) is a system for running chains, or pipelines, of analysis over data. Critically, _ChRIS_ is merely the scaffolding: the environment in which those pipelines run.

It is common to hear, for example, of _ChRIS_ analyzing images to classify a tumor. Understandably so: from an end user's perspective it is quite possible to upload a medical image and have _ChRIS_ return a tumor report. But it is not _ChRIS_ that analyzes the data. The analysis is done by _ChRIS_ programs, historically called _plugins_ since they _plug into_ _ChRIS_.

And therein lies the expansive power of the ecosystem.

> [!IMPORTANT]
> The analysis parts of _ChRIS_ are exactly the Python programs you already know how to write (with a very light sprinkling of imports). You don't need to learn a new API or change how you think -- provided the way you think is essentially command-line driven: Python programs that accept flags and arguments.

A plugin is a command-line program that reads files from one directory and writes files to another:

```shell
commandname [--flags] inputdir/ outputdir/
```

_ChRIS_ grew up in medical imaging, but nothing in the platform cares what a plugin computes. Code from any domain can be a plugin, as long as it keeps to that contract.

This repository is the template for writing one in Python: a complete, working plugin with placeholder names, ready to be renamed and filled with your own code.

## Why it exists

New developers to _ChRIS_ need a powerful and simple way to create plugins -- one that is hardly more complex than opening a text editor, typing Python code, and executing it.

This repository is that: an SDK, if you will, that serves two purposes. It creates a new containerized _ChRIS_ plugin, _and_, critically, it still allows for plain non-_ChRIS_ Python app development and debugging. You do not need a container, or _ChRIS_, to write a plugin and run it. You edit the code and run it, _on the metal_.

For that second purpose, the development kit gets a new developer up and running with a Python project set up the way one is today: a package with a `pyproject.toml`, a locked environment managed by [uv](https://docs.astral.sh/uv/), an installable command, tests, linting, and CI. None of it needs to be understood to get started.

One point of scope. This kit is for developing on your own machine, outside of _ChRIS_ itself. It is also possible to develop within a _ChRIS_ system -- create code, execute and debug it, then containerize it -- needing nothing more than a web browser or a shell connection to that system. That is a different route, and not what this repository covers.

## How to use it

You need git and [uv](docs/how-to.adoc#install-uv) -- nothing else, not even Python (uv fetches it).

1. On GitHub, click **Use this template** and name the new repository `pl-` plus your plugin's name, say `pl-brain-volume`.
2. Clone it, name it, install it:

    ```shell
    git clone https://github.com/YOU/pl-brain-volume.git && cd pl-brain-volume
    uv run --no-project bootstrap.py --title "Brain volume" --description "A ChRIS plugin that measures brain volume"
    uv sync --extra dev && source .venv/bin/activate
    ruff check --fix . && ruff format .
    ```

3. Run it:

    ```shell
    mkdir incoming && echo "hello ChRIS, I am a ChRIS plugin" > incoming/hello.txt
    brain_volume --word ChRIS incoming/ outgoing/
    cat outgoing/hello.count.txt
    ```

That prints `2`. You have a plugin called `brain_volume` which, for now, counts words (not much use, but it runs). Its code is in `brain_volume/brain_volume.py`. Open that in your editor, change it, run the command again -- no reinstall, no rebuild.

`pytest` runs the tests whenever you care to. The container can wait until you want to release.

## Documentation

- [Tutorial](docs/tutorial.adoc): your first plugin, from empty repository to released. Half an hour.
- [Concepts](docs/concepts.adoc): what _ChRIS_ does with a plugin, and what the imports are for.
- [How to](docs/how-to.adoc): one task at a time -- install uv, add a flag, a dependency, a data file, a program that is not Python, a GPU; release.
- [Troubleshooting](docs/troubleshooting.adoc): error messages, and what to do about them.
