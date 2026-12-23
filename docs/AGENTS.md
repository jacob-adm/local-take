# local-take for agents

`local-take` makes a short video clip with sound from a text prompt, on this Mac. Nothing here
depends on a particular agent harness.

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

## Write the prompt

Describe one shot: the place, the light, the lens, one simple action, one camera move, and the
sounds. Say what must not be seen as something visible instead ("we see only the back of her
head"). Name each object once. In one clip a telephone
mentioned three times became three telephones, though naming it once is no guarantee. Readable text, hands, fast action and the same face in several clips often go wrong. For
another version of the same shot, change only the seed. To carry a look from one shot to the
next, start from a still with `--image`. Do not make a real person appear to do or say something.

## Verify

```sh
python3 -m unittest discover -s tests
```
