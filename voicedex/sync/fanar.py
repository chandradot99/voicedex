"""
Fanar (QCRI / Hamad Bin Khalifa University, Qatar) — Arabic-first speech-to-text and text-to-speech.

Source: docs. GET /v1/models needs an API key (access by request form), so models come from the public
OpenAPI spec (the `model` enums of /v1/audio/*) and the models page, which gives each model's release and
status. Voices come from the voice table in the spec. No published pricing.
"""
from voicedex.sync.docs_only import DocsOnlySyncer

_SPEC = "https://api.fanar.qa/openapi.json"
_MODELS = "https://fanar.qa/en/models"


class FanarSyncer(DocsOnlySyncer):
    provider_id = "fanar"
    stt_docs = [_SPEC, "https://api.fanar.qa/docs", _MODELS]
    stt_guidance = (
        "One record per speech-to-text model in the transcription endpoints' `model` enums. The models page gives "
        "each model's release month and status: a model marked deprecated there has no shutdown date, so leave "
        "it out. Diarization-only models (no transcript) are not speech-to-text."
    )
    tts_docs = [_SPEC, "https://api.fanar.qa/docs", _MODELS]
    tts_guidance = (
        "One record per text-to-speech model in the speech endpoint's `model` enum, including special-purpose "
        "models (e.g. recitation). Leave out models the models page marks deprecated (no shutdown date)."
    )
    voices_docs = [_SPEC]
    voices_guidance = (
        "Built-in voices from the voice table in the speech endpoint's `voice` description: name as voice_id, "
        "gender, language, accent, emotion support, sample link as preview_url."
    )
