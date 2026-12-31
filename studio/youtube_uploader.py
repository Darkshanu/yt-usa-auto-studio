"""Official YouTube Data API v3 uploader with safe dry-run default."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def upload_video_to_youtube(
    video_path: str,
    title: str,
    description: str,
    tags: list[str],
    category_id: str = "27",
    privacy_status: str = "private",
    publish_at_utc: str | None = None,
    thumbnail_path: str = "",
    made_for_kids: bool = False,
    credentials_dir: Path | None = None,
    dry_run: bool = True,
) -> dict[str, Any]:
    cred_dir = credentials_dir or Path("credentials")
    secrets_file = cred_dir / "client_secrets.json"
    token_file = cred_dir / "token.json"

    body: dict[str, Any] = {
        "snippet": {
            "title": title[:100],
            "description": description[:4900],
            "tags": tags[:15],
            "categoryId": category_id,
            "defaultLanguage": "en-US",
            "defaultAudioLanguage": "en-US",
        },
        "status": {
            "privacyStatus": "private" if publish_at_utc else privacy_status,
            "selfDeclaredMadeForKids": made_for_kids,
        },
    }
    if publish_at_utc:
        body["status"]["publishAt"] = publish_at_utc

    if dry_run or not video_path or not Path(video_path).exists():
        return {
            "uploaded": False,
            "mode": "dry-run",
            "reason": "Dry-run enabled or final_video.mp4 missing. Ready to upload once OAuth is configured.",
            "payload": body,
        }

    if not secrets_file.exists():
        return {
            "uploaded": False,
            "mode": "awaiting-oauth",
            "reason": f"Missing {secrets_file}. Download OAuth Desktop client JSON from Google Cloud Console (YouTube Data API v3).",
            "payload": body,
        }

    from google.auth.transport.requests import Request  # type: ignore
    from google.oauth2.credentials import Credentials  # type: ignore
    from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
    from googleapiclient.discovery import build  # type: ignore
    from googleapiclient.http import MediaFileUpload  # type: ignore

    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    creds = None
    if token_file.exists():
        creds = Credentials.from_authorized_user_file(str(token_file), scopes)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(secrets_file), scopes)
            creds = flow.run_local_server(port=0)
        token_file.write_text(creds.to_json(), encoding="utf-8")

    yt = build("youtube", "v3", credentials=creds)
    media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)
    request = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    video_id = response.get("id", "")

    if thumbnail_path and Path(thumbnail_path).exists() and video_id:
        try:
            yt.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(thumbnail_path, mimetype="image/jpeg"),
            ).execute()
        except Exception:
            pass

    return {
        "uploaded": bool(video_id),
        "mode": "live",
        "video_id": video_id,
        "url": f"https://youtube.com/watch?v={video_id}" if video_id else "",
    }
