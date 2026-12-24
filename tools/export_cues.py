"""Separate game-ready cues from the recorded performances used in the short."""
from pathlib import Path
import subprocess
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "game/audio"
STEMS = ROOT / "film/audio"
FILTER = ("asetrate=54720,aresample=48000,atempo=0.82,highpass=f=480,highpass=f=390,"
          "equalizer=f=1100:t=q:w=3:g=5,equalizer=f=2300:t=q:w=4:g=3,lowpass=f=3000,"
          "lowpass=f=3250,acompressor=threshold=0.018:ratio=2:attack=2:release=40")


def cue(src, name, start, length, fx="anull"):
    source = AUDIO / "invitation.wav" if src == "invite" else STEMS / (src + ".wav")
    # Normalize individual peaks before routing through the game's spatial mixer.
    from array import array
    import sys
    import wave
    data = subprocess.check_output([
        imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-ss", str(start),
        "-t", str(length), "-i", str(source), "-af", fx, "-ar", "48000", "-ac", "1",
        "-f", "f32le", "-"
    ])
    samples = array("f", data)
    if sys.byteorder != "little":
        samples.byteswap()
    gain = 26000 / max(map(abs, samples))
    audio = array("h", (round(v * gain * min(1, i / 240, (len(samples)-1-i) / 960))
                        for i, v in enumerate(samples)))
    if sys.byteorder != "little":
        audio.byteswap()
    with wave.open(str(AUDIO / (name + ".wav")), "wb") as file:
        file.setparams((1, 2, 48000, len(audio), "NONE", ""))
        file.writeframes(audio.tobytes())


if __name__ == "__main__":
    for name, start, length in [("watch-me", .23, 1.59), ("your-turn", 3.06, 1.72),
                                ("again", 6.24, 1.65), ("please-dont-leave", 9.22, 2.42),
                                ("did-i-break-you", 14.1, 3.13)]:
        cue("voice", name, start, length, FILTER)
    cue("invite", "giggle", 1.96, 1.65)
    cue("gear", "wind", .73, .97)
    cue("hit", "click", .1, .82)
    cue("hit", "stomp", 4.94, 1.3)
    cue("servo", "seize", 1.52, 9.4, "asetrate=75360,aresample=48000")
