# Analyze Style

Give an AI agent a YouTube channel, a video or some thumbnails. It measures how they are made and writes a **style guide** that any other agent can follow to make new work in the same style.

It is one skill in the open [Agent Skills](https://agentskills.io) format, so it works in Claude and in other agents that support skills.

## What a study looks like

These boards take apart a Short from my own channel, Bug Report Telugu. They come from the study this skill grew out of. [Picture credits](docs/example/CREDITS.md).

![Where things go on the screen: brand bar, title, main picture, captions, quiet zone](docs/example/layout.jpg)

| Colours, font and tiles | Every sound and background on one line |
|---|---|
| ![Colours with their hex values and jobs, the font, the letter tiles](docs/example/colours.jpg) | ![Timeline of 33 seconds with 229 sounds](docs/example/timeline.jpg) |

<details>
<summary>The whole Short, scene by scene, and two covers in the same style</summary>

![Seven frames from each of the eight scenes](docs/example/scenes.jpg)

<img src="docs/example/cover-1.jpg" width="300" alt="Cover: ZERO INVESTORS, HOW?"> <img src="docs/example/cover-2.jpg" width="300" alt="Cover: FOR GARBAGE, AN APP?">

</details>

## Install

You need [Python 3.10 or newer](https://www.python.org/downloads/), and [ffmpeg](https://ffmpeg.org/download.html) for videos (Windows: `winget install Gyan.FFmpeg`, macOS: `brew install ffmpeg`).

**With npx** (needs [Node.js](https://nodejs.org)), for Claude Code, Codex, Cursor and others:

```
npx skills add gthotla/analyze-style
```

**Claude Code, as a plugin**

```
/plugin marketplace add gthotla/analyze-style
/plugin install analyze-style@analyze-style
```

**Claude app:** download [dist/analyze-style.skill](dist/analyze-style.skill) and add it where you manage your skills.

**Any other agent:** copy the folder `skills/analyze-style` into your agent's skills folder. Or clone this repository and open it; `AGENTS.md` tells the agent what to do.

The Python packages, once:

```
python -m pip install -r skills/analyze-style/scripts/requirements.txt
```

## Use it

Write for example:

- "Analyze this channel: LINK"
- "Analyze this video: film.mp4"
- "How is this video cut?"
- "Analyze these thumbnails" (with the pictures or their folder)
- "Do a complete analysis of LINK, the videos are in this folder"

| Mode | You give | You learn |
|---|---|---|
| Channel | channel link | kinds of videos, subjects, title formulas, views, upload rhythm |
| Video | video file | cuts, moves, colours, type, layout, captions, build |
| Cuts | video file | number and length of shots, rhythm, what triggers a cut |
| Thumbnails | pictures or links | types, words, faces, colours, layout, what strong ones share |
| Complete | channel link and 2 to 4 video files | all of it |

The result is a folder `NAME_style/`. Hand `STYLE_GUIDE.md` to any agent:

> Read STYLE_GUIDE.md and make a thumbnail about SUBJECT in this style.

## Good to know

- A YouTube link alone gives title, views and thumbnail. For exact cuts the agent needs the video file.
- It measures loudness and pauses, but cannot describe music.
- Copy the style, not the maker's logo, face, footage or texts. The saved originals are for study only.

## What is where

| Path | What |
|---|---|
| `skills/analyze-style/SKILL.md` | the instructions, with the five modes |
| `skills/analyze-style/references/` | how to study a channel, a video and thumbnails |
| `skills/analyze-style/assets/` | the empty style guide |
| `skills/analyze-style/scripts/study.py` | the measuring script; it also works on its own: `python study.py --help` |
| `bin/cli.mjs`, `package.json` | the installer |
| `dist/analyze-style.skill` | the skill as one file |
| `studies/` | your results, if you work in this folder (never uploaded with git) |

## Licence

MIT, see [LICENSE](LICENSE). The pictures in `docs/example/` are not part of it: the photos and press cuttings in them belong to their makers, see the [credits](docs/example/CREDITS.md).
