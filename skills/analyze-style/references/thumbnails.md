# Thumbnails

`thumbs` (and `channel`) measures each picture: brightness, contrast, saturation, warmth, detail, colours, accents and found faces. It draws all pictures with numbers, a sheet at phone size, and the common layout. Wide and tall pictures are treated apart: a Shorts cover has a different job.

From video links it takes the public thumbnail. With fewer than 5 pictures you can describe them, but not call it a pattern: say so and ask for more.

## Look, in this order

1. **The phone-size sheet first.** What do you read within a second? That is what the maker designed. What gets lost is decoration.
2. **The layout board.** A sharp thing in the average picture is fixed on every thumbnail (logo, badge, frame). A bright area in "detail" is where text or faces usually sit.
3. **Sort into 2 to 5 types** (for example: face right + words left; object in front; staged scene). Count them and note `times_median` for each.
4. **Mark the zones** of 5 to 10 typical ones by eye and draw them with `zones`:

```json
[{"file": "originals/long/VIDEO_ID.jpg", "type": "face right, words left",
  "notes": {"words on it": "TOO LATE", "job beside the title": "gives the verdict", "trick": "cut-out breaks the edge"},
  "zones": [{"kind": "text", "box": [12, 22, 52, 72]}, {"kind": "subject", "box": [56, 4, 100, 100]}]}]
```

Boxes are left, top, right, bottom in percent. Kinds: `text`, `subject`, `proof`, `alert`, `logo`, `empty`. Look at the board and correct boxes that don't fit; these numbers go into the guide.

## Write down

- **Words:** how many, capitals, lines, height of each line as a share of the picture (measure 3 with `letters`), font kind with the nearest free one, outline, shadow, tilt. Which word gets the colour, and why that one?
- **Copy formulas:** verdict, question, number, contrast, name + twist. Two real examples each.
- **Words against title:** repeats, adds, or contradicts?
- **People:** how many, size, place, direction of the eyes, expression, cut-out edge or outline, colour treatment.
- **Overlap:** the widest a line gets, and what words may touch. "Over the shoulder, never over the face" is the kind of rule another agent will break if it isn't written down.
- **Background:** hex, plain or scene, how it sets off the subject.
- **Colours with jobs:** use `accents` for the small strong ones.
- **Objects and logos:** size, place, how many at most.
- **Free space:** YouTube puts the length at the bottom right of wide ones; what do they leave there?
- **Strong against weak:** compare the best and the weakest third by eye and with `best_third_against_weakest_third`. Small differences in these averages mean nothing; the subject of the video matters more than its brightness.
- **Never seen:** arrows, circles, shocked faces, exclamation marks, more than 5 words?

## Recipe

End with steps that lead to a new thumbnail: canvas 1280×720 (or 1080×1920), background, subject with position and size, words with position and size, extras, last check at 168×94 pixels. Say how to get the cut-out (a picture with a transparent background, or a cut-out tool): a ragged edge spoils the look faster than a wrong font.
