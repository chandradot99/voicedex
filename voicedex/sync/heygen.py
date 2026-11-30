"""
HeyGen — HeyGen Voice 1 text-to-speech (its in-house model) via the developer API.

Source: docs. No public model-list endpoint.
"""
from voicedex.sync.docs_only import DocsOnlySyncer


class HeygenSyncer(DocsOnlySyncer):
    provider_id = "heygen"
    tts_docs = [
        "https://developers.heygen.com/docs/models/heygen-voice.md",
        "https://developers.heygen.com/docs/voices/heygen-voice-speech.md",
        "https://developers.heygen.com/llms.txt",
    ]
    tts_guidance = (
        'Return every HeyGen Voice model id (e.g. versions/turbo variants) callable on /v3/models/audio/tts. Exclude avatar/video models and any free variant whose free period has ended. Pricing only if published publicly (the rate card is behind sign-in).'
    )
