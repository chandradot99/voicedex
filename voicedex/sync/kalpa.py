"""
Kalpa Labs — its own pretrained text-to-speech models.

Source: docs. No public model-list endpoint.
"""
from voicedex.sync.docs_only import DocsOnlySyncer


class KalpaSyncer(DocsOnlySyncer):
    provider_id = "kalpa"
    tts_docs = [
        "https://docs.kalpalabs.ai/text-to-speech",
        "https://kalpalabs.ai",
    ]
    tts_guidance = (
        'Return every TTS model id the API accepts. No public per-unit price: leave pricing out (trial minutes go in meta).'
    )
