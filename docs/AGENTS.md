# local-take for agents

`local-take` makes a short video clip with sound, from a text prompt or a still image, on this Mac.
This file tells an agent how to make one and how to report it. Nothing here depends on a particular
agent harness.

## Ground rules

- **Start small.** Make the default size first (768x448, 49 frames, two seconds) and look at its
  stills before asking for a large clip. A six-second clip at 1280x704 took ten minutes on an M4 Pro.
- **Look before you report.** `done` means a clip exists, not that it is good. Open the image in
  `stills` and say what is wrong with it.
- **Compare it with the prompt, item by item.** Count the objects, and compare the first and last
  still for camera movement. Report each item the clip missed. Falling rain and a still camera are
  often missed.
- **You cannot hear it.** Ask a person about the sound.
- **A refusal is an answer.** Report the reasons in `errors`. Do not close programs, delete files or
  call the engine directly to get past one; that is the user's decision.
- **One at a time.** Do not start heavy builds beside a take.

## Make a clip

```sh
local-take --json check
local-take --json start --seed 7 "PROMPT"
local-take --json status
```

`start` returns an `id` at once. Read `status` about every thirty seconds until `state` is no
longer `running`. Over MCP the same steps are `take_check`, `take_start` and `take_status`.

## Start from a still image

```sh
local-take --json start --image /path/photo.jpg "PROMPT"
```

The clip opens on the image, a PNG or JPEG. It is scaled to fill the clip's size and cropped around
its centre, so choose a size with a similar shape. Describe what the image shows and then what moves.
Use only an image the user gave you or agreed to. Do not make a real person appear to do or say
something they did not.

## Write the prompt

Describe one shot: the place, the light, the lens, one simple action, one camera move, and the
sounds. Say what must not be seen as something visible instead ("we see only the back of her
head"). Name each object once. In one clip a telephone mentioned three times became three
telephones, though naming it once is no guarantee. Readable text, hands, fast action and the same
face in several clips often go wrong. For another version of the same shot, change only the seed.

For sound, name one or two sounds and ask for "clear, audible sound". Of 11 clips measured, the five
with those words in the prompt all had sound at a clear level, and five of the other six were nearly
silent. Whether it is the right sound has to be heard: ask the user if you cannot hear it.

## Read the result

`--json` prints one object (format `video-take/1`). `state` says how the take ended, `clip` and
`stills` are paths, and `errors` holds the reasons for a refusal, a stop or a failure.
[Commands](commands.md#result-format) has every key.

## As an MCP tool

`local-take mcp` serves `take_check`, `take_start`, `take_status` and `take_stop` over stdio. The image
is the `image` argument of `take_start`. Each returns the same object, in `structuredContent` and as
text. `isError` is true only when `exit` is 2 or the arguments cannot be used.

## Verify

```sh
python3 -m unittest discover -s tests
```
