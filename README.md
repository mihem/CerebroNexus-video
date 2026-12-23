# CerebroNexus videos

Code that makes the videos about [CerebroNexus](https://github.com/mihem/CerebroNexus), an app to explore and share single-cell, spatial, and immune repertoire data.

| Video | Length | What it is |
|---|---|---|
| `long` | 98 s, 1920 × 1080 | Voice, subtitles, and music; also made without music |
| `short` | 30 s, 1920 × 1080 | The most important scenes of the long one |
| `catchy` | 25 s, 1080 × 1080 | Big words and music, no voice |

There is no video editor behind this. The real app is recorded with Playwright, Python draws every picture, the music is a program that plays recorded instruments, and an open model speaks the text. The code and the music were written with Claude (Anthropic).

## Render

You need Linux with Nix; `env.nix` brings all tools in fixed versions.

```
cd project
./make.sh                          # lists all commands
./make.sh still long 3 34 72       # single pictures at these seconds
./make.sh video short              # everything -> out/short/ (short, catchy: 1 to 2 minutes; long: about 6)
./make.sh sound short              # only music, voice, and finished file
```

## What is missing here

Some folders in `project/` are too large for Git:

| Folder | Size | How to get it |
|---|---|---|
| `footage/` | 1.6 GB | Recordings of the app: ask us, or record again (below) |
| `music/samples/` | 11 MB | `./make.sh samples` |
| `voice/model/` | 330 MB | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), commit f3ff357; only to speak a line again |
| `app/CerebroNexus/` | 66 MB | `./make.sh app`; only to record |
| `inputs/mouse_brain_*` | 22 MB | `inputs/make_mouse_brain.R`, `inputs/make_mouse_brain_image.py`; only to record |

## Change something

| What | Where in `project/` |
|---|---|
| Spoken text and subtitles | `voice/script.json`, then `./make.sh speak <line>` (only the changed line: every run sounds a little different) |
| Order, length, camera, data credits | `compose/timeline.py` |
| How a scene looks, end card | `compose/scenes.py` |
| Logo | `assets/logo.png`, made from `CerebroNexus_v5.svg`; places of its parts: `LG_` in `compose/scenes.py` |
| Square video | `compose/catchy.py` |
| Music | `music/marimba.py` (long, short), `music/catchy.py` |

The music follows the pictures. If a scene moves, change the bars in the music file, too; they are listed at its top.

## Record the app again

This needs Google Chrome, a graphics card, and the data as `.crb` files (about 40 GB, set `DATA=/path`; `make.sh` shows the names). Start each program in its own terminal:

```
./make.sh serve viewer             # the app
./make.sh serve chrome             # a separate, invisible browser
./make.sh record genes             # writes footage_new/genes
./make.sh contact genes 12         # overview picture to check it
```

If it looks good, move it to `footage/`. `record/scenes.py` lists all scenes and what they need.

## Please keep

- "A gene in about a second" was measured: 30 genes, 1,462,702 cells, Intel Core i7-7700, median 0.7 s and 0.5 s in two runs, slowest gene 1.3 s. Repeat it with `./make.sh record bench`.
- Waiting times in NexusBuilder are shortened and marked "sped up".
- The data credits in the pictures are required by the licenses of the data.

## Licenses

The code is under the [MIT license](LICENSE). It does not cover the rest:

| Part | License |
|---|---|
| Logo (`assets/logo.png`, `CerebroNexus_v5.svg`) | © the CerebroNexus authors |
| Xenium Prime 5K and Visium mouse brain (`assets/xenium_*`, `assets/demo_*.png`), 10x Genomics | CC BY 4.0 |
| Allen Brain Cell Atlas, MERFISH, Yao et al. 2023 (only in the videos) | CC BY-NC 4.0 |
| Instruments: [VCSL](https://github.com/sgossner/VCSL), [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE), Versilian Studios | CC0 1.0 |
| Voice: [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) | Apache 2.0 |
| Font: [Inter](https://rsms.me/inter) | SIL Open Font License, `assets/InterVariable_LICENSE.txt` |
