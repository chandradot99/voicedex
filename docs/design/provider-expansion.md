# Provider expansion plan

Researched 2026-11-18. Five parallel web-research passes covered: US/CA/EU plus on-device; China, Taiwan, Japan and Korea; South and Southeast Asia;
MENA, Africa, LatAm and CIS; open weights plus inference hosts. Today the catalog has 36 live and 7 retired providers.
**Goal:** about 95 providers covering the biggest, the smallest and the regional, without lowering the data bar.

> Facts marked **(verify)** came from aggregators or search snippets, not the vendor's own page. Re-check them during
> extraction. Never write a price that can't be traced to a vendor page (CLAUDE.md: "Never guess numbers").

## 1. Inclusion policy

A provider gets an entry if it **owns its speech models** (STT, TTS or STS) and exposes them through an API or SDK a developer can obtain.

| Tier | Bar | Catalog treatment |
|---|---|---|
| Self-serve | Sign up, get a key, pay per unit or by credit | Normal entry |
| Enterprise | Public API docs, sales-led access or pricing | Entry with `access: enterprise`; models without pricing are fine |
| Regional registration | Needs a local ID, entity or phone (CN real-name, RU entity, India Bhashini integrator) | Entry with `access: regional`; usually docs-synced |
| Open weights | Weights on HF/GitHub with an exact licence from an identifiable publisher, **plus** one of: ≥250k downloads in HF's 30-day window on one repo, ≥1M all-time downloads, ≥1k likes, GitHub ≥10k stars with a push in the last 12 months, top-10 on Open ASR Leaderboard or a TTS Arena, or served per-unit by ≥2 hosts | Org entry whose models carry `open_weights`; re-check quarterly |
| Retired | Shut down, or stopped selling to new customers | `status: deprecated` record, never deleted |

**Excluded:** consumer apps with no API; orchestrators and resellers (Vapi, Retell, Twilio, Vonage, AudioStack,
Uberduck, CoRover, contact-centre suites); inference hosts as providers (they get a separate "hosted by" dimension, §6).

**Edge-case rules (decided 2026-11-18, gap pass):**
- *Downloads window:* HF's `downloads` field is a rolling 30-day count; the all-time floor (≥1M) admits durable
  workhorses (MeloTTS, Parler-TTS). The per-repo bar inside the HF syncer stays lower (20k/30d or 200 likes) — the
  org bar decides *whether* an org is listed, the repo bar *which* of its repos.
- *Diarization-only* publishers (pyannote) are excluded until the schema has a speech-analysis model type;
  `speaker_diarization` is an STT capability, not a model.
- *Distillations/fine-tunes:* a distillation from the original lab is a separate model with `family` pointing at
  the parent; third-party fine-tunes only when they fill a language no native vendor covers.
- *Multimodal LLMs:* admitted only when the model card leads with speech in/out (LFM-Audio yes, Gemma no).
- *Revenue-capped licences* (Liquid `lfm1.0`): `commercial_use = null` with the cap in `meta.license_terms`.
- *CPaaS-owned models* (Telnyx Ultra): admitted only once the vendor documents the model as its own; its resold
  engines stay excluded.
- *Anonymous accounts* with anomalous download/like ratios (VieNeu-TTS, sanoTTS) don't qualify on downloads.
- *"Unreachable" is a tooling failure, not a vendor status:* retry with `curl -A "Mozilla/5.0"` before
  watchlisting (Baidu was mis-filed this way).

## 2. Schema and pipeline prerequisites (do first, small)

1. **`provider.access`**: `self_serve | enterprise | regional`, an editorial field. It shows on the provider page and can be used as a filter.
2. **`open_weights.commercial_use: bool`**: licences like OpenMDW, CPML, CC-BY-NC and the "research" licences are
   opaque to readers, and this is the first thing people filter on.
3. **Retired seller ≠ dead weights.** Hume (TADA) and Resemble (Chatterbox, 2.5M downloads) are retired as API sellers,
   but their open weights are alive. Allow active `open_weights` models under a `status: deprecated` provider. The sync
   skip stays; these models come from a small open-weights syncer.
4. **Region-dependent prices** (Alibaba Beijing vs Singapore, Tencent CN vs intl): use pricing `variants` keyed by region.
   No new field.
5. **Credit pricing** (Munsit, iApp, Gradium): record the published credit rate in `pricing.notes` or `meta`. Fill
   `price`/`price_usd` only when the vendor publishes a per-unit money price; never derive one from plan maths.
6. **An open-weights syncer** reading the Hugging Face API (`/api/models?author=…`) for downloads, likes, licence and the
   `pipeline_tag`. This is a real API, so no docs pass is needed.

## 3. Wave 0: gaps in providers we already list (highest value per hour)

| Provider | Missing | Source |
|---|---|---|
| google-cloud | **sts** `gemini-3.8-live`, `gemini-3.8-live-extended-thinking` (2026-09-15); `gemini-live-2.5-flash-native-audio` (eol **2026-12-13**: include it with `eol_date`, it drops out after that date); **stt** `gemini-3.5-transcribe-live` | blog.google Gemini audio post; Vertex Live API docs |
| deepgram | `flux-general-en`, `flux-general-multi` (conversational STT; prices **verify**) | deepgram.com/pricing |
| azure | stt MAI-Transcribe-2 (promo $0.10/h until 2026-12-31), MAI-Transcribe-2-Streaming (preview), MAI-Transcribe-1.5; **sts** Voice Live (Pro/Standard/Lite, per 1M tokens) | microsoft.ai/news/mai-transcribe-2 |
| **amazon-nova** (new id; Polly and Transcribe are separate ids) | sts `amazon.nova-2-sonic-v1:0` (EOL ≥ 2026-12-02 **verify**), Nova 2.5 Sonic (GA 2026-10-05); check that Nova Sonic v1 is gone | Bedrock model cards |
| inworld | **Ultravox** sts (acquired 2026-09-30; $0.05/min; signup open). Add it as an Inworld sts model and record the acquisition in the description | ultravox.ai/pricing |
| amazon-polly | Still unsynced (blocked on the AWS account) | backlog |
| alibaba | Mainland-only models (cosyvoice-v3.5-plus/flash, Beijing) as region variants in CNY | help.aliyun.com (**verify**) |
| rime | Check whether "Arcana" (Sinhala, with Dialog Axiata, 2026-05) appears in the sync | dialog.lk |

Already covered, no action: Groq serves Orpheus (en and ar-SA), and Gradium is the commercial arm of Kyutai.

## 4. New providers, by wave

Columns: **sync** is the expected source (api = list endpoint found, docs = docs extraction) · **ccy** is the published pricing currency (— = none published).

### Wave 1: major clouds and labs (global plus regional heavyweights)

| id | Name | HQ | Types | Access | sync | ccy | Notes |
|---|---|---|---|---|---|---|---|
| nvidia | NVIDIA (Riva/NIM, build.nvidia.com) | US | stt, tts | self_serve trial / enterprise | docs + HF | — | Nemotron 3.5 Transcribe (#1 Open ASR), Parakeet v2/v3, Canary, Magpie TTS; also open weights |
| tencent | Tencent Cloud ASR/TTS | CN | stt, tts | self_serve (intl) | docs | USD + CNY | intl standard TTS $0.125, premium $0.185 per 10k chars; CN LLM TTS ¥2.5/万字符 |
| iflytek | iFLYTEK Open Platform (global.xfyun.cn) | CN | stt, tts | self_serve (global) | docs | USD | Priced per **request** ($1.40/1k calls) |
| volcengine | Volcengine Doubao Speech | CN | stt, tts, sts | regional (CN real-name) | docs | CNY | Separate catalog from BytePlus; TTS 2.0 ¥3/万字符, ASR 2.0 ¥1/h, realtime per token |
| naver-clova | Naver Cloud CLOVA Speech/Voice | KR | stt, tts | self_serve | docs | KRW (**verify**) | Korea's main cloud speech stack; English docs |
| yandex | Yandex SpeechKit | RU | stt, tts, sts | self_serve (USD via Serbia/Dubai entities) | docs | USD | STT ~$0.0053/min, TTS v1 $11/1M chars; ru, kk, uz. Note the sanctions/compliance context in the description |
| zhipu | Zhipu / Z.ai | CN | stt, tts, sts? | self_serve (Z.ai intl) | docs | USD | GLM-ASR-2512 $0.03/1M tokens; GLM-TTS; GLM-Realtime (**verify**) |
| xiaomi | Xiaomi MiMo | CN | stt, tts | self_serve | docs | USD + CNY | ASR $0.074/h; TTS free for now (clone and design variants) |
| cohere | Cohere Transcribe | CA | stt | self_serve? | docs + HF | (**verify**) | cohere-transcribe-03-2026, Apache-2.0; check that it is on the paid API |

### Wave 2: self-serve independents with prices (US/EU, plus on-device)

| id | Name | HQ | Types | sync | Pricing / note |
|---|---|---|---|---|---|
| bosonai | Boson AI (Higgs) | US | tts, sts, stt | docs | Free preview; Higgs TTS 3, Higgs Realtime |
| phonic | Phonic | US | sts | docs | ~$0.07/min (**verify**) |
| bland | Bland Speech (BTTS v3) | US | tts | api (List Voices) | Per character, rate unpublished |
| zoom | Zoom AI Services: Scribe | US | stt | docs | Batch $0.15/h, Fast $0.20/h |
| modulate | Modulate | US | stt | docs | Published hourly rates; figures look implausibly low (**verify**) |
| voicegain | Voicegain | US | stt | docs | $0.0002/s, 6 s minimum |
| picovoice | Picovoice (Leopard, Cheetah, Orca) | CA | stt, tts (on-device) | docs | Licence pricing, not per-unit; `interfaces` = on-device (add the term) |
| kugelaudio | KugelAudio | DE | tts | docs | EUR per minute, sources conflict (**verify**) |
| vatis | Vatis Tech | RO | stt | docs | €0.22/h async (**verify**: the ES page says €0.17) |
| shunya | Shunya Labs (Zero STT) | IN/US | stt | docs | $0.0039–0.0050/min, 200+ languages |
| zyphra | Zyphra (Zonos) | US | tts | docs + HF | API plus Apache-2.0 ZONOS3 weights |

### Wave 3: regional language specialists (the coverage moat)

| id | Name | Region | Types | sync | ccy | Languages added |
|---|---|---|---|---|---|---|
| gnani | Gnani.ai (Vachana) | IN | stt, tts | docs | — | 10 Indic; enterprise pricing |
| upliftai | Uplift AI (Orator, Scribe) | PK | tts, stt | docs | — | **Urdu**, Punjabi, Balochi |
| navana | Navana.ai (Bodhi) | IN | tts (stt invite-only) | docs | INR (₹12/10k chars) | 9 Indic |
| dubverse | Dubverse | IN | tts | docs | USD + INR | Indic |
| reverie | Reverie (RevUp) | IN | stt, tts | docs | — | 11–12 Indic + **Nepali** |
| bhashini | Bhashini (MeitY) | IN govt | stt, tts | **api** (pipeline search) | — | 22 scheduled languages; PoC-only terms → `access: regional` |
| fptai | FPT.AI | VN | tts, stt | docs | VND packs | **Vietnamese** |
| iapp | iApp Technology (Chinda) | TH | stt, tts | docs | THB credits | **Thai** |
| botnoi | Botnoi Voice | TH | tts | docs | (**verify**) | Thai, 525 voices |
| munsit | Munsit (CNTXT) | AE | stt, tts | **api** (`/api/v1/voices`, models API) | USD credits | **Arabic, 25+ dialects** |
| spitch | Spitch | NG | stt, tts | docs / SDK | — | **Yoruba, Hausa, Igbo, Amharic** |
| sunbird | Sunbird AI | UG | stt, tts | docs | — | **51 African languages** (STT) |
| lelapa | Lelapa AI (Vulavula) | ZA | stt | docs | USD per **request** | isiZulu, Sesotho, Afrikaans |
| aisha | Aisha AI | UZ | tts, stt | docs | — | **Uzbek** |
| amivoice | AmiVoice (Advanced Media) | JP | stt | docs | JPY (**verify**) | Japan's leading STT |
| coefont | CoeFont | JP | tts | **api** (`GET /coefonts/pro`) | JPY | Japanese |
| rtzr | ReturnZero (RTZR) | KR | stt | docs | KRW (₩1,000/h) | Korean |

### Wave 4: enterprise-flagged (public docs, sales-led)

Deepdub (US/IL tts), aiOla Jargonic (US/IL stt), Intron Sahara (NG stt, 57 languages), Sestek Knovvu (TR stt/tts, the only
Turkish model owner found), CPqD (BR pt-BR stt/tts, the only LatAm model owner found), Intella (EG/KSA Arabic stt), Huawei Cloud
SIS (CN), ReadSpeaker (SE/NL tts), Acapela (BE tts), CereProc (UK tts), Phonexia (CZ stt), Vocapia (FR stt), Tilde (LV, Baltic
stt/tts), Verbio (ES), Respeecher (US/UA voice conversion), Khaya AI (GH, Twi/Ewe/Ga).

### Wave 5: open-weights orgs (after the prerequisites in §2)

New orgs: **hexgrad** (Kokoro, 13M downloads), **kyutai** (Moshi, STT, TTS, pocket-tts; CC-BY-4.0), **openbmb** (VoxCPM2),
**k2-fsa** (OmniVoice, 600+ languages, non-commercial), **ai4bharat** (IndicConformer, Indic Parler-TTS, IndicF5),
**canopylabs** (Orpheus), **sesame** (CSM-1B), **microsoft** (VibeVoice-ASR/TTS, Phi-4-multimodal; a separate org entry, because Azure is a product
and VibeVoice isn't sold there), **liquidai** (LFM3-Audio), **swivid** (F5-TTS, non-commercial).
Attach `open_weights` to existing providers: openai (Whisper), alibaba (Qwen3-ASR/TTS, CosyVoice, SenseVoice), mistral
(Voxtral STT Apache-2.0; Voxtral TTS CC-BY-NC), fishaudio (s2-pro, research licence), meta (omniASR, Seamless, MMS),
ibm (Granite Speech 5.0, #3 Open ASR), stepfun (Step-Audio 2), gradium (phonon), neuphonic (NeuTTS Air).
Done 2026-11-30 via `ProviderSyncer.open_weights_authors`: alibaba (Qwen3-ASR/TTS), ibm (Granite Speech), meta
(Seamless, MMS-1B; omniASR's weights are served from Meta's servers, so HF shows 0 downloads and it doesn't clear the
repo bar).
Retired orgs with live weights: coqui (XTTS-v2, CPML), resemble (Chatterbox), humeai (TADA).

### Retired records to add

| id | Name | retired_on | Evidence |
|---|---|---|---|
| sber-salutespeech | Sber SaluteSpeech | 2026-07-15 | developers.sber.ru tariff pages: sales of new packages stopped |
| nijivoice | Nijivoice (JP) | 2026-02-04 | Service and API shut down (**verify** the source page) |
| replica | Replica Studios (AU) | 2025-06-30 | Shut down |
| symbl | Symbl.ai | — (acquired by Invoca 2025-05-28; decommission date unknown) | Developer platform gone |

## 5. Watchlist (re-check next quarter; not enough evidence yet)

Last discovery pass: 2026-12-06 (`/catalog-refresh discover` updates this line).

Viettel AI (API docs browser-only, prices on request), Lahajati (docs 404), Ramsa (AED), Narakeet (are the voices its own?), Argmax
WhisperKit, Fireworks streaming ASR, Soniqo, Sanas, Krisp translation, T-Bank VoiceKit, Muxlisa (UZ), AyaSpeech (GH),
NKENNEAi (Swahili), Devnagri, ConvoZen, GigaTech (BD), DeepBrain AI, Speechtext.ai, Lingvanex, NeuralSpace.
Round 2 (2026-11-18): Hams.ai (TTS serves SWivid's Habibi-TTS; STT ownership not shown), VK Cloud Voice (API docs now
console-only), GreenNode/VNG (no current speech product; API host 503), Kling TTS, Kits.ai (request-a-key beta), Voci
(per-customer models), Verbit (caption jobs), SenseTime, maum.ai, Selvas, Toshiba RECAIUS, Yating, Mihup, Wittify, Gowajee
(no public docs). Papla, Koemotion, DataBaker: domains no longer resolve. Prosa.ai: acquired by GLAIR and closing (removed).
Added 2026-11-18: Kakao Kanana-o (closed beta ended 2026-05-27; no key path), SoundHound/Houndify (docs and pricing
behind login), HUMAIN (SA; Arabic ASR/TTS, no developer docs), Hasab AI (ET; apps only), Wispr (Canto, no API), AppTek
and Cerence (enterprise, no public docs), MTS AI Audiogram (quote only), ETRI (KR govt ASR API), Klang (SE), Yoob
(unidentified AA-listed STT), Telnyx Ultra (only if documented as in-house), pyannote (diarization; needs a model type),
Moonshot Kimi-Audio (below the bar), 2Noise ChatTTS (repos untagged — HF syncer can't see them), Typhoon (SCB 10X,
Thai; below the bar), ivrit.ai (Hebrew; Whisper fine-tunes, below the bar), Mesolitica (Malay; no licence tags),
ISSAI (Kazakh), Edge0 Audio8 / higurashi-ai Haru-4B (trending near-misses).
Added 2026-11-20: Microsoft MAI Realtime 1 (azure sts; announced 2026-11-17, Foundry limited-access preview, no API
model id, not billed until public preview; $0.01/min + reasoning $1/$5 per 1M tokens). Add when it has a model id.
Added 2026-11-30 (targeted pass over names from LiveKit/Pipecat/Vapi integration lists and leaderboards): Nabrah (SA;
Arabic STT/TTS with LiveKit plugin, but model ownership only claimed in a third-party article, not on its own site),
Piper (OHF; rhasspy/piper 11.3k stars but archived 2025-08, successor piper1-gpl 6.5k stars — re-check when the
successor clears 10k), China Telecom AI (on Artificial Analysis STT; not yet vetted), Lokutor live translation (STS,
$0.055/min; add as a Lokutor sts model in a docs pass).
Excluded 2026-11-30: ThunderPhone (orchestrator over third-party engines + margin), Sprag (hosts Qwen3-Omni/ASR/TTS;
§6 candidate), Otter (meeting app; no speech API), Talkscriber (pivoted to an insurance co-pilot; no key path).
Added 2026-12-06: Youdao 有道智云 (CN; own TTS/ASR with public docs and CNY prices, but docs are partly login-rendered —
next pass), VNPT SmartVoice (VN; VND prices, docs are a JS app — needs a browser pass), Vosk / Alpha Cephei (STT; 15.3k
stars, weights hosted on alphacephei.com, not HF — needs a custom syncer), Amphion (MaskGCT/Vevo; 10.4k stars but a
toolkit, MaskGCT cc-by-nc), ESPnet and SpeechBrain (toolkits at the 10k-star line; policy call: toolkit ≠ model
publisher), Salesforce SOV-Transcribe-1 / SOV-Omni-1-Mini (below the bar), Neuphonic NeuTTS Air (915 likes; attach as
neuphonic open weights at 1k), StepFun Step-Audio-2-mini and Tencent AuK (below the bar), inclusionAI Ming TTS, Mobvoi
(CN-only, browser docs), Fano Labs, Revolab, MERaLiON (gated), Hakim AI (ownership unclear), BharatGen (non-commercial,
API waitlist), Cybernet AI, HeyBreez, Voqal (no API yet), nineninesix gepard (196k/30d, near the bar), DeepL translated
speech (Aure v2, no model id), Amazon Transcribe Turbo (preview, no model id), Kotoba (ElevenLabs deal not closed).
Excluded 2026-12-06: Voiser (no developer API), Vozy (platform), Simplismart (host), Telnyx resale of Fish Audio,
Sakura AI Engine (hosts VOICEVOX), Zalo AI (no docs), Weverse Brain (B2B), Fairy Devices mimi (no docs/prices), Spark-TTS
(no push in 12 months), anomalous-download repos (ai-coustics, Replica-Harf, uzbek-stt, kokoro tuner), CrisperWhisper.
Left the watchlist: Baidu, Krutrim, Vbee, Aivis (added); Kotoba (being acquired by ElevenLabs, announced 2026-11-17);
HUMAIN and higurashi (added 2026-12-06).
**Coverage holes with no viable vendor found:** Nepal (Reverie covers ne), Indonesia (Prosa only), Persian (Iran is
sanctioned; no API), Burmese, Khmer, Sinhala, LatAm independents. Filled 2026-11: Philippines (Proto), Mongolia (Chimege).

## 6. Later: "hosted by" dimension

Inference hosts serve both open weights **and resold closed models** (Together → Cartesia, Cloudflare → Deepgram, fal/Replicate
→ ElevenLabs, MiniMax, Gemini, Inworld). Model it as `hosted_by[] {host, model_ref, pricing}` keyed by HF repo id or provider
model id. Feeds, in order: **DeepInfra** (`GET api.deepinfra.com/models/list`, public, with per-char and per-second prices),
**fal** (`/v1/models/pricing`, needs a key), **Together** (`/v1/models`), then Cloudflare, Groq and SiliconFlow from docs.

## 7. Execution notes

- Each provider follows CLAUDE.md "Adding a provider": syncer, registry, `--write`, editorial fields, validate, and a parsing test.
  Docs-based ones reuse `DocsOnlySyncer` (one small file each). Seed URLs are listed in the research tables above.
- **API keys and sign-ups are the user's call** (accounts, KYC, CN real-name). Without a key, sync docs-only and add the
  API path when a key arrives. Volcengine and CN-side Tencent/Baidu probably stay docs-only.
- Batch by wave, one commit per provider so each `git diff data/<id>` is reviewable.
- Expected end state: ~36 → ~95 providers, with Arabic dialects, Urdu, Vietnamese, Thai, Uzbek, Yoruba/Hausa/Igbo, Luganda and Japanese/Korean
  specialists covered by native vendors, not only by hyperscalers.

## Status — 2026-11-18 (branch `providers/expansion`)

Done: §2 prerequisites (access, headquarters, commercial_use, retired-with-weights, HF open-weights syncer,
apply_editorial); Wave 0 (Google Gemini Live + 3.5 Transcribe, Deepgram Flux, Azure MAI-Transcribe + Voice Live,
Amazon Nova Sonic, Inworld/Ultravox); Waves 1–3 complete; Wave 4: Deepdub, Intron, Sestek, Huawei Cloud, Khaya,
ReadSpeaker, Acapela, CereProc, Respeecher, Phonexia; Wave 5: 10 open-weights orgs + weights of Resemble/Hume/Coqui;
retired records: Sber SaluteSpeech, Nijivoice, Replica, Symbl, Dubverse, Verbio. Editorial fields filled for every
live provider. Catalog: 92 live + 13 retired providers, 684 active models, 14,766 voices.

Dropped after verification (moved to watchlist): Vocapia (API docs behind a request form), Tilde (system ids need a
key: `GET /asr/systems`, `/tts/systems` — add an API syncer once a key exists), CPqD (docs return 401; on-prem only),
Intella (no public docs), aiOla (Jargonic API waitlist-only; console domain gone).

Upgrade candidates (public keyless list endpoints found during extraction): Bland `GET api.bland.ai/v2/models`,
Zyphra `GET api.zyphracloud.com/api/v1/models` (with prices), Sestek `GET <region>/v1/speech/dictation/models`.
Key-gated voice lists that would add voices: CoeFont, KugelAudio, Munsit, Zyphra, Respeecher, Bhashini pipelines.

## Status — 2026-11-18, gap pass (branch `providers/gaps-2026-11`)

Five research passes (US/EU/cloud, East Asia, emerging regions, HF open weights, 2025–26 news) against the catalog.
Added (docs): DeepL Voice, Baidu, Liquid AI, AISpeech, Oracle OCI Speech, Proto, Aivis (+77 voices from its keyless
search API), Reson8, Krutrim, Humelo, Aqua Voice, Unisound, Chimege, Vbee, AITalk, BreezeBlue. Open-weights orgs:
OpenMOSS, KittenML, Nari Labs, MyShell, IndexTTS, RVC-Boss, Suno, Parler-TTS, Maya Research; weights attached to
retired Sber (GigaAM) and Supertone (Supertonic). Fixes: Google Gemini 3.8 TTS (+ 3.1 preview eol 2026-12-18),
ElevenLabs Eleven Realtime STS, Resemble description. Catalog: 117 live + 13 retired providers, 775 active models,
15,380 voices.

Follow-ups: KittenML (Stellon Labs) and Maya Research sell hosted APIs — upgrade from HF-only to mixed syncers;
Vbee and Humelo document STT APIs not yet extracted; Krutrim's speech-to-speech translation endpoint (sts);
DeepL "translated speech" output (sts) when out of beta; Oracle Whisper Large V3 Turbo once its enum is documented;
Amazon Polly still needs an AWS key.

Follow-up pass (branch `providers/gaps-followups`): round-2 research added Voice.ai, Voxist (STT only — its TTS serves
Kyutai/OmniVoice), Daglo (ActionPower), SK Telecom A.X TTS, T-Bank VoiceKit (+ T-one weights), Sarj.ai, AI for Thai
(NECTEC); 2Noise (ChatTTS, via per-org `extra_pipelines`); hosted-API models for KittenML and Maya Research (HF syncer
now takes docs sections); Krutrim speech-to-speech translation. Vbee/Humelo STT not added (no evidence of own engine).
Catalog: 125 live + 13 retired providers, 811 active models, 15,380 voices.

## Status — 2026-11-30, targeted pass (branch `discover/2026-11-30`)

Added 7 providers: palabra (GB; realtime speech translation, STT, TTS), lokutor (ES; STT, TTS), vakyam (IN; Indian-
language TTS, INR), kalpa (US; TTS, enterprise), heygen (US; HeyGen Voice 1 TTS), silma (Arabic/English TTS; API
syncer on its public model list), moonshine (US; open-weights on-device STT). Open weights attached to alibaba, ibm
and meta. Watchlist and exclusions updated in §5.

## Status — 2026-12-06, full pass (branch `refresh/2026-12-06`)

Four segments (US/EU + clouds, East/SE Asia, India/MENA/Africa/LatAm/CIS, open weights + news). Added 8 providers:
deepslate (DE; Opal STS), aircaps (US; STT), chariot (IN; Indic TTS/STT), humain (SA; Arabic dialect STT/TTS, SAR),
fanar (QA; Aura STT/TTS, enterprise), paxalabs (TH; Thai TTS/STT, keyless model API), reazon (JP; ReazonSpeech open
weights), higurashi (JP; Haru full-duplex STS open weights). Open weights attached to gradium (Phonon) and zhipu
(GLM-ASR/TTS). HF repo bar now also admits ≥1M all-time downloads (matches the org bar). KugelAudio renamed elbic;
Moonshine's company liquidated (project continues as open source). New models for alibaba, google-cloud, fishaudio,
azure, elevenlabs, rime; lifecycle dates for alibaba and openai.
