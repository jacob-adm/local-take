# Examples

Clips as the model made them, each compared with its prompt item by item. The previews are silent;
the linked files have the sound. They were made on an M4 Pro with 48 GB.

## A door in a garden wall

[![Preview of the door clip](examples/door.webp)](examples/door.mp4)

The third of three seeds. The other two had the same objects, but the camera moved in much faster.
Two seconds at 768x448, made in 90.5 seconds.

```sh
local-take make --seed 3 "PROMPT"
```

> A closed green wooden door in an old red brick garden wall. One terracotta pot with a small bare shrub stands on the ground to the left of the door. A wet stone path leads to the door. Overcast daylight, 35mm film, straight-on view. The camera pushes in very slowly toward the door.

| Asked for | In the clip |
| --- | --- |
| A closed green wooden door in a red brick wall | Yes, a dark blue-green |
| One terracotta pot with a small bare shrub, to the left | Yes |
| A stone path to the door | Yes |
| The path is wet | Not clearly |
| Overcast daylight, straight-on view | Yes |
| The camera pushes in very slowly | Yes |

## A woman at a window

[![Preview of the window clip](examples/window.webp)](examples/window.mp4)

Third version of this shot. The first two had other faults: both hands at her head in one, three
telephones in the other. Six seconds at 1280x704, made in 607.8 seconds.

```sh
local-take make --size 1280x704 --frames 145 --seed 11 "PROMPT"
```

> Live-action 35mm film. Exterior, blue winter dusk, seen from the garden through the frosted kitchen window of a narrow brick house. Inside, a small older woman stands facing away from us. We see only the back of her grey hair, her rust-coloured cardigan and her shoulders. The kitchen wall in front of her is plain and bare except for one single old rotary telephone. Her right hand holds its receiver to her right ear, the coiled cord hanging between them. Her left arm hangs relaxed at her side. The worktop is clear except for a kettle. Warm lamplight fills the kitchen; cold blue light lies on the brick and on the frost at the edges of the glass. She waits, almost still, and her shoulders lower slightly. The camera is almost still, drifting back only slightly, and the window fills most of the frame from beginning to end. 50mm lens, shallow focus, muted greens and browns, fine film grain. Clear, audible sound: a slow, unanswered ringing tone repeats over a low winter wind.

| Asked for | In the clip |
| --- | --- |
| An older woman facing away, grey hair, rust-coloured cardigan | Yes |
| Winter dusk outside, lamplight inside, frost on the glass | Yes |
| One telephone | Yes, on the counter |
| She holds that telephone's receiver | No. She holds one receiver and another rests on the telephone |
| Right hand, right ear | No, the left |
| Worktop clear except for a kettle | Partly. There is a kettle, and a few other small things |
| The camera drifts back only slightly | No. It pulls back until the window is a small part of the frame |
