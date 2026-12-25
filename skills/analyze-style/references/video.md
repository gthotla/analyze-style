# Video

Contents: Cuts · Moves · Design · Captions and sound · Story

`video FILE` measures the cuts, colours, loudness and movement and draws the boards. For something longer than about 10 minutes, study the first 90 s and one part from the middle with `--start` and `--end` and a different `--name` each; an opening is cut differently from the rest.

## Cuts

1. Look at `<name>_check_cuts.jpg`: every doubtful cut, before and after. If both sides are the same shot (a stamp popping in, a page scrolling, a flash), remove that time from `cuts` in `data/<name>.cuts.json`. In videos full of graphics this is often a third of the doubtful ones or more, so don't skip it.
2. Look at `<name>_check_soft.jpg`: fades, wipes, pushes or only movement inside a shot. Add the time of the real changes to `cuts`. Then run `rhythm`: it corrects the numbers and draws the bars. If a board is full (24 pairs), check the rest from the lists in the json with `strip`.
3. Write down: number of shots, average, median, shortest, longest, cuts in the first 30 s, time of the first cut. Give median **and** average: a few long shots pull the average up.
4. From the shot boards, name the **kinds of shot** (speaker, screenshot, stock clip, title card, diagram) with their share of the time, and the pattern: which follows which, what comes at a fast passage, where it rests.
5. What triggers a cut: a new thought, a named thing, a joke, a beat? Check five of them.
6. Say how they change: hard cut, push, wipe, flash, and how often each.

Cutting is only half of the rhythm. `new_movement_starts_per_second` and the overview show how often something new appears **inside** a shot. A style with 3 s shots and a new element every 0.5 s feels faster than one with 1.5 s still shots.

For mode **cuts**, stop here: fill the sections "Cuts and rhythm" and "Recipe" of the guide.

## Moves

Pick the 6 to 12 moves that repeat (how titles arrive, how pictures enter, how the camera drifts, how things leave). For each, find the moment in the shot boards and make a `strip` of 0.5 to 1.5 s; it shows every picture with its time. Use `--crop` to see a small part larger. Write down:

- what appears, from where, in which order, and the delay between the parts
- start and end time, the highest overshoot in percent, when it rests
- speed: even, fast then soft, or slow then fast. Compare the distance moved from picture to picture
- how long it stays, how it leaves
- what sets it off: a spoken word, a cut, a beat

If two strips of the same move give different times, give the range.

## Design

- **Colours with jobs.** The palette lists what covers most; the highlight colour is often tiny, so read it from a strip or still. Write hex + job: background, text, highlight, danger, line.
- **Type.** Kind of font and the nearest free one; say "nearest", unless you know. Letter height as a share of the picture height, weight, capitals, outline, shadow, angle.
- **Layout.** Zones in percent of width and height: title, main picture, captions, logo, empty parts. For 9:16 keep the lower fifth and the right edge free of text, because the app's buttons cover them.
- **Pictures.** Cut-outs, photos, screenshots, drawings, 3D, film. Edge, shadow, grain, colour treatment, and how to make each from free or own material.
- **Camera.** Still, slow zoom (percent per second), shake, parallax.

## Captions and sound

Captions: words at a time, place, size, highlight, how they appear. Sound: the script gives loudness, range and pauses. You cannot hear music or effects from pictures; describe them only if you can really listen, otherwise write "not studied".

## Story

What is seen in the first second, when the promise is clear, the order of the parts with times, how proof is shown, the last 5 seconds. Describe the build, don't copy out the words.
