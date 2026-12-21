"""Decode the finished MP4 and validate native delivery before replacing an existing file."""

import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path


def verify(video, spec, audio=False):
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", video]
        )
    )["streams"]
    picture = next(s for s in streams if s["codec_type"] == "video")
    expected = spec["frames"] / spec["fps"]
    if [picture["width"], picture["height"]] != spec["native_size"]:
        raise ValueError("Wrong native frame size")
    if (
        Fraction(picture["avg_frame_rate"]) != spec["fps"]
        or int(picture["nb_frames"]) != spec["frames"]
    ):
        raise ValueError("Unexpected frame count or playback rate")
    if audio and not any(s["codec_type"] == "audio" for s in streams):
        raise ValueError("Missing requested audio")
    for s in streams:
        if (
            abs(float(s["duration"]) - expected) > max(0.05, 1 / spec["fps"])
            or abs(float(s["start_time"])) > 0.05
        ):
            raise ValueError("Track timing differs from the scene")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", video, "-f", "null", "-"], check=True
    )


if __name__ == "__main__":
    verify(sys.argv[1], json.loads(Path(sys.argv[2]).read_text()), bool(sys.argv[3]))
