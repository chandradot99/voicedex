"""Paxa Labs /v1/models + /v1/voices parsing — recorded payloads (trimmed), 2026-12-06."""

from voicedex.sync.base import SyncModel
from voicedex.sync.paxalabs import PaxaLabsSyncer, _enrich


def _model(mid, product, **kw):
    base = {"id": mid, "name": kw.pop("name", mid), "product": product, "max_chars": None, "max_stream_chars": None,
            "credits_per_1k_chars": None, "credits_per_hour": None, "max_duration_seconds": None,
            "max_session_seconds": None, "encodings": None, "formats": None, "min_request_credits": 0.1,
            "voices": []}
    return base | kw


MODELS = {
    "models": [
        _model("paxa-tts-flash-v1", "tts", name="Paxa TTS Flash", max_chars=5000, max_stream_chars=20000,
               credits_per_1k_chars=10, voices=["khanomkrok", "somtam"]),
        _model("paxa-tts-flash-v2", "tts", name="Paxa TTS Flash v2", max_chars=5000, max_stream_chars=20000,
               credits_per_1k_chars=10, voices=["khanomkrok", "saku"]),
        _model("paxa-stt-lite-v1-preview", "stt", name="Paxa STT Lite", credits_per_hour=500,
               max_duration_seconds=7200, formats=["mp3", "wav", "flac", "ogg", "m4a", "aac", "webm"]),
        _model("paxa-stt-lite-realtime-v1-preview", "stt", name="Paxa STT Lite Realtime", credits_per_hour=750,
               max_session_seconds=14400,
               encodings=[{"encoding": "pcm_s16le", "sample_rates": [16000, 48000]},
                          {"encoding": "mulaw", "sample_rates": [8000]}]),
        _model("paxa-ocr-lite-v1", "ocr", name="Paxa OCR Lite", credits_per_page=6.5),
        _model("paxa-translation-lite-v1", "translation", credits_per_1k_chars=25),
    ],
    "object": "list",
    "data": [
        {"id": "paxa-tts-flash-v1", "object": "model", "created": 1785715200, "owned_by": "paxalabs"},
        {"id": "paxa-tts-flash-v2", "object": "model", "created": 1792108800, "owned_by": "paxalabs"},
        {"id": "paxa-stt-lite-v1-preview", "object": "model", "created": 1788912000, "owned_by": "paxalabs"},
        {"id": "paxa-stt-lite-realtime-v1-preview", "object": "model", "created": 1790121600, "owned_by": "paxalabs"},
    ],
}

VOICES = {"voices": [
    {"id": "khanomkrok", "name": "Khanom Krok", "gender": "m", "language": "th", "accent": None, "experimental": False,
     "emotion_tags": [], "description": "Calm, unhurried elder voice.", "model": "paxa-tts-flash-v1"},
    {"id": "somtam", "name": "Som Tam", "gender": "f", "language": "th", "accent": "isan", "experimental": False,
     "emotion_tags": [], "description": "Isan-accented voice with local warmth.", "model": "paxa-tts-flash-v1"},
    {"id": "latte", "name": "Latte", "gender": "m", "language": "en", "accent": None, "experimental": False,
     "emotion_tags": [], "description": "Polished English voice.", "model": "paxa-tts-flash-v1"},
    {"id": "kaprao", "name": "Kaprao", "gender": "m", "language": "zh", "accent": None, "experimental": True,
     "emotion_tags": ["happy", "sad"], "description": "Easygoing male voice.", "model": "paxa-tts-flash-v1"},
    {"id": "khanomkrok", "name": "Khanom Krok", "gender": "m", "language": None, "accent": None,
     "experimental": False, "emotion_tags": [], "description": "Calm, unhurried elder voice.",
     "model": "paxa-tts-flash-v2"},
    {"id": "saku", "name": "Saku", "gender": "f", "language": None, "accent": None, "experimental": False,
     "emotion_tags": [], "description": "Crisp, composed voice.", "model": "paxa-tts-flash-v2"},
]}


def _parse():
    return PaxaLabsSyncer()._parse_models(MODELS, VOICES)


def test_only_speech_products_are_kept():
    stt, tts = _parse()
    assert [m.model_id for m in stt] == ["paxa-stt-lite-v1-preview", "paxa-stt-lite-realtime-v1-preview"]
    assert [m.model_id for m in tts] == ["paxa-tts-flash-v1", "paxa-tts-flash-v2"]


def test_credit_rates_become_usd_prices():
    stt, tts = _parse()
    assert tts[0].pricing["unit"] == "character" and tts[0].pricing["price_usd"] == 0.00001   # $10 / 1M chars
    by_id = {m.model_id: m for m in stt}
    batch = by_id["paxa-stt-lite-v1-preview"].pricing
    assert (batch["unit"], batch["price_usd"]) == ("hour", 0.5)                               # $0.50 / h
    assert by_id["paxa-stt-lite-realtime-v1-preview"].pricing["price_usd"] == 0.75


def test_previews_are_beta_and_never_default():
    stt, tts = _parse()
    assert all(m.lifecycle == "beta" and not m.is_default for m in stt)
    assert [m.model_id for m in tts if m.is_default] == ["paxa-tts-flash-v2"]   # newest GA model


def test_stt_modes_formats_and_limits():
    stt, _ = _parse()
    batch, live = stt
    assert (batch.streaming, batch.max_audio_seconds, batch.meta["batch"]) == (False, 7200, True)
    assert "webm" in batch.audio_formats
    assert (live.streaming, live.audio_formats, live.sample_rates_hz) == (True, ["pcm", "mulaw"], [8000, 16000, 48000])
    assert live.meta["released_on"] == "2026-09-23"


def test_tts_languages_come_from_voices_null_means_all():
    _, tts = _parse()
    assert all(m.languages == ["en", "th", "zh"] for m in tts)
    assert tts[0].max_text_chars == 5000 and tts[0].streaming is True


def test_voices_shared_across_models_are_merged():
    voices = {v.voice_id: v for v in PaxaLabsSyncer()._parse_voices(VOICES)}
    assert len(voices) == 5
    kk = voices["khanomkrok"]
    assert kk.compatible_models == ["paxa-tts-flash-v1", "paxa-tts-flash-v2"]
    assert kk.languages == ["th", "en", "zh"] and "multilingual_native" in kk.capabilities
    assert voices["somtam"].accent == "isan" and voices["somtam"].languages == ["th"]
    assert voices["kaprao"].capabilities == ["emotion"] and voices["kaprao"].meta["emotion_tags"] == ["happy", "sad"]
    assert voices["saku"].gender == "female" and voices["saku"].compatible_models == ["paxa-tts-flash-v2"]


def test_docs_enrich_api_records_but_never_add_models():
    stt, _ = _parse()
    docs = [
        SyncModel(model_id="paxa-stt-lite-v1-preview", display_name="x", type="stt", languages=["*"],
                  capabilities=["speaker_diarization"], meta={"recommended": True}),
        SyncModel(model_id="paxa-stt-made-up", display_name="y", type="stt"),
    ]
    out = {m.model_id: m for m in _enrich(stt, docs)}
    assert "paxa-stt-made-up" not in out
    batch = out["paxa-stt-lite-v1-preview"]
    assert batch.languages == ["*"] and batch.capabilities == ["speaker_diarization"]
    assert batch.audio_formats[0] == "mp3"          # API value kept
    assert batch.meta["recommended"] is True and batch.pricing["price_usd"] == 0.5
