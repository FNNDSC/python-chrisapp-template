# pl-plname

[![ci](https://github.com/FNNDSC/pl-plname/actions/workflows/ci.yml/badge.svg)](https://github.com/FNNDSC/pl-plname/actions/workflows/ci.yml)
[![MIT License](https://img.shields.io/github/license/FNNDSC/pl-plname)](LICENSE)

**Count a word in text files.** A ChRIS plugin that counts occurrences of a word in every text file of its input

<!-- Replace this paragraph. Say why the plugin exists, for a reader who has never
     heard of it: what data it takes, what it produces, and who needs that. -->

`pl-plname` is a [_ChRIS_](https://chrisproject.org) plugin: a command-line program that reads files from an input directory and writes files to an output directory. It runs in _ChRIS_ as a step of an analysis, and equally from a shell.

## What it does

For every file under the input directory that matches `--pattern`, `plname` writes a file with the same relative path and the suffix `.count.txt`. That file holds the number of times `--word` occurs. On request it also holds the number of words in the file, the word's share of them as a percentage, and the most frequent words.

```
incoming/                 outgoing/
├── notes.txt       →     ├── notes.count.txt
└── sub/                  └── sub/
    └── more.txt    →         └── more.count.txt
```

## Running it

With [Apptainer](https://apptainer.org):

```shell
apptainer exec docker://ghcr.io/fnndsc/pl-plname plname --word ChRIS incoming/ outgoing/
```

With Docker:

```shell
docker run --rm -u "$(id -u):$(id -g)" \
    -v "$PWD/incoming:/incoming:ro" -v "$PWD/outgoing:/outgoing:rw" \
    ghcr.io/fnndsc/pl-plname plname --word ChRIS /incoming /outgoing
```

In _ChRIS_, add the plugin to a feed after any plugin whose output holds text files.

With `--total --percent --top 3`, the output file for an input that reads `hello ChRIS, I am a ChRIS plugin` is:

```
count: 2
total: 7
percent: 28.57
top: ChRIS 2, I 1, a 1
```

## Options

| Flag | Default | Meaning |
|---|---|---|
| `-w`, `--word` | `ChRIS` | Word to count. Whole words only. |
| `-p`, `--pattern` | `**/*.txt` | Glob selecting the input files, relative to the input directory. |
| `-i`, `--ignoreCase` | off | Treat upper and lower case as the same. |
| `-t`, `--total` | off | Also report the number of words in each file. |
| `-P`, `--percent` | off | Also report the word's share of all the words, as a percentage. |
| `-n`, `--top` | `0` | Also report this many of the most frequent words. |
| `-V`, `--version` | | Print the version and exit. |

`plname --help` prints the same list. The exit status is 0 on success, 1 if no input file matched, and 2 if a flag's value cannot be used.

## Development

```shell
uv sync --extra dev && source .venv/bin/activate
plname --help
```

The plugin is in one file, `plname/plname.py`: its flags, the analysis, and `main`. Edit that file and run the command again. You do not need to reinstall or rebuild anything.

```shell
pytest                                   # the tests
ruff check --fix . && ruff format .      # tidy up
```

To run the tests the way CI does, run them inside the image. There, Python can only import the installed package, so files missing from the image are detected:

```shell
docker build -t localhost/fnndsc/pl-plname .
docker run --rm -v "$PWD/tests:/tests:ro" -w /tmp localhost/fnndsc/pl-plname \
    sh -c "pip install -q pytest && pytest -p no:cacheprovider /tests --pyargs plname --doctest-modules"
```

To release, set `__version__` in `plname/__init__.py`, merge the change, and push a git tag that is `v` followed by the same version. CI then builds the image, tests inside it, publishes it, and registers the plugin with _ChRIS_. Publishing to Docker Hub and registering with _ChRIS_ need credentials. Run `ci_setup` once to store them as secrets of the repository.

This plugin was made from [python-chrisapp-template](https://github.com/FNNDSC/python-chrisapp-template). The template's [documentation](https://github.com/FNNDSC/python-chrisapp-template/tree/main/docs) explains how to add dependencies, subpackages, data files and other programs, how to release, and how to fix common errors.
