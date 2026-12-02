# Game production, run B. Generate

Belongs to step 2 in the skill `game-production`.

### B. Generate

The team lead generates the briefs from run A with the tools from the plan. Input
are the starting images the human delivers (concept sheet, background, item),
as original PNG in the project's graphics folder; return screenshots and JPEG.

Beforehand a cost list: per brief tool, number of calls with repetitions,
cost, total. Generate only after approval as a sentence (rule in the blueprint), in batches,
and name the costs used after every batch. Reuse what exists first
(rigs, clips, models, earlier poses) before generating anew.

Usual route for a character if the project names none of its own:

| Step | Capability | Result |
| --- | --- | --- |
| 1. Check the starting image | – | size, background, viewing direction, approved concept sheet |
| 2. Poses | `image-generate`, `image-edit` | pose sheet with at most four key poses, the template is the concept sheet, not the game sprite |
| 3. Motion | `3d-model`, `3d-rig`, `3d-motion` | rig of the character or an existing one with the same skeleton, clip from the library |
| 4. Timing and angles | `3d-read`, `3d-render` | angle per bone and frame, side view as template |
| 5. Frames | `pixel-edit` and the project's scripts | single frames from the painted sprite, motion from the clip; appearance never comes from the 3D model |
| 6. Sheet | `sprite-export` | sprite sheet and animation in the project's dimensions |
| 7. Self-check | the project's check scripts | outline, legs, holes, palette, size; contact sheet and GIF |

Animals and characters without a matching skeleton: key poses frame by frame from step 2,
in-between frames painted or by script. If a capability is missing on the machine, the
step becomes a list for the human (blueprint), the rest carries on.

Every generated file gets the ID from the order list in its name and a line in the
generation log. The team lead shows the human contact sheet and GIF;
building in happens only after run C and their OK.
