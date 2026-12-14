---
name: arc-film
description: Plan, render and review short horizon-arc match-cut films from local stills. Use when asked for a 城市圆弧快切, 家乡宣传片, 主题卡点循环短片, to resume an Arc Film project, or to compare image models against the same eight briefs. Includes an offline demo, single-line captions, beat cues and decoded MP4 checks. For music-only and ordinary video editing requests, use other tools.
---

# Arc Film

Use the language of the request. Resolve `scripts/arc.py` relative to this file. The commands below assume the skill folder as the working directory. Pass absolute paths for user projects elsewhere. Keep projects and private assets outside the skill folder. Work locally unless the user explicitly requests a network action. The runtime needs Python 3.10+, the packages in `requirements.txt`, FFmpeg with libx264, ebur128 and `-fps_mode`, and ffprobe.

## Pick the shortest path

- **See a result** — run `python scripts/arc.py doctor`, then `python scripts/arc.py demo <empty-folder>`. Show `preview/film.mp4` and `preview/shots.jpg`. No model, account, external music or image upload is needed. If a tool is missing, name it and check installation permissions. Never install silently.
- **New film** — reuse an existing brief or `python scripts/arc.py init <project> --template city` (or `theme`). Edit `film.json` for the actual subject. Read [the directing notes](references/directing.md) for shot selection, fact checks, prompts, costs and resuming. Template labels and objects are placeholders. Avoid implying any relationship between a creator and a location.
- **Existing project** — start with `python scripts/arc.py plan <project>`. Inspect actual files, the latest accepted cut and pending tasks. Preserve locked footage, music, names, font, cut points and user changes. Change only the requested layers. Use a fresh output folder for each review.
- **Compare models** — follow [the eight-case protocol](references/trials.md). The tools prepare prompts and score recorded results. They do not call an image API or decide if the subject is true to life.

## Make the cut

1. Resolve the subject, duration or music if specified, supplied media, caption language and real constraints. Ask only for missing decisions that change the result. Offer an inexpensive storyboard before committing to a full batch.
2. Run `plan <project> --unit-usd <price>` when a price is known. It counts one try per missing unique source. State exclusions and keep a separate retry budget. A missing file may have a pending generation request. Check that request before any paid retry. No approval for upload, billing or publication follows from rendering locally.
3. Use the [project format](references/format.md) to enter crops, frame counts, labels and a local soundtrack. `cues <project> <music-file>` proposes attack frames. Fit the cut to the phrase. Generate or obtain stills using available authorized tools, or hand over the prompts. Keep the source files intact. Resolve questionable forms and names against sources before approving them.
4. Run `python scripts/arc.py render <project> --width 960 --out <preview>` first. Inspect the contact sheet and play or inspect the seam. Review warning flags and the actual image. A good fit can still depict the wrong landmark. If the user only asked for a review, stop at findings.
5. When the cut is settled, render the same project to a fresh folder at `--width 1920` or `--width 3840`. Report the source resolution separately. Compare the delivered file and `checks.json` with the brief. Do not describe automated audio analysis as listening or a local decode as platform testing.

Return file links, the decisions that still need a human and any unresolved rights or evidence. Keep private project names, task receipts and source paths out of public examples.
