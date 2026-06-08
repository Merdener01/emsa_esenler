"""
Question generation via Claude API from transcript segments.
"""
from __future__ import annotations

import json
import uuid
from typing import Any

import anthropic

from app.config import settings

client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

GENERATION_PROMPT = """Sen bir eğitim içeriği uzmanısın. Verilen transkript segmentlerinden 3 adet çoktan seçmeli soru üreteceksin.

KURALLAR:
1. Sadece transkriptte geçen bilgileri kullan, ek bilgi ekleme
2. Her soruda tam olarak 1 adet "correct": true seçenek olsun
3. Her soru için transcript_ref zorunlu ({start_sec, end_sec})
4. Türkçe yaz, B1 okuma seviyesi, soru taktiği kullanma
5. Yanlış seçenekler (distractors) transkriptten alınan ama yanlış bilgilerden oluşsun
6. Zorluk: 1=temel hatırlama, 2=anlama/uygulama, 3=çıkarım

Konu: {subtopic}
Zorluk seviyesi: {difficulty}

Transkript segmentleri:
{segments}

Yanıtı SADECE aşağıdaki JSON formatında ver, başka metin ekleme:
{{
  "questions": [
    {{
      "prompt": "Soru metni burada",
      "difficulty": {difficulty},
      "subtopic": "{subtopic}",
      "transcript_ref": {{"start_sec": 0, "end_sec": 0}},
      "options": [
        {{"key": "a", "text": "Doğru cevap", "correct": true}},
        {{"key": "b", "text": "Yanlış seçenek 1", "correct": false}},
        {{"key": "c", "text": "Yanlış seçenek 2", "correct": false}},
        {{"key": "d", "text": "Yanlış seçenek 3", "correct": false}}
      ]
    }}
  ]
}}"""

RETRY_PROMPT = """Sen bir eğitim içeriği uzmanısın. Aşağıdaki transkriptten YENİ sorular üret.
Önceden sorulan soruların benzerini üretme.

KURALLAR (aynı):
1. Sadece transkriptte geçen bilgileri kullan
2. Her soruda tam olarak 1 adet "correct": true seçenek
3. transcript_ref zorunlu
4. Türkçe, B1 seviyesi
5. Odaklanılacak alt konu: {focus_subtopic}

Önceki soruların ana konuları (bunları tekrarlama):
{avoided_prompts}

Konu: {subtopic}
Zorluk: {difficulty}

Transkript:
{segments}

Yanıtı SADECE JSON formatında ver:
{{
  "questions": [...]
}}"""


def _segments_to_text(segments: list[dict], max_chars: int = 8000) -> str:
    lines = []
    for seg in segments:
        start = seg.get("start_sec", 0)
        end = seg.get("end_sec", 0)
        text = seg.get("text", "")
        lines.append(f"[{start}s-{end}s] {text}")
    full = "\n".join(lines)
    return full[:max_chars]


def _validate_questions(raw: list[dict]) -> list[dict]:
    valid = []
    for q in raw:
        options = q.get("options", [])
        correct_count = sum(1 for o in options if o.get("correct"))
        if correct_count != 1:
            continue
        if not q.get("prompt"):
            continue
        ref = q.get("transcript_ref")
        if not ref or "start_sec" not in ref or "end_sec" not in ref:
            continue
        valid.append(q)
    return valid


async def generate_questions(
    transcript_segments: list[dict],
    subtopic: str,
    difficulty: int = 2,
    n: int = 3,
    focus_subtopic: str | None = None,
    avoided_prompts: list[str] | None = None,
) -> list[dict]:
    """
    Generate n MCQs from transcript. Returns validated question dicts.
    Retries once on validation failure.
    """
    segments_text = _segments_to_text(transcript_segments)

    if focus_subtopic or avoided_prompts:
        prompt = RETRY_PROMPT.format(
            subtopic=subtopic,
            difficulty=difficulty,
            focus_subtopic=focus_subtopic or subtopic,
            avoided_prompts="\n".join(avoided_prompts or [])[:2000],
            segments=segments_text,
        )
    else:
        prompt = GENERATION_PROMPT.format(
            subtopic=subtopic,
            difficulty=difficulty,
            segments=segments_text,
        )

    for attempt in range(2):
        message = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}],
        )
        raw_text = message.content[0].text.strip()

        # Extract JSON even if there's surrounding text
        start = raw_text.find("{")
        end = raw_text.rfind("}") + 1
        if start == -1 or end == 0:
            continue

        try:
            parsed = json.loads(raw_text[start:end])
            questions = parsed.get("questions", [])
            validated = _validate_questions(questions)
            if validated:
                return validated[:n]
        except json.JSONDecodeError:
            continue

    return []
