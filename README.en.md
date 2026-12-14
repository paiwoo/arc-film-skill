# Arc Film

[中文](README.md) · [Watch the 8-second demo](examples/orbit.mp4) · [Latest release](https://github.com/paiwoo/arc-film-skill/releases/latest) · [Skill](skills/arc-film/SKILL.md)

Match a road, a bowl and a roof along one horizon. Cut on a beat, keep a single caption per shot and carry the camera move through the loop.

[![Eight frames from Orbit, a procedural study of planetary horizons](examples/frames.jpg)](examples/orbit.mp4)

## Try the film

Use Python 3.10+, FFmpeg with libx264, ebur128 and `-fps_mode` (5.1 or later recommended), and ffprobe on PATH. Run from the repository root in a fresh Python environment.

```sh
python -m pip install -r requirements.txt
python skills/arc-film/scripts/arc.py doctor
python skills/arc-film/scripts/arc.py demo work/orbit
```

Open `work/orbit/preview/film.mp4`. Orbit generates eight imaginary planets and a small score locally. No account, hosted model or media download is required. Use a fresh directory for each export.

An agent can read `skills/arc-film/SKILL.md` directly. You can also copy the entire `arc-film` folder to a compatible skills directory. With the standalone package, run `scripts/arc.py` from that folder and keep your projects elsewhere. Ask the agent to run Orbit first and propose a storyboard for your subject before spending money.

## Bring your own stills

```sh
python skills/arc-film/scripts/arc.py init work/film --template theme
python skills/arc-film/scripts/arc.py plan work/film
```

Edit `work/film/film.json`. Replace the example prompts, labels and shots. Put the requested images in `work/film/images/`. Use project-relative paths with forward slashes. For non-ASCII text, specify `font` with a compatible local font. Use `audio` set to `pulse` for an original guide track, `null` for silence or a path to your own music at least as long as the cut. Use `cues work/film work/film/music.wav` to suggest strong transients. Each shot holds a whole number of frames. Repeat the first scene and caption at the end for a continuous camera move.

```sh
python skills/arc-film/scripts/arc.py render work/film --width 960 --out work/preview
python skills/arc-film/scripts/arc.py render work/film --width 3840 --out work/master
python skills/arc-film/scripts/arc.py verify work/film work/master/film.mp4
```

Review the sheet, captions, arc, music and loop. UHD output cannot recover missing source detail. Arc detection and onset distances are suggestions for human review. The tools perform local editing and measurement only. They do not submit image jobs or publish anything.

## Compare image models

Run `bench work/a --model model-a` and `bench work/b --model model-b` as subcommands. Use the same instruction and prompts from `prompts.json`. Record settings and every attempt in `attempts.json`. The allowed states are `pending`, `done` and `failed`. Only judge finished images. Enter actual dollars and seconds, leaving unknown figures null. Use `compare work/a work/b --out work/results` to see a first-pass sheet and metrics. Incomplete trials stay marked as such.

## License

Original code, documentation, briefs and Orbit are released under [MIT](LICENSE). Dependencies, local fonts and media remain subject to their respective licenses. See [credits](README.md#许可与参考) and [validation notes](docs/validation.md).
