"""
deepslate — end-to-end speech-to-speech model (Opal) for realtime voice agents, hosted in the EU.

Source: docs. No public model-list endpoint (the REST API is authenticated and manages assistants/agents).
"""
from voicedex.sync.docs_only import DocsOnlySyncer


class DeepslateSyncer(DocsOnlySyncer):
    provider_id = "deepslate"
    sts_docs = [
        "https://docs.deepslate.eu/opal.md",
        "https://docs.deepslate.eu/api-reference/realtime.md",
        "https://docs.deepslate.eu/websocket.md",
        "https://deepslate.eu/",
    ]
    sts_guidance = (
        "Extract the Opal speech-to-speech models from the 'Available Models' table on the Opal page: one record "
        "per model id that table lists, the platform default as is_default. Include only models any self-serve "
        "account can call; a model that must be enabled per organization on request is not callable by everyone "
        "and is left out. Pricing comes from the pricing section/FAQ on deepslate.eu, published in EUR "
        "(currency EUR + price, never converted); a limited-time release offer open to every new sign-up is the "
        "current price (say 'promo' and the regular price in notes)."
    )
