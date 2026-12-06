"""
AirCaps — speech-to-text (batch transcription with speaker labels, realtime STT for voice agents).

Source: docs. GET https://api.aircaps.com/v1/models is public (no key) and lists ids, type and
languages, but not access gating details, prices or features; a candidate for an API syncer later.
"""
from voicedex.sync.docs_only import DocsOnlySyncer


class AirCapsSyncer(DocsOnlySyncer):
    provider_id = "aircaps"
    stt_docs = [
        "https://aircaps.ai/docs/models.md",
        "https://aircaps.ai/docs/guides/live-1.md",
        "https://aircaps.ai/docs/guides/async-transcription.md",
        "https://aircaps.ai/pricing",
    ]
    stt_guidance = (
        "One record per speech-to-text model on the Models page (models that output a transcript). Skip "
        "speaker-identification and diarization-only models (no transcript), deployment-only models without "
        "an API id, and models in early access or enabled only on request (not callable by every account). "
        "Prices per audio hour from aircaps.ai/pricing (pay-as-you-go prepaid credits); the free hours are "
        "shared across all models."
    )
