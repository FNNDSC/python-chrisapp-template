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

The simplest way to write and run a Python program is to open a text editor, save a script (say `myprog.py`), and run it with `python myprog.py`. This repository -- an SDK, if you will -- aspires to stay as close to that model as possible for a _ChRIS_ plugin, while handing you a full modern Python application: packaging, a lock file managed by [uv](https://docs.astral.sh/uv/), linting, tests, a container and CI.

Many frameworks generate a fair number of files when they bootstrap a project. Still, only one of them really belongs to the developer, who can get started there without understanding the rest. Same here: the development kit builds the project, and your plugin lives in one file.

> [!TIP]
> Pick a name for your plugin, run the builder, edit one file, and run it. No container, no rebuild -- every edit is live.

It is also possible to develop within a _ChRIS_ system itself, where all you need is a web browser or a shell connection. That is not the scope of this repository: this is the way to build _ChRIS_ applications on your own metal.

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

`pytest` runs the tests whenever you care to.

## When you want to ship it

The project already has a `Dockerfile` and a GitHub Actions workflow. You write neither, and you need neither until now.

- **Container**: `docker build -t pl-brain-volume .` -- see [the tutorial](docs/tutorial.adoc). When something fails only in the container, [mount your source into it](docs/how-to.adoc#debug-in-the-container-with-your-source-mounted) and debug there, without rebuilding.
- **CI/CD**: every push runs the tests, builds the image, and runs the tests again inside it. A version tag publishes the image and registers the plugin with _ChRIS_. Credentials, if you want Docker Hub or _ChRIS_ registration, are one command: `python ci_setup.py` -- see [How to: release](docs/how-to.adoc#release). Getting a plugin into a _ChRIS_ of your own is [an advanced topic](docs/how-to.adoc#register-the-plugin-with-a-chris).

## Documentation

- [Tutorial](docs/tutorial.adoc): your first plugin, from empty repository to released. Half an hour.
- [Concepts](docs/concepts.adoc): what _ChRIS_ does with a plugin, and what the imports are for.
- [How to](docs/how-to.adoc): one task at a time -- install uv, add a flag, a dependency, a data file, a program that is not Python, a GPU; debug in the container; release; register with a _ChRIS_.
- [Troubleshooting](docs/troubleshooting.adoc): error messages, and what to do about them.
