# Blurtz: design notes

A request on Discord: a chaotic synthesizer that "creates its own evolving rhythmic and melodic structures".
The owner: cover it visually and sonically as well as an MPC can, Q-Links first. Name, uid, creature, no MPE and no BENT page are our
choices. All DSP is our own, written from published descriptions of this kind of circuit; no source code was read for it, and no
photograph or other third-party material is shipped.

## The circuit, and what we chose

| The circuit | Blurtz |
|---|---|
| Two triangle / square oscillators, sub-audio to audio | 0.02 Hz to 8 kHz |
| Two cross-patched shift registers, last three bits to a stepped voltage | Descriptions disagree on two details, so both are choices: whether the new bit is mixed with the oldest (Twist) and how the bits are weighed (Steps) |
| A comparator of the two triangles makes the pulse that excites the filter | edges placed between samples; Bias and Edge are ours |
| Sample and hold, clocked by the comparator, moves the two peaks opposite ways | its source and clock are choices |
| Two resonant low passes subtracted: "twin peaks" | three-pole, zero-delay, tuned; Sum and Chain are ours |
| Twelve knobs in three rows of four | the first three rows of the BOX page |
| Patch points | From A / From B knobs, the poke pad, the wheel, pressure |
| - | tempo clocks with swing, scales, Loop, Seed + Restart, Mutate / Back, pluck gate, sub, Swarm, effects, keys |

## Engine (`src/bl_engine.h`)

- 4x oversampled box, 96-tap filter down; up to three boxes. The second one is wired as a mirror image, so a swarm fills
  both sides equally.
- Peak: a three-pole ladder with the limiter inside the loop. A three-pole resonates at 1.73 times its corner, and feedback moves
  it, so corner and feedback are solved from the wanted frequency and Q: it rings within 3 cents of the knob.
- Clocks: free-running they count from the first key; while the song plays they are computed from its position, so they cannot
  drift. A step is a clock edge; what is remembered is still the other oscillator's wave.
- Scales are look-up tables of notes; a pitch is snapped before the glide, so Smooth and Glide still slide.
- Display parameters: eight, moved at most 15 times a second, at most six a block, silent for 2 s after a load.

## Look

- Pale silver-blue panel, light beech, black book-face print, cream chicken-head knobs on full dials. The lettering, the mark and the creature are ours.
- `tools/panel_geom.py` is the one description of every place. Everything alive is an opaque patch of the same Blender scene, so
  light and contact shadows are right in every frame and there are no edges to hide.
- The knobs are whole film strips with their shadows (84 px, 97 frames, one strip a colour).
