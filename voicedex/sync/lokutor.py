"""
Lokutor — its own speech-to-text (Conv) and text-to-speech (Versa) models.

Source: docs. No public model-list endpoint.
"""
from voicedex.sync.docs_only import DocsOnlySyncer


class LokutorSyncer(DocsOnlySyncer):
    provider_id = "lokutor"
    voices_docs = ["https://docs.lokutor.com/voices-languages-models"]
    voices_guidance = "Stock voice slots documented for Versa (id, name, gender); compatible_models from the docs."
    stt_docs = [
        "https://docs.lokutor.com",
        "https://lokutor.com/pricing/",
        "https://api.lokutor.com/v1/pricing",
    ]
    stt_guidance = (
        "Return every speech model id the API accepts. Prices only from Lokutor's own pricing page or its public rate card."
    )
    tts_docs = [
        "https://docs.lokutor.com",
        "https://lokutor.com/pricing/",
        "https://api.lokutor.com/v1/pricing",
    ]
    tts_guidance = (
        "Return every speech model id the API accepts. Prices only from Lokutor's own pricing page or its public rate card."
    )
