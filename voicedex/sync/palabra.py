"""
Palabra — realtime speech translation (speech-to-speech), plus speech-to-text and text-to-speech.

Source: docs. No public model-list endpoint.
"""
from voicedex.sync.docs_only import DocsOnlySyncer


class PalabraSyncer(DocsOnlySyncer):
    provider_id = "palabra"
    stt_docs = [
        "https://platform.palabra.ai/docs",
        "https://platform.palabra.ai/docs/speech-to-text/realtime-stt",
        "https://www.palabra.ai/pricing",
    ]
    stt_guidance = (
        "Palabra's docs name products rather than model ids: one record per product the API exposes (realtime speech translation for sts, realtime STT, realtime TTS), using the name the docs use as the id. Price per minute / per 1k characters only as published on palabra.ai/pricing."
    )
    tts_docs = [
        "https://platform.palabra.ai/docs",
        "https://platform.palabra.ai/docs/text-to-speech/realtime-tts",
        "https://www.palabra.ai/pricing",
    ]
    tts_guidance = (
        "Palabra's docs name products rather than model ids: one record per product the API exposes (realtime speech translation for sts, realtime STT, realtime TTS), using the name the docs use as the id. Price per minute / per 1k characters only as published on palabra.ai/pricing."
    )
    sts_docs = [
        "https://platform.palabra.ai/docs",
        "https://www.palabra.ai/pricing",
    ]
    sts_guidance = (
        "Palabra's docs name products rather than model ids: one record per product the API exposes (realtime speech translation for sts, realtime STT, realtime TTS), using the name the docs use as the id. Price per minute / per 1k characters only as published on palabra.ai/pricing."
    )
