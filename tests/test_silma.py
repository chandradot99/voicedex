"""SILMA model-list parsing against a recorded payload (tests/fixtures/silma_models.json, 2026-11-30)."""
import json
from datetime import date
from pathlib import Path

from voicedex.sync.silma import _languages, parse

PAYLOAD = json.loads((Path(__file__).parent / "fixtures" / "silma_models.json").read_text())


def test_models_prices_and_limits():
    models, _ = parse(PAYLOAD, date(2026, 11, 30))
    by_id = {m.model_id: m for m in models}
    assert set(by_id) == {"silma-tts-v2-english", "silma-tts-v2-msa", "silma-tts-v2-ksa"}
    m = by_id["silma-tts-v2-ksa"]
    assert m.languages == ["ar-SA"] and m.streaming and m.max_text_chars == 1000
    assert m.pricing["price_usd"] == 0.00002 and m.pricing["unit"] == "character"
    assert by_id["silma-tts-v2-msa"].languages == ["ar"] and by_id["silma-tts-v2-english"].languages == ["en"]


def test_voices_shared_across_models():
    _, voices = parse(PAYLOAD, date(2026, 11, 30))
    by_id = {v.voice_id: v for v in voices}
    assert sorted(by_id["layla"].compatible_models) == ["silma-tts-v2-ksa", "silma-tts-v2-msa"]
    assert by_id["layla"].languages == ["ar", "ar-SA"] and by_id["emma"].languages == ["en"]
    assert all(v.gender is None for v in voices)       # the API doesn't say; never guessed from names


def test_unknown_language_stays_empty():
    assert _languages("SILMA TTS v3 French") == []
    assert _languages("Saudi-dialect Arabic text-to-speech") == ["ar-SA"]
