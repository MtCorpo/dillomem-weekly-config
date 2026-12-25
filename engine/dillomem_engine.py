import json
import subprocess
from pathlib import Path

PLANS = json.loads(Path("config/plans.json").read_text(encoding="utf-8"))["plans"]

RES_MAP = {
    "720p": (720, 1280),
    "1080p": (1080, 1920),
    "4k": (2160, 3840),
}

def render_reel(plan: str, image_path: str, out_path: str, audio_path: str | None = None, duration: int = 8):
    cfg = PLANS[plan]
    w, h = RES_MAP[cfg["max_resolution"]]
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)

    vf = (
        f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,format=yuv420p"
    )
    if not cfg["watermark_removable"]:
        vf += ",drawtext=text='DilloCrocoDillo':x=w-tw-24:y=h-th-24:fontsize=28:fontcolor=white@0.65"

    cmd = ["ffmpeg", "-y", "-loop", "1", "-i", image_path]
    if audio_path:
        cmd += ["-i", audio_path, "-shortest"]
    else:
        cmd += ["-t", str(duration)]
    cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "fast", "-crf", "23"]
    if audio_path:
        cmd += ["-c:a", "aac", "-b:a", "128k"]
    cmd.append(out_path)
    subprocess.run(cmd, check=True)
