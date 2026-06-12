"""
YouTube learning tool for equity_agent.

Two capabilities:
  1. transcript <url-or-id>   - fetch the full transcript of any video (no API key needed)
  2. search "<query>"         - search YouTube for videos (uses YOUTUBE_API_KEY from .env)

Usage:
  python tools/youtube_learn.py transcript https://www.youtube.com/watch?v=dEG-BIt-D4o
  python tools/youtube_learn.py transcript dEG-BIt-D4o --save
  python tools/youtube_learn.py search "claude code github integration" --max 10

Transcripts saved with --save go to tools/transcripts/<video_id>.md
"""

import argparse
import os
import re
import sys
from pathlib import Path

# Windows console defaults to cp1252 which chokes on transcript characters
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TRANSCRIPT_DIR = Path(__file__).resolve().parent / "transcripts"


def load_env():
    env_path = PROJECT_ROOT / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, val = line.partition("=")
                os.environ.setdefault(key.strip(), val.strip())


def extract_video_id(url_or_id: str) -> str:
    patterns = [
        r"(?:v=|youtu\.be/|embed/|shorts/)([A-Za-z0-9_-]{11})",
        r"^([A-Za-z0-9_-]{11})$",
    ]
    for p in patterns:
        m = re.search(p, url_or_id)
        if m:
            return m.group(1)
    raise ValueError(f"Could not extract video id from: {url_or_id}")


def get_transcript(url_or_id: str, save: bool = False) -> str:
    from youtube_transcript_api import YouTubeTranscriptApi

    video_id = extract_video_id(url_or_id)
    api = YouTubeTranscriptApi()
    try:
        fetched = api.fetch(video_id)
    except Exception:
        # fall back to any available language, including auto-generated
        transcript_list = api.list(video_id)
        transcript = next(iter(transcript_list))
        fetched = transcript.fetch()

    lines = []
    for snippet in fetched:
        text = snippet.text.replace("\n", " ").strip()
        if text:
            ts = int(snippet.start)
            lines.append(f"[{ts // 60:02d}:{ts % 60:02d}] {text}")
    full = "\n".join(lines)

    if save:
        TRANSCRIPT_DIR.mkdir(exist_ok=True)
        out = TRANSCRIPT_DIR / f"{video_id}.md"
        out.write_text(f"# Transcript: {video_id}\n\n{full}\n", encoding="utf-8")
        print(f"Saved to {out}", file=sys.stderr)

    return full


def search_videos(query: str, max_results: int = 10) -> list:
    from googleapiclient.discovery import build

    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        sys.exit("YOUTUBE_API_KEY not found in environment or .env")

    yt = build("youtube", "v3", developerKey=api_key)
    resp = (
        yt.search()
        .list(q=query, part="snippet", type="video", maxResults=max_results,
              relevanceLanguage="en", order="relevance")
        .execute()
    )
    results = []
    for item in resp.get("items", []):
        results.append({
            "id": item["id"]["videoId"],
            "title": item["snippet"]["title"],
            "channel": item["snippet"]["channelTitle"],
            "published": item["snippet"]["publishedAt"][:10],
            "url": f"https://www.youtube.com/watch?v={item['id']['videoId']}",
        })
    return results


def main():
    load_env()
    parser = argparse.ArgumentParser(description="YouTube learning tool")
    sub = parser.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("transcript", help="Fetch video transcript")
    t.add_argument("video", help="YouTube URL or video id")
    t.add_argument("--save", action="store_true", help="Save to tools/transcripts/")

    s = sub.add_parser("search", help="Search YouTube videos")
    s.add_argument("query", help="Search query")
    s.add_argument("--max", type=int, default=10, help="Max results")

    args = parser.parse_args()

    if args.cmd == "transcript":
        print(get_transcript(args.video, save=args.save))
    elif args.cmd == "search":
        for r in search_videos(args.query, args.max):
            print(f"{r['published']}  {r['title']}  ({r['channel']})\n    {r['url']}")


if __name__ == "__main__":
    main()
