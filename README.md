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

You need git and [uv](docs/how-to.adoc#install-uv). You do not need to install Python, because uv downloads it.

1. On GitHub, click **Use this template** and name the new repository. This example uses `pl-count_word`.

   The `pl-` prefix stands for "plugin". It is a convention among _ChRIS_ plugins, not a requirement. The part after the prefix, `count_word`, becomes the name of the Python package and of the command.

2. Clone the repository, set the names, and install:

    ```shell
    git clone https://github.com/YOU/pl-count_word.git && cd pl-count_word
    uv run --no-project bootstrap.py --title "Count a word" --description "A ChRIS plugin that counts a word in text files"
    uv sync --extra dev && source .venv/bin/activate
    ruff check --fix . && ruff format .
    ```

3. Run it:

    ```shell
    mkdir incoming && echo "hello ChRIS, I am a ChRIS plugin" > incoming/hello.txt
    count_word --word ChRIS incoming/ outgoing/
    cat outgoing/hello.count.txt
    ```

This prints `count: 2`, because the word `ChRIS` occurs twice in `hello.txt`. You now have a working plugin called `count_word`. It counts how often a word occurs in each text file, which is the example analysis that comes with the template.

The example has a few more flags, so that you can see how flags work before you write your own:

```shell
count_word --word ChRIS --total --percent --top 3 incoming/ outgoing/
cat outgoing/hello.count.txt
```

```
count: 2
total: 7
percent: 28.57
top: ChRIS 2, I 1, a 1
```

`--total` adds the number of words in the file, `--percent` adds the word's share of them, and `--top 3` adds the three most frequent words.

To make the plugin your own, replace the word counting with your analysis. It is in `count_word/count_word.py`. Open that file in your editor, change it, and run the command again. You do not need to reinstall or rebuild anything.

Run the tests at any time with `pytest`.

## When you want to ship it

The project already contains a `Dockerfile` and a GitHub Actions workflow. You do not have to write either one, and you can ignore both until you are ready to release.

- **Container.** `docker build -t pl-count_word .` builds the image. The [tutorial](docs/tutorial.adoc) covers this step. If the plugin fails only inside the container, you can [debug it there with your source mounted](docs/how-to.adoc#debug-in-the-container-with-your-source-mounted), without rebuilding the image after each change.
- **CI/CD.** On every push, the workflow runs the tests, builds the image, and runs the tests again inside the image. When you push a version tag, it publishes the image and registers the plugin with _ChRIS_. Publishing to Docker Hub and registering with _ChRIS_ need credentials, and the command `ci_setup` stores them for you. See [Release](docs/how-to.adoc#release).
- **Other ChRIS systems.** [Register the plugin with a ChRIS](docs/how-to.adoc#register-the-plugin-with-a-chris) explains how to add the plugin to a _ChRIS_ of your own or to the shared index of plugins.

## Documentation

- [Tutorial](docs/tutorial.adoc): build a first plugin, from an empty repository to a release. About half an hour.
- [Concepts](docs/concepts.adoc): what _ChRIS_ does with a plugin, and what each import is for.
- [How to](docs/how-to.adoc): instructions for single tasks, such as adding a flag, a dependency, a data file or a GPU, debugging in the container, releasing, and registering with a _ChRIS_.
- [Troubleshooting](docs/troubleshooting.adoc): error messages, with their causes and fixes.
