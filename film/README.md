# The Duet · production files

[Watch the 54-second short](../video/the-duet.mp4) · [English captions](../video/the-duet.srt)

## Shot guide

| Time | Action |
| --- | --- |
| 00–07 | A flashlight finds the dormant doll. The brass key turns and she waves. |
| 07–11 | Invitation, short pause, hands over mouth and giggle. |
| 11–18 | Curtsy, outstretched hand, sidestep and a shared bow. |
| 18–24 | “Watch me!” A leap and spin, two claps, then “Your turn!” |
| 24–31 | The player follows one cue, misses another and retreats. Three stomps. |
| 31–40 | Her body winds around beneath a fixed smile. The giggle returns during the charge. |
| 40–54 | The player falls. Rosalie kneels, tries to wind them up and asks what happened. |

## Rebuild

Use Python 3.11 in a virtual environment. Run these commands in the repository root. For rendering, the machine must have a working standalone OpenGL 3.3 context and GPU driver. Generating the GLB and the audio does not require rendering.

```sh
python -m pip install -r film/requirements.txt
python tools/export_model.py
python tools/export_cues.py
python film/mix.py
python film/film.py still 960 7.4 19.6 33.5
python film/export.py 2560 rebuilt.mp4
```

The scripts resolve paths from the film directory. The last command produces `film/rebuilt.mp4` at 1920 × 1080, 30 fps. Choose a fresh filename on each render. The title uses Bodoni and Garamond when available, with Pillow's built-in font as fallback. The preview MP4 in this repository is a smaller 720p encode.

## Source map

- [film.py](film.py) creates the doll and corridor geometry, authors the movement and camera, and runs the renderer.
- [main.frag](main.frag) and [post.frag](post.frag) handle materials, light, fog and grading.
- [mix.py](mix.py) edits and places the recorded sounds. [export.py](export.py) encodes the picture, sound and optional caption track.
- [export_model.py](../tools/export_model.py) bakes named animation clips in place. [export_cues.py](../tools/export_cues.py) separates short WAVs for the game.
- [audio](audio) contains the Sound-generated production sources. **box** is the original music box, **gear** the winding key, **servo** the joint failure, **step** and **run** the footfalls, **hit** the impacts, **hall** the room tone and **voice** the additional dialogue. The opening uses the [approved V2 recording](../game/audio/invitation.wav).
