# local-take

[![Release](https://img.shields.io/github/v/release/jacob-adm/local-take?style=flat-square&color=0F6378&label=release)](https://github.com/jacob-adm/local-take/releases/latest) [![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https://raw.githubusercontent.com/jacob-adm/local-take/main/pyproject.toml&style=flat-square&color=0F6378&label=python)](https://github.com/jacob-adm/local-take/blob/main/pyproject.toml) [![Licence](https://img.shields.io/github/license/jacob-adm/local-take?style=flat-square&color=0F6378&label=licence)](https://github.com/jacob-adm/local-take#license)

local-take makes short video clips with sound on a Mac, from a description in words or from a still
image. The model runs on the Mac itself. Once it is installed, a clip needs no account, no online
service and no network connection, and there is no charge for each clip.

- **From words.** Describe a shot: the place, the light, the camera and what happens.
- **From a still image.** Give it a photo or a picture. The clip opens on that image and moves on from it.
- **With sound.** The model makes the sound with the picture. Name the sounds in the prompt.
- **Repeatable.** Each clip keeps its prompt, size and seed. Change the seed for another version.

local-take is a tool for AI agents. An agent harness on the Mac that can run a command or start a
local MCP server can call it, and it contains no agent of its own. The agent writes the prompt and
checks the clip. A person or a script can run it too. The same work is a command with text output,
one JSON object with `--json`, and MCP tools with `local-take mcp`.

A video model is large, and an agent cannot tell when it is too much for the Mac. When memory runs
out, macOS uses the disk in its place. On the Mac this was built on (M4 Pro, 48 GB, other programs
open), one two-second clip took 17 GB of disk that way and left 11 GB free, and the engine still
reported success. local-take uses the engine's low-memory mode, refuses to start a clip when memory
or disk is short, runs one clip at a time, and stops a clip before the disk is full.

The model is [LTX-2.5](https://huggingface.co/Lightricks/LTX-2.5) by Lightricks, run by
[ltx-2-mlx](https://github.com/dgrauet/ltx-2-mlx). local-take contains neither. `setup` installs
both from their own sources, at fixed versions, and compares every model file with a checksum.

It does not judge a clip, and the model does not follow every part of a prompt. See
[Limitations and security](https://github.com/jacob-adm/local-take/blob/main/docs/limitations-and-security.md).

## Example output

A two-second clip, as the model made it. Select it to open the file with its sound:

<p align="center"><a href="https://github.com/jacob-adm/local-take/blob/main/docs/examples/door.mp4"><img src="https://raw.githubusercontent.com/jacob-adm/local-take/main/docs/examples/door.webp" alt="Preview of a generated clip, the camera moving slowly toward a green door in a brick wall"></a></p>

```sh
local-take --json make --seed 3 "A closed green wooden door in an old red brick garden wall. One terracotta pot with a small bare shrub stands on the ground to the left of the door. A wet stone path leads to the door. Overcast daylight, 35mm film, straight-on view. The camera pushes in very slowly toward the door."
```

It shows what the prompt asked for, except that the path is not clearly wet. It is the third of
three seeds; in the other two the camera moved in much faster than asked. The end of its record,
made on an M4 Pro:

```text
  "elapsed_s": 90.5,
  "lowest_disk_free": 18728800256,
  "highest_swap_used": 10447612805,
  "errors": []
}
```

[Examples](https://github.com/jacob-adm/local-take/blob/main/docs/examples.md) has this clip and a six-second one, each compared with its prompt item by
item, with what the model got wrong.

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

From a still image:

```sh
local-take make --image photo.jpg "Thin clouds drift slowly past the moon. The camera pushes in very slowly. Sounds of a light breeze and distant crickets."
```

As an MCP server, in the configuration of an agent harness that starts servers over stdio:

```json
{"mcpServers": {"local-take": {"command": "local-take", "args": ["mcp"]}}}
```

## Documentation

- [For agents](https://github.com/jacob-adm/local-take/blob/main/docs/AGENTS.md): how an agent makes a clip and reports it.
- [Examples](https://github.com/jacob-adm/local-take/blob/main/docs/examples.md): clips, their prompts, and what each got right and wrong.
- [Commands](https://github.com/jacob-adm/local-take/blob/main/docs/commands.md): options, the `video-take/1` format, MCP tools and exit status.
- [Limitations and security](https://github.com/jacob-adm/local-take/blob/main/docs/limitations-and-security.md): what is not checked, and what it reads, writes and runs.
- [Other tools](https://github.com/jacob-adm/local-take/blob/main/docs/other-tools.md): the engine, a Mac app, and where each fits.
- [Contributing](https://github.com/jacob-adm/local-take/blob/main/CONTRIBUTING.md) and [reporting a vulnerability](https://github.com/jacob-adm/local-take/blob/main/SECURITY.md)

## License

Apache License 2.0; see [LICENSE](https://github.com/jacob-adm/local-take/blob/main/LICENSE). It covers local-take, not the
engine or the model, which have their own licenses.
