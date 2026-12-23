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
