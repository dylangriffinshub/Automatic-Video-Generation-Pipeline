"""B-roll vision + Claude narration for the video pipeline.

Adds the travel-video feature on top of the existing Reddit pipeline:
given a folder of raw B-roll clips, sample frames, analyze them with Gemini
Vision in chronological order, then prompt Claude to write a per-scene travel
narration script. The output is a list of scenes with text + target duration
that the assembler (main.py) can render with ElevenLabs voiceover and captions.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

import cv2

try:
    import google.generativeai as genai
except Exception:  # gemini optional unless used
    genai = None

try:
    import anthropic
except Exception:  # claude optional unless used
    anthropic = None


def sample_frames(video_path: str, every_n_sec: int = 3) -> list[str]:
    """Extract one frame every `every_n_sec` seconds into a temp dir.

    Returns the list of frame image paths in chronological order. This is the
    bounded frame sampling that keeps Gemini cost down while preserving order.
    """
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, int(fps * every_n_sec))
    out_dir = Path(tempfile.mkdtemp(prefix="frames_"))
    frames: list[str] = []
    idx = 0
    pos = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if pos % step == 0:
            p = out_dir / f"frame_{idx:04d}.jpg"
            cv2.imwrite(str(p), frame)
            frames.append(str(p))
            idx += 1
        pos += 1
    cap.release()
    return frames


def analyze_scene(frames: list[str], api_key: str | None = None) -> str:
    """Send sampled frames to Gemini Vision, return a chronological scene summary."""
    if genai is None:
        raise RuntimeError("google.generativeai not installed")
    if api_key:
        genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-1.5-pro")
    contents = [
        "These frames are from one continuous B-roll clip in chronological order. "
        "Describe what happens scene by scene, in order, with a short label and the "
        "approximate subject and setting for each. Keep it factual."
    ]
    for f in frames:
        contents.append({"mime_type": "image/jpeg", "data": Path(f).read_bytes()})
    resp = model.generate_content(contents)
    return resp.text or ""


def write_narration(scene_summary: str, api_key: str | None = None) -> str:
    """Prompt Claude API to turn the scene summary into a travel narration script."""
    if anthropic is None:
        raise RuntimeError("anthropic not installed")
    client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
    msg = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        messages=[
            {
                "role": "user",
                "content": (
                    "You are writing a short travel video narration. Given this "
                    "chronological B-roll scene summary, write a warm, punchy "
                    "narration script split into clearly numbered scenes that match "
                    "the order of the footage. Each scene should be one or two "
                    "sentences. Output only the numbered script.\n\n"
                    f"{scene_summary}"
                ),
            }
        ],
    )
    return "".join(block.text for block in msg.content if hasattr(block, "text"))


def build_script_from_broll(folder: str, gemini_key=None, claude_key=None) -> str:
    """Full feature: folder of clips -> Gemini Vision -> Claude narration text."""
    clips = sorted(
        p for p in Path(folder).iterdir()
        if p.suffix.lower() in {".mp4", ".mov", ".mkv", ".webm"}
    )
    summaries: list[str] = []
    for clip in clips:
        frames = sample_frames(str(clip))
        summaries.append(analyze_scene(frames, gemini_key))
    combined = "\n\n".join(
        f"Clip {i + 1}:\n{s}" for i, s in enumerate(summaries)
    )
    return write_narration(combined, claude_key)


if __name__ == "__main__":
    # Smoke test: build a script from a local B-roll folder passed as argv[1].
    import sys

    if len(sys.argv) > 1:
        print(build_script_from_broll(sys.argv[1]))
    else:
        print("usage: python vision_script.py <broll_folder>")
