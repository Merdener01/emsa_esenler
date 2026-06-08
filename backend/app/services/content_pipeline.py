"""
Content pipeline service.
Golden library lookup → YouTube search → verify → transcribe → generate questions.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

import httpx
from googleapiclient.discovery import build
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import ContentItem, ContentStatus, NodeProgress, Question, Transcript
from app.services.question_gen import generate_questions


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

async def assign_content(
    db: AsyncSession,
    node_id: uuid.UUID,
    subtopic: str,
    user_id: uuid.UUID,
) -> ContentItem | None:
    """
    Assign a verified video to the user's node_progress.
    Uses golden library if available, otherwise runs full pipeline.
    """
    # 1. Golden library lookup
    golden = await _golden_library_lookup(db, subtopic)
    if golden:
        await _assign_to_progress(db, user_id, node_id, golden.id)
        return golden

    # 2. Search YouTube
    video_info = await _search_youtube(subtopic)
    if not video_info:
        return None

    # 3. Verify + save candidate
    content = await _get_or_create_content_item(db, video_info)
    if not content:
        return None

    # 4. Fetch transcript
    transcript = await _fetch_transcript(db, content)
    if not transcript:
        return None

    # 5. Generate questions
    questions = await generate_questions(
        transcript_segments=transcript.segments,
        subtopic=subtopic,
        difficulty=2,
        n=3,
    )
    if not questions:
        return None

    # 6. Save questions
    for q_data in questions:
        question = Question(
            content_id=content.id,
            subtopic=q_data.get("subtopic", subtopic),
            difficulty=q_data.get("difficulty", 2),
            prompt=q_data["prompt"],
            options=q_data["options"],
            transcript_ref=q_data.get("transcript_ref"),
            status=ContentStatus.active,
        )
        db.add(question)

    # 7. Mark content as active
    content.status = ContentStatus.active
    content.verified_at = datetime.now(timezone.utc)

    await db.flush()

    # 8. Assign to user's node_progress
    await _assign_to_progress(db, user_id, node_id, content.id)

    return content


# ---------------------------------------------------------------------------
# Auto-retire check (call after each attempt batch)
# ---------------------------------------------------------------------------

async def check_and_retire(db: AsyncSession, content_id: uuid.UUID) -> bool:
    """Return True if content was retired."""
    result = await db.execute(
        select(ContentItem).where(ContentItem.id == content_id)
    )
    content = result.scalar_one_or_none()
    if not content:
        return False

    if (
        content.attempts >= settings.min_sample_for_retire
        and content.attempts > 0
    ):
        pass_rate = content.passes / content.attempts
        content.pass_rate = pass_rate
        if pass_rate < settings.retire_threshold:
            content.status = ContentStatus.retired
            await db.flush()
            return True

    return False


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

async def _golden_library_lookup(db: AsyncSession, subtopic: str) -> ContentItem | None:
    result = await db.execute(
        select(ContentItem)
        .where(
            ContentItem.subtopic == subtopic,
            ContentItem.status == ContentStatus.active,
            ContentItem.has_captions == True,
            ContentItem.is_live_ok == True,
        )
        .order_by(ContentItem.pass_rate.desc().nullslast())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def _search_youtube(subtopic: str) -> dict | None:
    """Search YouTube Data API with whitelist channels."""
    if not settings.youtube_api_key:
        return None

    try:
        youtube = build("youtube", "v3", developerKey=settings.youtube_api_key)

        # Build channel filter
        channel_ids = settings.whitelist_channels
        channel_filter = ",".join(channel_ids) if channel_ids else None

        request_params: dict = {
            "part": "snippet",
            "q": subtopic,
            "type": "video",
            "videoCaption": "closedCaption",
            "relevanceLanguage": "tr",
            "maxResults": 5,
        }
        if channel_filter:
            request_params["channelId"] = channel_ids[0] if len(channel_ids) == 1 else None

        search_response = youtube.search().list(**{k: v for k, v in request_params.items() if v}).execute()
        items = search_response.get("items", [])

        for item in items:
            video_id = item["id"].get("videoId")
            if not video_id:
                continue

            # Verify video details
            video_resp = youtube.videos().list(
                part="contentDetails,status,snippet",
                id=video_id,
            ).execute()

            if not video_resp.get("items"):
                continue

            v = video_resp["items"][0]
            if v["status"].get("embeddable") and v["status"].get("publicStatsViewable"):
                # Parse duration (ISO 8601)
                duration_str = v["contentDetails"].get("duration", "PT0S")
                duration_sec = _parse_duration(duration_str)

                return {
                    "youtube_id": video_id,
                    "title": v["snippet"]["title"],
                    "duration_sec": duration_sec,
                    "channel_id": v["snippet"]["channelId"],
                }
    except Exception as e:
        print(f"YouTube search error: {e}")

    return None


async def _get_or_create_content_item(
    db: AsyncSession, video_info: dict
) -> ContentItem | None:
    """Get existing or create new content item. Verify captions."""
    result = await db.execute(
        select(ContentItem).where(ContentItem.youtube_id == video_info["youtube_id"])
    )
    content = result.scalar_one_or_none()

    # Check if captions available via YouTube API
    has_captions = await _check_captions(video_info["youtube_id"])

    if content is None:
        content = ContentItem(
            youtube_id=video_info["youtube_id"],
            title=video_info["title"],
            subtopic=video_info.get("subtopic", ""),
            duration_sec=video_info.get("duration_sec"),
            has_captions=has_captions,
            is_live_ok=True,
            status=ContentStatus.candidate,
        )
        db.add(content)
        await db.flush()
    else:
        content.has_captions = has_captions
        content.is_live_ok = True

    if not has_captions:
        return None

    return content


async def _check_captions(youtube_id: str) -> bool:
    """Check if YouTube video has captions (Turkish or English)."""
    if not settings.youtube_api_key:
        return True  # assume yes in dev

    try:
        youtube = build("youtube", "v3", developerKey=settings.youtube_api_key)
        captions = youtube.captions().list(part="snippet", videoId=youtube_id).execute()
        items = captions.get("items", [])
        for item in items:
            lang = item["snippet"].get("language", "")
            if lang.startswith("tr") or lang.startswith("en"):
                return True
    except Exception:
        pass
    return False


async def _fetch_transcript(
    db: AsyncSession, content: ContentItem
) -> Transcript | None:
    """Fetch YouTube captions and save as transcript segments."""
    if content.transcript:
        return content.transcript

    # Use youtube-transcript-api style (via httpx to timedtext endpoint)
    segments = await _download_captions(content.youtube_id)
    if not segments:
        return None

    full_text = " ".join(s["text"] for s in segments)
    transcript = Transcript(
        content_id=content.id,
        language="tr",
        segments=segments,
        full_text=full_text,
    )
    db.add(transcript)
    await db.flush()
    return transcript


async def _download_captions(youtube_id: str) -> list[dict] | None:
    """
    Download auto-generated or manual captions from YouTube timedtext API.
    Returns list of {start_sec, end_sec, text}.
    """
    try:
        # Try Turkish first, then English
        for lang in ["tr", "en"]:
            url = (
                f"https://www.youtube.com/api/timedtext"
                f"?v={youtube_id}&lang={lang}&fmt=json3"
            )
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(url)
                if resp.status_code != 200:
                    continue

                data = resp.json()
                events = data.get("events", [])
                segments = []
                for event in events:
                    segs = event.get("segs", [])
                    text = " ".join(s.get("utf8", "") for s in segs).strip()
                    if not text:
                        continue
                    start_ms = event.get("tStartMs", 0)
                    dur_ms = event.get("dDurationMs", 3000)
                    segments.append({
                        "start_sec": round(start_ms / 1000, 1),
                        "end_sec": round((start_ms + dur_ms) / 1000, 1),
                        "text": text,
                    })

                if segments:
                    return segments
    except Exception as e:
        print(f"Caption download error for {youtube_id}: {e}")

    return None


async def _assign_to_progress(
    db: AsyncSession,
    user_id: uuid.UUID,
    node_id: uuid.UUID,
    content_id: uuid.UUID,
) -> None:
    result = await db.execute(
        select(NodeProgress).where(
            NodeProgress.user_id == user_id,
            NodeProgress.node_id == node_id,
        )
    )
    progress = result.scalar_one_or_none()
    if progress:
        progress.content_id = content_id


def _parse_duration(duration: str) -> int:
    """Parse ISO 8601 duration to seconds. e.g. PT4M13S → 253"""
    import re
    match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", duration)
    if not match:
        return 0
    h = int(match.group(1) or 0)
    m = int(match.group(2) or 0)
    s = int(match.group(3) or 0)
    return h * 3600 + m * 60 + s
