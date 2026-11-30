"""
SILMA AI — Arabic (Modern Standard and Saudi dialect) and English text-to-speech.

Source: api. SILMA publishes an unauthenticated model list (OpenRouter's provider schema) with each model's
id, description, per-character price, max input length, output format, streaming flag and voices. Languages are
read from the description SILMA writes for each model; a description naming no known language leaves it empty.
Features come from a docs pass (scripts/apply_docs.py).
"""

from __future__ import annotations

import re
from datetime import date

import httpx

from voicedex.sync.base import HTTP_TIMEOUT, ProviderSyncer, SyncModel, SyncResult, SyncVoice, get_with_retry
from voicedex.sync.language import normalize_languages

MODELS_URL = "https://api.silma.ai/openrouter/v1/models"

# Phrases SILMA uses in model descriptions → BCP-47. Longest first, so "Saudi-dialect Arabic" wins over "Arabic".
_LANGUAGE_PHRASES = [
    (r"saudi[- ]dialect arabic|saudi arabic", "ar-SA"),
    (r"modern standard arabic", "ar"),
    (r"\barabic\b", "ar"),
    (r"\benglish\b", "en"),
]


def _languages(text: str) -> list[str]:
    text = (text or "").lower()
    for pattern, code in _LANGUAGE_PHRASES:
        if re.search(pattern, text):
            return [code]
    return []


def parse(payload: dict, today: date | None = None) -> tuple[list[SyncModel], list[SyncVoice]]:
    today = today or date.today()
    models: list[SyncModel] = []
    voices: dict[str, SyncVoice] = {}
    for row in payload.get("data") or []:
        if row.get("is_ready") is False:
            continue
        inp = (row.get("input_modalities") or [{}])[0]
        out = (row.get("output_modalities") or [{}])[0]
        params = out.get("supported_parameters") or {}
        langs = normalize_languages(_languages(row.get("description") or row.get("name") or ""))
        price = next((p for p in inp.get("pricing") or [] if p.get("unit") == "character" and p.get("cost_usd")), None)
        max_len = (inp.get("supported_inputs") or {}).get("max_prompt_length") or {}
        models.append(SyncModel(
            model_id=row["id"],
            display_name=row.get("name") or row["id"],
            type="tts",
            languages=langs,
            streaming=bool(out.get("streaming")),
            description=row.get("description"),
            audio_formats=[f.lower() for f in (params.get("response_format") or {}).get("values") or []],
            max_text_chars=max_len.get("value") if max_len.get("unit") == "character" else None,
            pricing={"unit": "character", "price_usd": float(price["cost_usd"]), "as_of": today.isoformat(),
                     "source_url": MODELS_URL} if price else {},
            meta={k: v for k, v in {
                "speed_range": [params["speed"].get("min"), params["speed"].get("max")] if "speed" in params else None,
                "deployment_region": row.get("deployment_region"),
            }.items() if v},
        ))
        for vid in (params.get("voice") or {}).get("values") or []:
            v = voices.get(vid)
            if v is None:
                v = voices[vid] = SyncVoice(voice_id=vid, display_name=vid.capitalize(), category="premade",
                                            languages=[], compatible_models=[])
            v.compatible_models.append(row["id"])
            v.languages = normalize_languages(sorted(set(v.languages) | set(langs)))
    return models, list(voices.values())


class SilmaSyncer(ProviderSyncer):
    provider_id = "silma"
    source = "api"

    async def sync(self) -> SyncResult:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            resp = await get_with_retry(client, MODELS_URL)
            resp.raise_for_status()
        models, voices = parse(resp.json())
        return SyncResult(stt_models=[], tts_models=models, tts_voices=voices, source=self.source,
                          api_urls=[MODELS_URL],
                          notes=f"{len(models)} TTS models, {len(voices)} voices from the public model list.")
