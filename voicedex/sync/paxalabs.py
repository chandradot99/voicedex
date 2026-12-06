"""
Paxa Labs (Bangkok) — Thai, English and Mandarin text-to-speech, multilingual speech-to-text.

Source: mixed.
  - GET https://api.paxalabs.com/v1/models (public, no key): every served model with its product,
    credit rate, limits and accepted formats/encodings. Only `product` "tts" / "stt" are kept (the same
    listing carries OCR, extraction and translation models).
  - GET https://api.paxalabs.com/v1/voices (public, no key): one entry per (voice, model); a voice id
    shared by two models is merged into one voice compatible with both.
  - Docs pass (optional, .sync-cache): fills what the listing doesn't carry (STT languages, TTS output
    formats and rates, capabilities, interfaces, recommendation). When no docs cache exists the API
    records are returned alone and merge keeps the reviewed docs values already in data/.

Prices: the API publishes credits; Paxa's pricing page fixes the credit price (1,000 credits = $1, the
pay-as-you-go refill: $10 buys 10,000 credits, the same base rate on every plan).
"""

from __future__ import annotations

from datetime import datetime, timezone

import httpx

from voicedex.sync.ai_parser import AIParserError, parse_models_from_docs
from voicedex.sync.base import HTTP_TIMEOUT, ProviderSyncer, SyncModel, SyncResult, SyncVoice
from voicedex.sync.language import normalize_languages

_API = "https://api.paxalabs.com/v1"
_MODELS_URL = f"{_API}/models"
_VOICES_URL = f"{_API}/voices"
_PRICING_URL = "https://paxalabs.com/pricing"
# Published on the pricing page: "1,000 credits = $1"; refills are $10 per 10,000 credits.
_USD_PER_CREDIT = 0.001

_STT_DOCS = [
    "https://paxalabs.com/docs/speech-to-text.md",
    "https://paxalabs.com/docs/api/stt.md",
    "https://paxalabs.com/docs/api/stt-live.md",
    "https://paxalabs.com/speech-to-text.md",
]
_TTS_DOCS = [
    "https://paxalabs.com/docs/text-to-speech.md",
    "https://paxalabs.com/docs/api/text-to-speech.md",
    "https://paxalabs.com/docs/live-streaming.md",
    "https://paxalabs.com/text-to-speech.md",
]
_DOCS_GUIDANCE = (
    "The model list comes from GET /v1/models; return one record per {kind} model id it lists, only with what "
    "the docs add: languages, audio formats and sample rates, capabilities, interfaces, description, and "
    "lineage (recommended / recommended_for / replaces) as the docs state them. No pricing (the API gives it)."
)

_GENDER = {"m": "male", "f": "female"}


class PaxaLabsSyncer(ProviderSyncer):
    provider_id = "paxalabs"
    source = "mixed"

    async def sync(self) -> SyncResult:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            models_resp = await client.get(_MODELS_URL)
            models_resp.raise_for_status()
            voices_resp = await client.get(_VOICES_URL)
            voices_resp.raise_for_status()
        models_data, voices_data = models_resp.json(), voices_resp.json()

        voices = self._parse_voices(voices_data)
        stt, tts = self._parse_models(models_data, voices_data)
        stt = _enrich(stt, await _docs_models(self.provider_id, "stt", _STT_DOCS))
        tts = _enrich(tts, await _docs_models(self.provider_id, "tts", _TTS_DOCS))
        return SyncResult(
            stt_models=stt, tts_models=tts, tts_voices=voices, source=self.source,
            api_urls=[_MODELS_URL, _VOICES_URL],
            docs_urls=[*_STT_DOCS, *_TTS_DOCS, _PRICING_URL],
        )

    # ── Parsing (pure; tested with recorded payloads) ─────────────────────────

    def _parse_models(self, models_data: dict, voices_data: dict) -> tuple[list[SyncModel], list[SyncModel]]:
        created = {d["id"]: d.get("created") for d in models_data.get("data") or [] if d.get("id")}
        voice_langs = _voice_languages_by_model(voices_data)
        stt: list[SyncModel] = []
        tts: list[SyncModel] = []
        for m in models_data.get("models") or []:
            mid, product = m.get("id"), m.get("product")
            if not mid or product not in ("stt", "tts"):
                continue
            meta: dict = {"min_request_credits": m.get("min_request_credits")}
            if ts := created.get(mid):
                meta["released_on"] = datetime.fromtimestamp(ts, tz=timezone.utc).date().isoformat()
            common = dict(
                model_id=mid,
                display_name=m.get("name") or mid,
                type=product,
                lifecycle="beta" if mid.endswith("-preview") else "ga",
            )
            if product == "tts":
                meta |= {"max_stream_chars": m.get("max_stream_chars"),
                         "credits_per_1k_chars": m.get("credits_per_1k_chars")}
                tts.append(SyncModel(
                    **common,
                    languages=sorted(voice_langs.get(mid, set())),
                    streaming=m.get("max_stream_chars") is not None,
                    max_text_chars=m.get("max_chars"),
                    pricing=_pricing(m),
                    meta={k: v for k, v in meta.items() if v is not None},
                ))
            else:
                encodings = m.get("encodings") or []
                formats = [str(f).lower() for f in m.get("formats") or []]
                formats += [_encoding_format(e["encoding"]) for e in encodings if e.get("encoding")]
                meta |= {"credits_per_hour": m.get("credits_per_hour"),
                         "max_session_seconds": m.get("max_session_seconds"),
                         "diarization_limit_seconds": m.get("diarization_limit_seconds"),
                         "max_bytes": m.get("max_bytes"),
                         "encodings": [e["encoding"] for e in encodings if e.get("encoding")] or None,
                         "batch": bool(m.get("formats"))}
                stt.append(SyncModel(
                    **common,
                    streaming=bool(encodings),
                    audio_formats=list(dict.fromkeys(formats)),
                    sample_rates_hz=sorted({int(r) for e in encodings for r in e.get("sample_rates") or []}),
                    max_audio_seconds=m.get("max_duration_seconds"),
                    pricing=_pricing(m),
                    meta={k: v for k, v in meta.items() if v is not None},
                ))
        for models in (stt, tts):
            _mark_default(models, created)
        return stt, tts

    def _parse_voices(self, voices_data: dict) -> list[SyncVoice]:
        all_langs = _all_voice_languages(voices_data)
        by_id: dict[str, SyncVoice] = {}
        for v in voices_data.get("voices") or []:
            vid, model = v.get("id"), v.get("model")
            if not vid:
                continue
            # language null = the voice speaks every language of the roster natively (API reference)
            langs = normalize_languages([v["language"]]) if v.get("language") else all_langs
            caps = ["emotion"] if v.get("emotion_tags") else []
            if not v.get("language"):
                caps.append("multilingual_native")
            voice = by_id.get(vid)
            if voice is None:
                voice = by_id[vid] = SyncVoice(
                    voice_id=vid,
                    display_name=v.get("name") or vid,
                    gender=_GENDER.get(v.get("gender") or ""),
                    category="premade",
                    description=v.get("description"),
                    accent=v.get("accent"),
                )
            voice.languages = list(dict.fromkeys([*voice.languages, *langs]))
            if model and model not in voice.compatible_models:
                voice.compatible_models.append(model)
            voice.capabilities = list(dict.fromkeys([*voice.capabilities, *caps]))
            voice.accent = voice.accent or (v.get("accent") or None)
            if v.get("experimental"):
                voice.meta.setdefault("experimental_on", []).append(model)
            if v.get("emotion_tags"):
                voice.meta["emotion_tags"] = v["emotion_tags"]
        return list(by_id.values())


# ── Helpers ───────────────────────────────────────────────────────────────────

def _all_voice_languages(voices_data: dict) -> list[str]:
    return normalize_languages(sorted({v["language"] for v in voices_data.get("voices") or [] if v.get("language")}))


def _voice_languages_by_model(voices_data: dict) -> dict[str, set[str]]:
    all_langs = _all_voice_languages(voices_data)
    out: dict[str, set[str]] = {}
    for v in voices_data.get("voices") or []:
        if not v.get("model"):
            continue
        langs = normalize_languages([v["language"]]) if v.get("language") else all_langs
        out.setdefault(v["model"], set()).update(langs)
    return out


def _encoding_format(encoding: str) -> str:
    e = encoding.lower()
    return "pcm" if e.startswith("pcm") else e


def _pricing(m: dict) -> dict:
    today = datetime.now(timezone.utc).date().isoformat()
    if (c := m.get("credits_per_1k_chars")) is not None:
        return {"unit": "character", "price_usd": round(c / 1000 * _USD_PER_CREDIT, 10), "as_of": today,
                "source_url": _PRICING_URL,
                "notes": f"{c:g} credits per 1,000 characters at 1,000 credits = $1 (pay-as-you-go refill); "
                         "same rate on every plan. Timestamps bill at 1.25x, designed voices at 1.25x."}
    if (c := m.get("credits_per_hour")) is not None:
        return {"unit": "hour", "price_usd": round(c * _USD_PER_CREDIT, 6), "as_of": today,
                "source_url": _PRICING_URL,
                "notes": f"{c:g} credits per hour of audio at 1,000 credits = $1 (pay-as-you-go refill); "
                         "same rate on every plan."}
    return {}


def _mark_default(models: list[SyncModel], created: dict) -> None:
    """Newest generally-available model per type (a research preview is never the default)."""
    ga = [m for m in models if m.lifecycle == "ga"]
    if ga:
        max(ga, key=lambda m: created.get(m.model_id) or 0).is_default = True


async def _docs_models(provider_id: str, kind: str, urls: list[str]) -> list[SyncModel]:
    try:
        found, _ = await parse_models_from_docs(
            seed_urls=urls, provider_id=provider_id, model_type=kind, guidance=_DOCS_GUIDANCE.format(kind=kind))
    except AIParserError:
        return []   # no docs pass this run: merge keeps the reviewed docs values already in data/
    return found


_LINEAGE = ("recommended", "recommended_for", "replaces")


def _enrich(api_models: list[SyncModel], docs_models: list[SyncModel]) -> list[SyncModel]:
    """Fill API records with docs-only facts. The API decides which models exist; docs-only ids are dropped."""
    docs = {m.model_id: m for m in docs_models}
    for m in api_models:
        d = docs.get(m.model_id)
        if d is None:
            continue
        m.languages = m.languages or d.languages
        m.audio_formats = m.audio_formats or d.audio_formats
        m.sample_rates_hz = m.sample_rates_hz or d.sample_rates_hz
        m.capabilities = m.capabilities or d.capabilities
        m.interfaces = m.interfaces or d.interfaces
        m.description = m.description or d.description
        m.meta |= {k: d.meta[k] for k in _LINEAGE if d.meta.get(k) is not None}
    return api_models
