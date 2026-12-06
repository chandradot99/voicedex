"""
HUMAIN Voice (Saudi Arabia) — Arabic-first speech-to-text and text-to-speech.

Source: docs. The ASR model keys and the TTS model are documented on the models page; the voice list is
a Socket.IO event (`tts_voice_list`) behind an API key, with ids that differ per environment, so voices
come from the documented roster. Prices are published in SAR on voice.humain.com (credit-priced, per plan).
The hosted Voice Agent (beta) takes no model id, so it is not listed as a model.
"""
from voicedex.sync.docs_only import DocsOnlySyncer

_MODELS = "https://docs.voice.humain.com/en/models"
_PRICING = "https://voice.humain.com/#pricing"


class HumainSyncer(DocsOnlySyncer):
    provider_id = "humain"
    stt_docs = [
        _MODELS,
        "https://docs.voice.humain.com/en/concepts",
        "https://docs.voice.humain.com/en/api-guides/batch-rest",
        "https://docs.voice.humain.com/en/api-guides/errors-and-rate-limits",
        _PRICING,
    ]
    stt_guidance = (
        "One record per ASR model key in the models page's speech-to-text table (the exact key string), with its "
        "languages, batch/fast support and status as the table states them; the key that 'follows the latest "
        "release' is an alias of the pinned key it currently points to. Realtime transcription takes no model key, "
        "so it is not a record. Prices in SAR as published on voice.humain.com (no-plan rate as `price`, plan "
        "rates as variants); never converted."
    )
    tts_docs = [
        _MODELS,
        "https://docs.voice.humain.com/en/api-guides/http-tts-openai",
        "https://docs.voice.humain.com/en/recipes/emotion-and-style",
        "https://docs.voice.humain.com/en/api-guides/errors-and-rate-limits",
        _PRICING,
    ]
    tts_guidance = (
        "One record per text-to-speech model the docs name. Output formats and sample rates per route, the "
        "per-request character limit, emotion/style tags and voice references as capabilities. Prices in SAR as "
        "published on voice.humain.com (no-plan rate as `price`, plan rates as variants); never converted."
    )
    voices_docs = [_MODELS, "https://docs.voice.humain.com/en/recipes/emotion-and-style"]
    voices_guidance = (
        "Voices in the models page's roster table. Voice ids are per-environment UUIDs the docs don't publish, so "
        "use the documented label as voice_id and say so in meta. Languages as documented; the dialect as accent."
    )
