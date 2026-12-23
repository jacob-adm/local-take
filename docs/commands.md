# Commands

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

| Command | What it does |
| --- | --- |
| `check` | Reports free disk, available memory and swap, and every reason a take could not start |
| `make` | Makes a clip and waits for it |
| `start` | Starts a clip in the background and returns its record |
| `status` | Shows one take, by default the newest |
| `stop` | Asks a running take to stop |
| `verify` | Compares every model file with its pinned sha256 |
| `setup` | Shows what would be installed; with `--accept-license`, installs it and verifies the model |
| `mcp` | Serves the tools over stdio |

## Options of make and start

| Option | Default | Meaning |
| --- | --- | --- |
| `--size` | 768x448 | Width and height, each a multiple of 64 from 256 to 1920 |
| `--frames` | 49 | A multiple of 8 plus 1, from 9 to 241, at 24 a second |
| `--seed` | 1 | Another seed gives another take of the same prompt |
| `--image` | none | A still to start from |

`PROMPT` is one argument; `-` reads it from standard input. `--json` comes before the command.

## Result format

`--json` prints one `video-take/1` object. `kind` is `check`, `take`, `verify` or `error`. A take has:

| Key | Meaning |
| --- | --- |
| `id`, `created_at` | The take, and when it was asked for |
| `state` | `starting`, `running`, `done`, `refused`, `stopped` or `failed` |
| `exit` | null while it runs, then 0 or 2 |
| `request` | The prompt, size, frames, seconds, seed and image it was made with |
| `clip`, `stills` | Paths of the clip and of an image with eight stills or fewer; null if not made |
| `elapsed_s`, `lowest_disk_free`, `highest_swap_used` | Measured while it ran; sizes in bytes |
| `errors` | Why it was refused, stopped or failed |

## MCP tools

`take_check`, `take_start` (`prompt`, `width`, `height`, `frames`, `seed`, `image`), `take_status`
(`id`) and `take_stop` (`id`). Each returns the same object, and `isError` is true when `exit` is 2.

## Exit status

0 done, or still running. 1 `check` found that a take could not start now. 2 refused, stopped,
failed, or a request that cannot be used.

## Folders

Everything is under `~/.local-take`: `engine`, `model` and `takes`. `LOCAL_TAKE_HOME` moves all of
it. `LOCAL_TAKE_ENGINE` (the `ltx-2-mlx` program) and `LOCAL_TAKE_MODEL` (a folder) point at copies
you already have.
