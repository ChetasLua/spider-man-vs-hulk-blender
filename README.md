# Spider-Man vs Hulk in Blender

A 2:29 fight film, built and lit in Blender with Python. 69 shots, 3,577 frames, 4K, 24 fps, with sound.

This is the whole project: every set, character, light, camera and move, plus the scripts that render and finish the film. You can open it, change it and render your own version.

![Sixteen frames from the film](docs/stills.jpg)

**Watch:** [4K and 1080p mp4 on the Releases page](https://github.com/ChetasLua/spider-man-vs-hulk-blender/releases/latest)

There are no downloaded models, image textures or motion capture files. The two characters, the city, the rooms, the rubble, the dust and the lightning are all geometry and shader nodes made by the Python code in this repo. In total: 34 stages, 16,906 objects, 42 million vertices, 1,213 lights, 87 cameras.

## Render it yourself

You need [Blender 4.5 LTS](https://www.blender.org/download/lts/4-5/) and Python 3.9 or newer.

```bash
git clone https://github.com/ChetasLua/spider-man-vs-hulk-blender
cd spider-man-vs-hulk-blender
pip install -r requirements.txt
```

**Start with one frame.** This downloads one 23 MB stage and renders Spider-Man at a quarter of 4K:

```bash
python3 get_files.py --shots 40
blender -b --factory-startup -P render.py -- --frames 1969 --scale 25
python3 finish.py --stills out/stills
```

The result is `out/stills/1969.png`.

**One shot with its sound:**

```bash
python3 get_files.py --shots 21 && python3 get_files.py --sound
blender -b --factory-startup -P render.py -- --shots 21 --scale 50
python3 finish.py --shots 21 --out out/shot21.mp4
```

**The whole film:**

```bash
python3 get_files.py
blender -b --factory-startup -P render.py
python3 finish.py
```

- The full download is about 3 GB.
- A 4K frame took about 5 to 13 seconds on an RTX PRO 6000, so the film is several hours on one fast GPU. `--scale 50` is much quicker.
- `render.py` finds OptiX, CUDA, HIP, Metal or oneAPI by itself, and falls back to the CPU.
- Finished frames are skipped, so you can stop and continue, or split `--shots` over several machines.
- On a Mac, `blender` is `/Applications/Blender.app/Contents/MacOS/Blender`.

## Open it in Blender

| File | What it is |
| --- | --- |
| `studio/Stages/<Name>.blend` | One physical set with its characters, lights and cameras. The easiest place to start. `film.json` lists which shots are in which stage. |
| `delivery/Spider_Man_vs_Hulk.blend` | The edit: all 34 stages linked in the sequencer, with the grade and both sound tracks. Run `python3 get_files.py` first. It needs about 21 GB of memory. |

Change a stage, save it, and the edit picks it up.

## How it works

1. **Shape.** Bodies are sculpted by code from smooth implicit forms, then turned into meshes. The suit webbing, cloth grain, skin, hair, masonry and city blocks are added as real geometry and shader nodes.
2. **Motion.** Rigs are keyed from Python. Poses, timing and camera moves were measured from a short clip of the original scene, using pose detection and hand fitting. Only numbers were kept. The clip is not in this repo and no pixel of it is in the render.
3. **Render.** Cycles, about 16 samples and the OpenImageDenoise denoiser, with real motion blur and depth of field.
4. **Finish.** `finish.py` applies one tone curve, a softness and a grain amount per shot. All the numbers are in `film.json`.
5. **Sound.** The score and the effect recordings were generated with an AI audio tool, then cut to picture by code: 465 effect cues, listed in `audio/Cues.csv`.

## What is in here

| Folder | What it holds |
| --- | --- |
| `get_files.py`, `render.py`, `finish.py`, `film.json` | Everything needed to make the film from the stages |
| `code/` | The modules that built the final stages. Each one changes a stage through `apply(scene, ctx)`: `cc_sky.py` is the cloud deck, `cc_tumble.py` the upside-down fall in shot 26, `needle.py` the close-ups at Hulk's neck, `trellis.py` the city exteriors |
| `history/first_models/` | The first sculpts, sets and rigs, one folder per scene |
| `history/revision2/` | The second pass: anatomy, suit, lighting and movement |
| `history/measuring/` | How the poses and cameras were measured |
| `analysis/`, `audio/`, `critique/` | Shot list, cue sheet, grade numbers and the asset check |

The stages are the source of truth. The folders `code/` and `history/` are the real working scripts, kept for reading and reuse. They were run one after another during production, some of them need the clip or files that are not included, and there is no single command that rebuilds every stage from nothing.

Shots 2, 4, 10, 14, 22 and 53 in the film were rendered before the last change to their stage, so your version of those can differ a little.

## Where it still needs work

Good places to start if you want to help:

- the distant city in shots 29, 44, 48, 50 and 62
- Hulk's face in motion in shots 14 and 35
- Hulk's hair, which turns too white against the sky in shots 32, 42 and 50
- the stone wall and broken glass in shot 34

## Credits and licence

Made by [ChetasLua](https://github.com/ChetasLua) ([@chetaslua](https://x.com/chetaslua)) with Codex and Claude.

The code and the Blender files are under the [MIT licence](LICENSE). The soundtrack is included so the film can be rebuilt, and is not covered by it.

This is a fan project, not affiliated with or endorsed by Marvel, Disney or Sony. Spider-Man and Hulk belong to their owners, and the MIT licence does not cover the characters.
