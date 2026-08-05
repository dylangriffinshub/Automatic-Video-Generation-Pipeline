"""Auto-post the finished video to YouTube and Instagram.

Wraps the two upload paths the pipeline needs:
- YouTube Data API v3 (resumable upload)
- Instagram Graph API (reel upload via a Facebook page-linked IG account)

Both are optional: import the functions you need and pass credentials via env
or arguments. Failures raise so the caller can decide whether to retry.
"""

from __future__ import annotations

import os
from pathlib import Path

try:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
except Exception:  # youtube optional unless used
    build = None
    MediaFileUpload = None

try:
    import requests
except Exception:
    requests = None


def upload_youtube(
    video_path: str,
    title: str,
    description: str = "",
    category: str = "22",
    privacy: str = "private",
    token: str | None = None,
) -> str:
    """Upload `video_path` to YouTube. Returns the uploaded video id."""
    if build is None:
        raise RuntimeError("googleapiclient not installed")
    creds = token or os.environ.get("YOUTUBE_TOKEN")
    if not creds:
        raise RuntimeError("YOUTUBE_TOKEN not set")
    youtube = build("youtube", "v3", developerKey=creds)
    body = {
        "snippet": {"title": title, "description": description, "categoryId": category},
        "status": {"privacyStatus": privacy},
    }
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = req.execute()
    return resp["id"]


def upload_instagram(
    video_path: str,
    caption: str,
    ig_user_id: str | None = None,
    token: str | None = None,
) -> str:
    """Upload `video_path` as an Instagram reel. Returns the media id."""
    if requests is None:
        raise RuntimeError("requests not installed")
    ig_user_id = ig_user_id or os.environ.get("IG_USER_ID")
    token = token or os.environ.get("IG_TOKEN")
    if not ig_user_id or not token:
        raise RuntimeError("IG_USER_ID / IG_TOKEN not set")

    # Step 1: create the media container (video must be a public URL or use the
    # file upload endpoint). Here we use the hosted-video URL form; for a local
    # file, host it first or use the IG content-publishing file flow.
    url = f"https://graph.facebook.com/v19.0/{ig_user_id}/media"
    resp = requests.post(
        url,
        data={
            "media_type": "REELS",
            "video_url": _to_public_url(video_path),
            "caption": caption,
            "access_token": token,
        },
        timeout=60,
    )
    resp.raise_for_status()
    container_id = resp.json()["id"]

    # Step 2: publish the container
    pub = requests.post(
        f"https://graph.facebook.com/v19.0/{ig_user_id}/media_publish",
        data={"creation_id": container_id, "access_token": token},
        timeout=60,
    )
    pub.raise_for_status()
    return pub.json()["id"]


def _to_public_url(local_path: str) -> str:
    """Return a public URL for a local file. Override with your own hoster.

    The IG Graph API needs a publicly reachable URL for REELS. In production
    this uploads to S3/GCS and returns the signed URL; here we read an env var
    so the caller controls hosting.
    """
    env_url = os.environ.get("VIDEO_PUBLIC_URL")
    if env_url:
        return env_url
    if Path(local_path).exists() and local_path.startswith("http"):
        return local_path
    raise RuntimeError(
        "Instagram needs a public video URL. Set VIDEO_PUBLIC_URL or host the file."
    )


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        p = sys.argv[1]
        print("upload_youtube id:", upload_youtube(p, "Travel reel"))
    else:
        print("usage: python autopost.py <video.mp4>")
