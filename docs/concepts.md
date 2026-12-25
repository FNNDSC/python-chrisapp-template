# Concepts: what ChRIS does with a plugin

You can write a plugin knowing only that it reads one directory and writes another. This page is for when you want to know why, and what happens around your program when _ChRIS_ runs it.

## A plugin is a program with two directories

```shell
commandname [--flags] inputdir/ outputdir/
```

The program may read anything under `inputdir/` and may write anything under `outputdir/`. It should treat the input as read-only and write nowhere else, apart from scratch space such as `/tmp`. It takes its settings from flags, prints progress to standard output and problems to standard error, and exits with status 0 if it worked and anything else if it did not.

Nothing in that contract mentions _ChRIS_, and that is deliberate. A plugin can be run by a person at a shell, by a batch scheduler, or by _ChRIS_, and it cannot tell which.

## ChRIS runs plugins as a tree

In _ChRIS_ an analysis is a **feed**: a tree of plugin runs. The first run brings data in. Every other run takes the output directory of the run above it as its input directory, and its own output becomes the input of whatever is attached below. A run never changes its input, so several different plugins can be attached to the same result without disturbing one another, and any step can be re-run or branched from.

```
          pl-dircopy            (brings data in)
               │
          pl-dcm2niix           (DICOM → NIfTI)
           ┌───┴────┐
   pl-brain-volume  pl-mri-preview
```

Your plugin is one box in that picture. It never sees the tree; it sees two directories.

## Three kinds of plugin

| Type | Directories | Role |
|---|---|---|
| `ds`, data synthesis | input and output | Transforms data. Nearly every plugin is this, and so is the template. |
| `fs`, feed synthesis | output only | Creates data from nothing or fetches it from elsewhere, and so can start a feed. |
| `ts`, topology synthesis | input and output | Changes the shape of the tree, for example joining several branches into one. |

`chris_plugin` works out which you wrote from the signature of your `main`: three parameters `(options, inputdir, outputdir)` is a `ds` plugin, two `(options, outputdir)` is an `fs` plugin. A `ts` plugin must say so with `plugin_type="ts"`.

## What happens when ChRIS runs your plugin

1. **A user fills in a form.** _ChRIS_ shows a form with one field per flag of your plugin. It knows the flags because, at release, a description of the plugin was registered: its name, version, image, resource needs, and every flag with its type, default and help text. That description is produced from your code by a tool called `chris_plugin_info`; you do not write it.
2. **_ChRIS_ starts your image.** It is run on a compute resource, which may be Docker, Podman, Kubernetes, or an HPC cluster through Apptainer. The input and output directories are mounted into the container and your command is run with the user's flags and those two paths.
3. **Your program runs.** It may be run as a user other than root, with a user ID you did not choose, in a container whose root file system is read-only. Write only to the output directory and `/tmp`.
4. **_ChRIS_ keeps the result.** Everything in the output directory is stored, along with what your program printed and its exit status. A non-zero exit status marks the run as failed.

This is why a few things that look like matters of taste are rules:

- **Flags must be simple.** Each becomes a form field, so each is a string, an integer, a float or a true/false switch, with a default. A flag that takes a list, a subcommand, or a custom action cannot be described and the plugin will refuse to register.
- **The plugin must be installed, not copied.** _ChRIS_ runs the command by name. The image has to contain the plugin as an installed Python package with a console command, which is what `pip install .` in the `Dockerfile` does.
- **The version is part of the identity.** A plugin is registered as a name and a version, bound to an image tag. A registered version is never replaced; a change is a new version.
- **Resource needs are declared.** `min_memory_limit`, `min_cpu_limit` and `min_gpu_limit` in the `@chris_plugin` decorator are what the compute resource reserves for each run.

## What `chris_plugin` does for you

The template's only dependency is the [`chris_plugin`](https://github.com/FNNDSC/chris_plugin) library. It supplies three things:

- **`@chris_plugin`**, the decorator on `main`. It adds the directory arguments to your parser, parses the command line, checks that the input directory exists and creates the output directory, then calls your function with the parsed flags and two `pathlib.Path` objects. Called with arguments, as a test does, it skips the parsing and just calls your function.
- **`chris_plugin_info`**, a command installed beside your plugin. It imports your plugin, reads the decorator's metadata and your parser, and prints the description _ChRIS_ registers.
- **`PathMapper`**, a helper that walks the input directory and gives you pairs of an input file and the matching output path, creating output directories as it goes. Most plugins do the same thing to every file, and this removes the bookkeeping.

## Where the pieces of ChRIS are

You do not need these to write a plugin, but the names come up.

- **CUBE** is the _ChRIS_ backend: it holds users, feeds, files and the plugin registry, and it is what a plugin is registered with. The public instance is <https://cube.chrisproject.org>.
- **A compute resource** is somewhere CUBE can run containers. A plugin is registered for one or more of them by name.
- **ChRIS_ui** is the web interface in which a user builds a feed.
- **miniChRIS** is a complete _ChRIS_ in Docker Compose, for trying a plugin against the real thing on your own machine. The template's own tests use it.
