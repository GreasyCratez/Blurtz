# GreasyCratez Blurtz 0.1.0

![Blurtz](docs/screenshots/blurtz.png)

Standalone instrument • own skin • standard MIDI

A chaos synthesizer for Akai MPC standalones, built around two shift registers that feed each other. Hold a pad and it bubbles, sputters,
rings and mutters its own rhythms and melodies: never quite the same twice, but always with a strange logic of its own.
Something lives in the tank on the first page. What it does with its eyes, arms and belly lights is what the circuit is
doing, and you can poke it.

## Status (honest)

- **Built and tested on the PC** (2026-12-25) and **tested on an MPC Key 61** (MPC OS 3.11.0.12) the same day.
- Engine probe, all 17 parts pass: the peaks ring within 3 cents of their knob; the rates are right within 0.1 %; with a clock
  set, steps land within 0.1 ms of the song's grid, swing included; Loop at 100 % repeats exactly; Seed + Restart repeat a
  phrase exactly; left alone the box does not fall into a short loop; with a scale on, every pitch is one of its notes; every
  program is finite, under full scale, balanced and silent after release; random settings at 44.1 / 48 / 96 kHz.
- SDK validator 0 errors / 0 warnings, host simulator 19 passed, preset report PASS, logo check PASS, native + arm32 + arm64 builds,
  memory checks (ASan / UBSan) clean, desktop editor snapshot of all five tabs looked at.
- CPU on the PC (measured while the PC was busy, so rather too high): one box 1.8 % of one core, three boxes 4.3 %, three
  boxes with everything on 7.2 %. The MPC's processor is several times slower; no hardware figure is claimed. If the CPU
  meter climbs: **Swarm** to One (PLAY page).
- The creature's movement is limited to six display reports at a time, about 80 a second.

## How it works

Two oscillators, **Source A** and **Source B**, each feed a short chain of memory bits. A's chain moves one place each time A
turns over and remembers what B was doing at that moment; B's chain does the same with A. The last three bits of each chain make
a stepped voltage, the **Rung**. Send the Rungs back to the rates and the two oscillators keep tripping over each other: a
pattern forms, almost repeats, and breaks. The same steps move two ringing filters, **Peak 1** and **Peak 2**, and those are
what you hear. A third voltage, **Hold**, is caught every time A's wave crosses B's, and pushes the two peaks opposite ways.

## Pages

| Key | Page | What is on it |
|---|---|---|
| 1 | **BOX** | The box itself, one Q-Link column a strip. SOURCE A and B: Rate, Rung, Hold, and how much the other one bends it. PEAK 1: Pitch, Rung, Hold (both peaks), Ring (resonance). PEAK 2: Pitch, Rung, Mix (pulse or Source 2), **Loop** (red) |
| 2 | **BRAIN** | CLOCKS: Wild, or a note value of the MPC's tempo, for each chain and for Hold; Swing. MEMORY: Length 3-16, Steps, Twist, Hold Source. SCALE: Scale, Root, what it applies to, Smooth. CHANCE: Seed, Restart, Chaos (all the bending at once), Drift |
| 3 | **PEAKS** | Twin / Sum / Chain, Balance, Grit, Bite; Source 2 (noise, waves, crackle), Bias, Edge, Howl; a plucked gate; a sub |
| 4 | **PLAY** | Keys / Latch / MPC Play / Always, Attack, Release; how far the keys move the rates and the peaks, Glide; what a poke, the wheel and pressure do; Swarm: up to three boxes |
| 5 | **FX** | Chorus and drive, echo in time with the MPC, space, tone and Volume |

Every page is laid out in vertical columns of four for the Q-Links. Cream knobs turn, black knobs choose from a list, the red one
is Loop.

## Playing it

1. Hold a pad. Turn the four knobs of SOURCE A.
2. Heard a phrase you like? Turn **Loop** up: at 100 % the memory goes round and stays. Turn it down and it wanders off again.
3. **MUTATE** (under the tank) changes about half of the box's knobs a little. **BACK** undoes it; press it again to compare.
4. **Poke the creature**: left and right bend the rates, up and down the peaks.
5. To play it in a song: BRAIN, set Clock A and Clock B to note values and pick a Scale.
6. To make a beat repeat: Restart = Key, and choose a Seed. The same seed gives the same phrase on every key press.

In the tank: the height of an eye is where its peak is, the belly lights are the last four bits of each chain, the arms are the
two waves, the light on the feeler is Hold, the mouth is how loud it is.

## Not in this version

No MPE, no second page of touch controls for the patch points (what would be patch cables is on knobs), no audio input (the
MPC gives an instrument none), no desktop (MPC software) layout of its own, no BENT page, no hardware-controller CC map. The
36 programs are recalled exactly, but in Wild a performance is not: that is the point of it.

## Install

Copy the folder `GreasyCratez - VST - Blurtz` into a `VST2 Plugins` folder on a drive of your MPC. The MPC needs MPC OS 3.10.1 or
later, and External plugins switched on: Preferences → Enhancements (Beta) → Enable Enhancements and External Plugin Support. It
is an instrument, so it does not run on the MPC Sample.

## Building

`python tools/build_all.py` from this folder (inside the MPC Plugin SDK at `plugins/Blurtz`): parameter contract, factory bank,
engine probe, native build, skin, logo check, tile, arm32 + arm64, host simulator, preset report, previews, zip. The panel, the
knobs and the creature in `tools/chassis/` are baked art: `python tools/panel_paint.py`, then Blender 5.x with
`tools/render_plates.py` (its first lines say how), then `python tools/pack.py`. The normal build never runs Blender.

What was read and what is ours: [docs/DESIGN.md](docs/DESIGN.md). All DSP is our own; no code or samples from anyone else.

## Changes

- **0.1.0**: first public release.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf) ·
[Reddit u/GreasyCratez](https://www.reddit.com/user/GreasyCratez/),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez) and [mpcplug.com](https://mpcplug.com).
The plugins are free. [Leave a tip](https://ko-fi.com/greazy).

## Licence

MIT, see `LICENSE`. Fonts: Linux Libertine and Titillium Web, SIL Open Font License (`tools/fonts/`).
