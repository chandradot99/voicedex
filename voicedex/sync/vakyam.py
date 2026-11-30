"""
Vakyam AI — Indian-language text-to-speech (Raaga).

Source: docs. No public model-list endpoint.
"""
from voicedex.sync.docs_only import DocsOnlySyncer


class VakyamSyncer(DocsOnlySyncer):
    provider_id = "vakyam"
    tts_docs = [
        "https://docs.vakyam.ai",
        "https://docs.vakyam.ai/concepts/voices-and-languages",
        "https://vakyam.ai/pricing",
    ]
    tts_guidance = (
        'Return every TTS model id. Price in INR as published (currency + price), with the free monthly characters as free_quota.'
    )
    voices_docs = ["https://docs.vakyam.ai/concepts/voices-and-languages"]
    voices_guidance = 'Return every public preset voice with gender and the languages it speaks; never custom vc_ voices.'
