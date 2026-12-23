# local-take

[![Release](https://img.shields.io/github/v/release/jacob-adm/local-take?style=flat-square&color=0F6378&label=release)](https://github.com/jacob-adm/local-take/releases/latest) [![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https://raw.githubusercontent.com/jacob-adm/local-take/main/pyproject.toml&style=flat-square&color=0F6378&label=python)](https://github.com/jacob-adm/local-take/blob/main/pyproject.toml) [![Licence](https://img.shields.io/github/license/jacob-adm/local-take?style=flat-square&color=0F6378&label=licence)](https://github.com/jacob-adm/local-take#license)

local-take lets an agent make short video clips with sound on a Mac, using a model that runs on
that Mac, without filling its memory or disk. It checks that a clip fits before starting, runs
one at a time, stops a running clip before the disk is full, and records how each was made.

A video model needs more memory than most programs, and macOS moves what does not fit to the
disk. On the Mac this was built on (M4 Pro, 48 GB, other programs open), one two-second clip made
without the engine's low-memory mode added 17 GB of swap files and left 11 GB of free disk. The
engine reported success. With that mode, which local-take always uses, a six-second clip at
1280x704 lowered free disk by 0.1 GB at most.

The clips come from [LTX-2.5](https://huggingface.co/Lightricks/LTX-2.5) by Lightricks, run by
[ltx-2-mlx](https://github.com/dgrauet/ltx-2-mlx). local-take contains neither. `setup` installs
both from their own sources, at fixed versions, and compares every model file with a checksum.

## Example output

One frame of a two-second clip, as the model made it:

<p align="center"><img src="https://raw.githubusercontent.com/jacob-adm/local-take/main/docs/screenshots/garden.jpg" alt="A frame of a generated clip, a brick house seen across a wet winter garden"></p>

```sh
local-take --json make --seed 3 "A narrow winter garden behind a brick house, light rain, 35mm film, still camera."
```

The end of its record. It took 125.5 seconds on an M4 Pro, and free disk was never below 28 GB:

```text
  "elapsed_s": 125.5,
  "lowest_disk_free": 28088602624,
  "highest_swap_used": 8172538429,
  "errors": []
}
```

## Requirements

- A Mac with Apple silicon. Tested on one machine, an M4 Pro with 48 GB. A clip starts only with
  16 GB of available memory and 10 GB of free disk.
- About 53 GB of free disk for `setup`, which downloads 45.2 GB.
- Python 3.9 or later, git, [uv](https://docs.astral.sh/uv/) and ffmpeg.

## Install

From GitHub:

```
pip install git+https://github.com/jacob-adm/local-take
local-take setup
```

From a clone:

```
git clone https://github.com/jacob-adm/local-take
cd local-take
pip install .
local-take setup
```

`setup` prints what it would install and the model's license, and stops. Read the license, then
run `local-take setup --accept-license`. The model is free for personal use, and for commercial
use by an entity with less than $10 million of annual revenue; the license has the exact terms.

## How it works

1. **Check.** The engine, the size of every model file, free disk, available memory and whether
   another take is running. Anything short, and nothing starts.
2. **Run.** One engine process, in its low-memory mode and offline. A lock covers every session
   and agent of the same user, and is released only when the engine has ended.
3. **Watch.** Free disk and swap are read every two seconds. Below 5 GB of free disk, that engine
   and what it started are stopped, and nothing else.
4. **Record.** The clip, an image of stills, the engine's log, and one JSON object with the
   prompt, seed, size, time, lowest free disk and highest swap.

## Commands

```
local-take [--json] check
local-take [--json] make|start [--size WxH] [--frames N] [--seed N] [--image FILE] PROMPT
local-take [--json] status [ID]
local-take [--json] stop ID
local-take [--json] verify
local-take setup [--accept-license]
local-take mcp
local-take --version
```

`make` waits for the clip and `start` returns at once. See [Commands](https://github.com/jacob-adm/local-take/blob/main/docs/commands.md).

## Quick start

A two-second test, then the same shot larger and longer:

```sh
local-take make "A narrow winter garden behind a brick house, light rain, 35mm film, still camera."
local-take make --size 1280x704 --frames 145 "A narrow winter garden behind a brick house, light rain, 35mm film, still camera."
```

As an MCP server, in the configuration of an agent that starts servers over stdio:

```json
{"mcpServers": {"local-take": {"command": "local-take", "args": ["mcp"]}}}
```

## Documentation

- [For agents](https://github.com/jacob-adm/local-take/blob/main/docs/AGENTS.md): how an agent makes a clip and reports it.
- [Commands](https://github.com/jacob-adm/local-take/blob/main/docs/commands.md): options, the `video-take/1` format, MCP tools and exit status.
- [Limitations and security](https://github.com/jacob-adm/local-take/blob/main/docs/limitations-and-security.md): what is not checked, and what it reads, writes and runs.
- [Other tools](https://github.com/jacob-adm/local-take/blob/main/docs/other-tools.md): the engine, a Mac app, and where each fits.
- [Contributing](https://github.com/jacob-adm/local-take/blob/main/CONTRIBUTING.md) and [reporting a vulnerability](https://github.com/jacob-adm/local-take/blob/main/SECURITY.md)

## License

Apache License 2.0; see [LICENSE](https://github.com/jacob-adm/local-take/blob/main/LICENSE). It covers local-take, not the
engine or the model, which have their own licenses.
