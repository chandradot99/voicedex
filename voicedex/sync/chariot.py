"""
Chariot AI — text-to-speech and realtime speech-to-text for English and Indian languages.

Source: docs. GET /v1/voices needs an API key; there is no public model-list endpoint.
"""
from voicedex.sync.docs_only import DocsOnlySyncer

_PRICING = (
    "Usage is metered in credits bought through monthly INR plans (no pay-as-you-go): per-unit prices are "
    "derived exactly from each plan's price and credit grant, in INR (currency INR + price, never converted), "
    "with the entry paid plan as the headline price and the other plans as variants."
)


class ChariotSyncer(DocsOnlySyncer):
    provider_id = "chariot"
    tts_docs = [
        "https://docs.chariot.in/guides/models.md",
        "https://docs.chariot.in/guides/text-to-speech/overview.md",
        "https://docs.chariot.in/guides/resources/credits.md",
        "https://chariot.in/text-to-speech/",
    ]
    tts_guidance = (
        "One record per text-to-speech model_type in the Models guide; the model used when model_type is "
        "omitted is the default. Languages per model only where the vendor lists them for that model "
        "(launch posts on chariot.in/news). " + _PRICING
    )
    stt_docs = [
        "https://docs.chariot.in/guides/models.md",
        "https://docs.chariot.in/guides/speech-to-text/modes-and-languages.md",
        "https://docs.chariot.in/guides/speech-to-text/audio-formats.md",
        "https://docs.chariot.in/guides/resources/credits.md",
        "https://chariot.in/speech-to-text/",
    ]
    stt_guidance = (
        "One record per speech-to-text model_type in the Models guide, with the language codes from the "
        "languages page and the streaming audio formats. " + _PRICING
    )
