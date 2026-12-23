# Limitations and security

## What it does not do

- **It does not judge a clip.** `done` means the engine finished and the clip could be read.
- **The model does not follow every part of a prompt.** One prompt was run with three seeds at the
  default size and each clip compared with it. All three had the door, wall, pot, shrub and wet path
  it asked for. None showed falling rain, and in none did the camera stay still, though it asked for both.
- **It does not predict memory.** The 16 GB needed to start was chosen from runs on one Mac with
  48 GB. A large clip may still use swap; the disk floor is what stops it.
- **It limits disk, not slowness.** A take can slow other programs while it runs.
- **A force quit removes the watch.** Asked to quit, local-take stops the engine first. Killed with
  `kill -9`, it cannot: the engine runs on unwatched, and the lock stays held until it ends.
- **It covers its own takes only.** The lock does not see an engine started another way, or a take
  under another `LOCAL_TAKE_HOME`.
- **Sizes above 1280x704 are not tested.** Starting from a still was checked on one clip at
  768x448, where the first frame matched the image.
- **Sound varies.** Of 11 clips measured, five were nearly silent; none of those five asked for "clear,
  audible sound". You cannot supply your own audio.
- **Takes are kept until you delete them.**

## What it reads, writes and runs

- It writes under `~/.local-take` only. The takes folder is readable by you alone, and holds your
  prompts in plain text.
- It runs the engine, `ffmpeg`, `vm_stat` and `sysctl`; `setup` also runs `git`, `uv` and `uvx`.
  A prompt is passed as one argument, never through a shell.
- Only `setup` uses the network. The engine is started with model downloads turned off.
- An agent with the MCP tools can start and stop takes and can name an image file for the engine to
  read. It cannot choose where a clip is written, run `setup` or point at another engine or model.
- `stop` and the disk floor end the process group that local-take created, and nothing else.

## Whose work it is

- ltx-2-mlx is MIT licensed and installed at a fixed commit, with its own lock file.
- The model is LTX-2.5 under the LTX-2.x Community License Agreement. `setup` downloads a public
  copy of the 8-bit files converted by the author of ltx-2-mlx, at a fixed revision, and checks each
  against a sha256 in this repository. On 2026-12-22 the model weights were identical to the
  author's own.
- Clips are yours to answer for, under the model's license and the law where you are.
