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

The template is not empty. It contains a complete, working example plugin that counts how often a word occurs in text files. You do not write that example. The steps below make your own copy of the template, give the copy a name, and run the example. After that you replace the example's analysis with your own.

This walkthrough names the copy `pl-count_word`, after what the example does. Use the name of your own plugin instead.

You need git and [uv](docs/how-to.adoc#install-uv). You do not need to install Python, because uv downloads it.

### 1. Make your copy

On GitHub, click **Use this template** and name the new repository `pl-count_word`.

The `pl-` prefix stands for "plugin". It is a convention among _ChRIS_ plugins, not a requirement. The part after the prefix, `count_word`, becomes the name of the Python package and of the command.

Clone the new repository:

```shell
git clone https://github.com/YOU/pl-count_word.git
cd pl-count_word
```

### 2. Name it and install it

```shell
uv run --no-project bootstrap.py --title "Count a word" --description "A ChRIS plugin that counts a word in text files"
uv sync --extra dev
source .venv/bin/activate
ruff check --fix . && ruff format .
```

What each command does:

1. `bootstrap.py` renames the template. The template's files use the placeholder names `pl-plname` and `plname`. The script replaces them with `pl-count_word` and `count_word`. It reads the plugin name from the name of the directory you are in, so the directory must be called `pl-count_word`. The title can be up to 80 characters and the description up to 350; each is one line, with no double quotes or backslashes. The script checks this before it changes anything. It deletes itself when it is done.
2. `uv sync` creates a Python environment in `.venv/` and installs the plugin and its development tools into it.
3. `source .venv/bin/activate` makes the command `count_word` available in this terminal.
4. The `ruff` line reformats the code. The new names change the length of some lines and the order of some imports. You only need this once.

### 3. Run the example

Create an input directory with one text file, and run the plugin on it:

```shell
mkdir incoming
echo "hello ChRIS, I am a ChRIS plugin" > incoming/hello.txt
count_word --word ChRIS incoming/ outgoing/
```

The terminal shows this:

```
           __                             __                             __
    ____  / /     _________  __  ______  / /_   _      ______  _________/ /
   / __ \/ /_____/ ___/ __ \/ / / / __ \/ __/  | | /| / / __ \/ ___/ __  /
  / /_/ / /_____/ /__/ /_/ / /_/ / / / / /_    | |/ |/ / /_/ / /  / /_/ /
 / .___/_/      \___/\____/\__,_/_/ /_/\__/____|__/|__/\____/_/   \__,_/
/_/                                      /_____/

Count a word
       2  hello.txt
       2  total, in 1 file(s)
{"duration": 0.018231, "endedAt": "2026-12-25T18:46:30-05:00", "errors": [], "host": {"cwd": "/home/you/pl-count_word", "hostname": "your-computer", "pid": 2081507, "platform": "Linux-6.8.0-146-generic-x86_64-with-glibc2.39", "timestamp": "2026-12-25T18:46:30-05:00", "user": "you"}, "name": "count_word", "returncode": 0, "startedAt": "2026-12-25T18:46:30-05:00", "status": true}
```

There are three parts:

- The plugin's name, drawn in large letters, and its title. `bootstrap.py` made this banner from the name you chose.
- One line for each input file with the number of times the word was found, and a line with the total. The word `ChRIS` occurs twice in `hello.txt`.
- One line of JSON. This is not an error. It is a record of the run: how long it took, on which computer, and whether it succeeded. The values on your computer will differ: the times, the process number, and your own computer name, user name and directory in place of `your-computer`, `you` and `/home/you/pl-count_word`. [Concepts](docs/concepts.adoc#timed) explains it.

The plugin also wrote one output file for the input file:

```shell
cat outgoing/hello.count.txt
```

```
count: 2
```

### 4. Try the other flags

The example has three more flags, so that you can see how flags work before you write your own:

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

`--total` adds the number of words in the file, `--percent` adds the word's share of them, and `--top 3` adds the three most frequent words. `count_word --help` lists all the flags.

### 5. Make it your own

The file to edit is named after your plugin. The builder took the name you gave it, dropped the `pl-` prefix, and used the rest as the name of the Python package, of the command, and of this file:

| You named the plugin | The command is | The file to edit is |
|---|---|---|
| `pl-count_word` | `count_word` | `count_word/count_word.py` |
| `pl-brain_volume` | `brain_volume` | `brain_volume/brain_volume.py` |
| nothing yet (the template as it comes) | `plname` | `plname/plname.py` |

A name has to be something Python accepts, so the builder also lowercases it and turns anything else into an underscore: `pl-Brain-Volume` gives `brain_volume` too. When it finishes, the builder prints the path of the file for you.

Open that file. It holds the whole plugin: the flags at the top, then the analysis, then `main`. Find the function `file_process`. It is called once for every input file: it reads the file, counts the words, and writes one output file. This is where your analysis goes. Replace what the function does with your own work and run the command again. The command runs the code in your directory, so you do not need to reinstall or rebuild anything after an edit.

Three other things are in the same file:

- The flags, near the top. To add one, add a `parser.add_argument` line; its value is then `options.<name>` inside `file_process`.
- `run_execute`, below `file_process`, walks the input directory and calls `file_process` for each file it finds. You can leave it alone at first.
- `main`, at the bottom, is the function _ChRIS_ runs. You can leave it alone at first too.

Run the tests at any time with `pytest`. They test the word counting, so they will fail when you change the analysis, and you then change the tests to match. The [tutorial](docs/tutorial.adoc) goes through one complete change: the analysis, a new flag, and the tests.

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
