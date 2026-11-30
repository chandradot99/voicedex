"""HTML catalog pages render from the in-memory catalog and respect filters."""

import re

from voicedex.catalog.schema import Model
from voicedex.web.views import heat_level, language_name, normalized_price


async def test_pages_render(client):
    for path in ("/", "/providers/zz-test-provider", "/providers/zz-test-deprecated", "/models", "/voices",
                 "/search?q=hindi", "/search?q=zz", "/static/site.css"):
        r = await client.get(path)
        assert r.status_code == 200, path


async def test_home_links_full_provider_list(client):
    html = (await client.get("/")).text
    assert 'href="/providers"' in html and "that shut down" in html      # the full list, retired included


async def test_model_filters(client):
    html = (await client.get("/models?type=stt&language=de")).text
    table = html.split('<table class="data models-table">', 1)[1]       # the spectrum above shows every model, dimmed
    assert "stt-eu" in table and "tts-main" not in table
    assert "tts-old" not in (await client.get("/models")).text      # deprecated hidden


async def test_voice_filters(client):
    html = (await client.get("/voices?gender=male")).text
    assert "Hindi Voice" in html and "Anywhere Voice" not in html


async def test_unknown_provider_404(client):
    assert (await client.get("/providers/nope")).status_code == 404


def test_helpers():
    assert language_name("hi") == "Hindi" and language_name("*") == "Many languages"
    m = Model(id="x", name="x", type="tts", pricing={"unit": "character", "price_usd": 0.00003})
    assert normalized_price(m) == (30.0, "per 1M chars")
    s = Model(id="s", name="s", type="stt", pricing={"unit": "minute", "price_usd": 0.004})
    assert round(normalized_price(s)[0], 4) == 0.24
    assert heat_level(0, 10) == 0 and heat_level(1, 10) == 1 and heat_level(50, 50) == 5


async def test_model_page_and_compare(client):
    r = await client.get("/models/zz-test-provider/tts/tts-main")
    assert r.status_code == 200 and "tts-main" in r.text and "Add to compare" in r.text
    assert (await client.get("/models/zz-test-provider/tts/nope")).status_code == 404
    html = (await client.get("/compare?m=zz-test-provider/stt/stt-global&m=zz-test-provider/stt/stt-eu&language=de")).text
    assert "stt-global" in html and "stt-eu" in html and "Supports German" in html
    assert "Speaker diarization" in html                       # feature union row
    empty = (await client.get("/compare")).text
    assert "Nothing to compare yet" in empty


async def test_404_html_for_pages_json_for_api(client):
    page = await client.get("/providers/nope")
    assert page.status_code == 404 and "text/html" in page.headers["content-type"]
    api = await client.get("/v1/providers/nope")
    assert api.status_code == 404 and api.headers["content-type"].startswith("application/json")


async def test_voice_model_filter(client):
    html = (await client.get("/voices?provider=zz-test-provider&model=tts-main")).text
    assert "Hindi Voice" in html and "Anywhere Voice" in html     # explicit id and wildcard both match


def test_voice_chips():
    from voicedex.catalog.schema import Voice
    from voicedex.web.views import voice_chips
    v = Voice(id="x", name="x", use_cases=["use-case:e-learning", "age:young-adult", "narration"], tags=["calm"])
    assert voice_chips(v) == ["e learning", "narration", "calm"]


async def test_api_reference(client):
    r = await client.get("/docs")
    assert r.status_code == 200 and "scalar-docs" in r.text and "@scalar/api-reference@" in r.text
    spec = (await client.get("/openapi.json")).json()
    assert [t["name"] for t in spec["tags"]][:2] == ["Models & voices", "Providers"]
    ops = [op for path in spec["paths"].values() for op in path.values()]
    assert all(op.get("summary") for op in ops) and all(len(op.get("tags", [])) == 1 for op in ops)
    assert (await client.get("/redoc", follow_redirects=False)).status_code == 301


def test_free_price_label():
    from voicedex.web.views import price_label
    m = Model(id="f", name="f", type="tts", pricing={"unit": "character", "price_usd": 0})
    assert price_label(m) == "Free"


async def test_openapi_examples_use_real_data(client):
    from voicedex.main import app
    app.openapi_schema = None                      # rebuild against the fixture catalog
    spec = (await client.get("/openapi.json")).json()
    ex = spec["paths"]["/v1/models"]["get"]["responses"]["200"]["content"]["application/json"]["example"]
    assert ex["data"] and ex["data"][0]["provider_id"] == "zz-test-provider" and ex["data"][0]["model_id"] != "string"
    params = {p["name"]: p.get("example") for p in spec["paths"]["/v1/providers/{provider_id}/models/{model_id}"]["get"]["parameters"]}
    assert params["provider_id"] == "zz-test-provider" and params["model_id"]
    err = spec["paths"]["/v1/models"]["get"]["responses"]["422"]["content"]["application/json"]["example"]
    assert err["detail"][0]["loc"] == ["query", "limit"]
    app.openapi_schema = None


async def test_robots_and_sitemap(client):
    robots = (await client.get("/robots.txt")).text
    assert "Disallow: /search" in robots and "Sitemap: https://voicedex.dev/sitemap.xml" in robots
    # filtered list views are blocked, but only with a query string: the plain lists and model pages stay open
    assert "Disallow: /models?*\n" in robots and "Disallow: /voices?*\n" in robots
    assert "Disallow: /models\n" not in robots and "Disallow: /voices\n" not in robots
    r = await client.get("/sitemap.xml")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/xml")
    assert "<loc>https://voicedex.dev/providers/zz-test-provider</loc>" in r.text
    assert "/models/zz-test-provider/stt/stt-eu" in r.text
    assert "tts-old" not in r.text                                    # deprecated models are left out


async def test_canonical_and_share_tags(client):
    html = (await client.get("/models?type=stt&provider=zz-test-provider")).text
    assert '<link rel="canonical" href="https://voicedex.dev/models">' in html     # filters dropped
    html = (await client.get("/models?type=stt")).text                             # = a landing page
    assert '<link rel="canonical" href="https://voicedex.dev/speech-to-text">' in html
    assert 'og:image" content="https://voicedex.dev/static/og.png"' in html
    assert (await client.get("/static/og.png")).status_code == 200


def test_rate_limit_key_cloudflare(monkeypatch):
    from starlette.requests import Request

    from voicedex.config import settings
    from voicedex.limiter import client_ip

    req = Request({"type": "http", "headers": [(b"x-forwarded-for", b"1.1.1.1, 172.64.0.9"),
                                               (b"cf-connecting-ip", b"203.0.113.7")], "client": ("10.0.0.1", 1)})
    assert client_ip(req) == "172.64.0.9"                # default: never trust a client-settable header
    monkeypatch.setattr(settings, "trust_cf_connecting_ip", True)
    assert client_ip(req) == "203.0.113.7"


async def test_gzip_and_page_caching(client):
    r = await client.get("/v1/catalog.json", headers={"Accept-Encoding": "gzip"})
    assert r.headers["content-encoding"] == "gzip" and "ETag" in r.headers
    page = await client.get("/models")
    assert page.headers["cache-control"] == "public, max-age=300" and "etag" not in page.headers
    assert (await client.get("/health")).headers["cache-control"] == "no-store"


async def test_landing_pages(client, monkeypatch):
    import json
    import re

    from voicedex.web import views
    monkeypatch.setattr(views, "MIN_LANDING_MODELS", 1)                # the fixture catalog is tiny
    monkeypatch.setattr(views, "INDEX_MIN_LANGUAGE_MODELS", 1)
    hub = await client.get("/speech-to-text")
    assert hub.status_code == 200 and "<h1>Speech-to-text (STT) APIs and models compared</h1>" in hub.text
    assert "<title>Speech-to-text (STT) APIs compared:" in hub.text
    assert 'href="/speech-to-text/speaker-diarization"' in hub.text and 'href="/speech-to-text/german"' in hub.text
    german = (await client.get("/speech-to-text/german")).text
    table = german.split('<table class="data models-table">', 1)[1]
    assert "stt-eu" in table and "stt-global" not in table            # "*" models don't claim German…
    assert "1 more speech-to-text model support" in german             # …but are pointed to
    assert '<link rel="canonical" href="https://voicedex.dev/speech-to-text/german">' in german
    crumbs = [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', german)]
    assert crumbs[0]["@type"] == "BreadcrumbList" and crumbs[0]["itemListElement"][-1]["name"] == "German"
    tts = (await client.get("/text-to-speech")).text
    assert "The cheapest published USD price is TTS Main from ZZ Test at $30.00 per 1M chars" in tts
    assert (await client.get("/speech-to-text/klingon")).status_code == 404
    model = (await client.get("/models/zz-test-provider/stt/stt-eu")).text
    assert 'href="/speech-to-text/german">German</a>' in model and 'href="/speech-to-text/word-timestamps"' in model
    sitemap = (await client.get("/sitemap.xml")).text
    assert "<loc>https://voicedex.dev/speech-to-text/german</loc><lastmod>2020-01-01</lastmod>" in sitemap


async def test_thin_language_pages_are_noindex(client, monkeypatch):
    from voicedex.web import views
    monkeypatch.setattr(views, "MIN_LANDING_MODELS", 1)
    german = (await client.get("/speech-to-text/german")).text        # 1 model < INDEX_MIN_LANGUAGE_MODELS
    assert german and '<meta name="robots" content="noindex, follow">' in german
    assert "/speech-to-text/german<" not in (await client.get("/sitemap.xml")).text
    assert "noindex" not in (await client.get("/speech-to-text")).text  # hubs are always indexed
    moved = await client.get("/speech-to-text/de", follow_redirects=False)   # the old code URL
    assert moved.status_code == 301 and moved.headers["location"].endswith("/speech-to-text/german")


def test_language_names_cover_iso_codes():
    from voicedex.web import views
    assert views.language_name("bo") == "Tibetan" and views.language_name("haw") == "Hawaiian"
    assert views.language_name("de") == "German"                          # the sync vocabulary still wins


async def test_landing_threshold(client):
    assert (await client.get("/speech-to-text/german")).status_code == 404    # 1 model < MIN_LANDING_MODELS
    assert (await client.get("/speech-to-text")).status_code == 200           # hubs always exist


async def test_home_structured_data_and_llms_txt(client):
    import json
    import re
    html = (await client.get("/")).text
    blocks = [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html)]
    dataset = next(b for b in blocks if b["@type"] == "Dataset")
    assert dataset["distribution"][0]["contentUrl"] == "https://voicedex.dev/v1/catalog.json"
    assert dataset["dateModified"] == "2020-01-01"
    org = next(b for b in blocks if b["@type"] == "Organization")
    assert org["sameAs"] == ["https://github.com/chandradot99/voicedex", "https://www.linkedin.com/company/voicedex"] and org["logo"]["url"].endswith("/static/logo.png")
    assert dataset["publisher"] == {"@id": org["@id"]}
    assert (await client.get("/static/logo.png")).status_code == 200
    llms = await client.get("/llms.txt")
    assert llms.status_code == 200 and llms.text.startswith("# Voicedex")
    assert "(https://voicedex.dev/providers/zz-test-provider): 3 models" in llms.text


async def test_trailing_slash_redirects_permanently(client):
    r = await client.get("/models/?type=stt", follow_redirects=False)
    assert r.status_code == 301 and r.headers["location"] == "/models?type=stt"
    r = await client.get("http://test//evil.example/", follow_redirects=False)
    assert r.headers["location"] == "/evil.example"                  # never protocol-relative


async def test_short_type_aliases_redirect(client):
    for path, target in (("/tts", "/text-to-speech"), ("/stt/hindi", "/speech-to-text/hindi"),
                         ("/s2s", "/speech-to-speech"), ("/asr", "/speech-to-text"),
                         ("/tts/open-source?x=1", "/text-to-speech/open-source?x=1")):
        r = await client.get(path, follow_redirects=False)
        assert r.status_code == 301 and r.headers["location"] == target, path


async def test_home_map_slice_and_full_coverage_page(client, monkeypatch):
    from voicedex.web import routes
    home = (await client.get("/")).text
    assert 'href="/coverage"' in home and "See the full map" in home
    page = await client.get("/coverage?map=stt")
    assert page.status_code == 200 and 'href="/coverage?map=tts#coverage"' in page.text
    assert "See the full map" not in page.text                        # the full page doesn't link to itself
    assert "<loc>https://voicedex.dev/coverage</loc>" in (await client.get("/sitemap.xml")).text
    monkeypatch.setattr(routes, "HOME_MAP_PROVIDERS", 0)
    capped = (await client.get("/")).text.split('id="coverage"', 1)[1].split("</section>", 1)[0]
    assert 'href="/providers/zz-test-provider"' not in capped              # no provider rows when capped at 0


async def test_landing_caps_rows_with_see_all(client, monkeypatch):
    from voicedex.web import routes
    monkeypatch.setattr(routes, "LANDING_ROWS", 1)
    html = (await client.get("/speech-to-text")).text
    table = html.split('<table class="data models-table">', 1)[1].split("</table>", 1)[0]
    assert table.count('class="compare-pick"') == 1
    assert "2 matches, cheapest 1 shown" in html and "See all 2 models" in html


async def test_landing_faq_tasks_and_licence_tiers(client, monkeypatch):
    import json
    import re

    from voicedex.catalog.schema import OpenWeights
    from voicedex.web import views
    monkeypatch.setattr(views, "MIN_LANDING_MODELS", 1)
    tts = (await client.get("/text-to-speech")).text
    lds = [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', tts)]
    faq = next(ld for ld in lds if ld["@type"] == "FAQPage")
    names = [q["name"] for q in faq["mainEntity"]]
    assert "What is the cheapest text-to-speech API?" in names
    assert 'class="faq-list"' in tts and '<a href="/changes">/changes</a>' in tts     # paths become links in HTML
    # Tasks only point at landing pages that exist, and the hub never links to itself.
    home = (await client.get("/")).text
    for url in re.findall(r'<ul class="tasks">(.*?)</ul>', home, re.S)[0].split('href="')[1:]:
        assert (await client.get(url.split('"')[0])).status_code == 200
    # Licence tiers: commercial first, unclear, then non-commercial.
    m = Model(id="x", name="x", type="tts", open_weights=OpenWeights(license="cc-by-nc-4.0", commercial_use=False))
    assert views.licence_tier(m) == views.LICENCE_TIERS[2]
    m.open_weights.commercial_use = None
    assert views.licence_tier(m) == views.LICENCE_TIERS[1]


async def test_realtime_mode_filter_and_glance(client):
    r = await client.get("/models?mode=realtime")
    assert r.status_code == 200 and "realtime streaming" in r.text
    model = (await client.get("/models/zz-test-provider/stt/stt-eu")).text
    assert '<dl class="glance">' in model


async def test_provider_faq(client):
    html = (await client.get("/providers/zz-test-provider")).text
    assert "ZZ Test questions" in html or "faq-list" not in html
    retired = (await client.get("/providers/zz-test-deprecated")).text
    assert "still available?" in retired


async def test_models_weights_filter_and_marker(client):
    html = (await client.get("/models")).text
    assert 'title="Open weights: apache-2.0 (commercial use)">open</span>' in html   # tag beside the model id
    open_only = (await client.get("/models?weights=open")).text
    assert "stt-eu" in open_only and "stt-global" not in open_only and "tts-main" not in open_only
    hosted = (await client.get("/models?weights=hosted")).text
    assert "stt-eu" not in hosted and "stt-global" in hosted


def test_price_parts_and_groups():
    from voicedex.web.views import price_group, price_parts
    usd = Model(id="u", name="u", type="tts", pricing={"unit": "character", "price_usd": 0.00003})
    eur = Model(id="e", name="e", type="stt", pricing={"unit": "hour", "currency": "EUR", "price": 0.5})
    none = Model(id="n", name="n", type="tts")
    assert price_parts(usd) == ("$30.00", "/1M chars") and price_group(usd) == 0
    assert price_parts(eur) == ("€0.5", "/hour") and price_group(eur) == 1
    assert price_parts(none) is None and price_group(none) == 2


async def test_models_paginates(client, monkeypatch):
    from voicedex.web import routes
    monkeypatch.setattr(routes, "MODELS_PER_PAGE", 1)                  # the fixture catalog is tiny
    first = (await client.get("/models")).text
    assert 'rel="next"' in first and "1–1 shown" in first
    last = (await client.get("/models?page=999")).text                 # out of range clamps to the last page
    assert 'rel="prev"' in last and 'rel="next"' not in last


async def test_providers_index(client):
    html = (await client.get("/providers")).text
    assert "ZZ Test" in html and "No longer available" in html
    only_sts = (await client.get("/providers?type=sts&sort=models")).text
    assert re.search(r'rel="canonical" href="[^"]*/providers"', only_sts)     # filtered views canonicalize
    assert "No longer available" not in only_sts                       # retired list only on the unfiltered view


async def test_models_facets_and_multi_feature(client):
    from voicedex.catalog.schema import MODEL_CAPABILITIES
    html = (await client.get("/models")).text
    assert 'type="checkbox" name="capability"' in html
    assert re.search(r'href="/models\?type=tts"[^>]*>[^<]*<i>\d+</i>', html)              # type tabs carry counts
    assert re.search(r'name="mode" value="realtime"[^>]*>.*?<i>\d+</i>', html, re.S)        # so do rail options
    caps = sorted(MODEL_CAPABILITIES)[:2]
    both = (await client.get(f"/models?capability={caps[0]}&capability={caps[1]}")).text
    assert both.count('class="token"') == 2                             # one removable token per ticked feature
    assert "/models?capability=bogus" not in both
    assert (await client.get("/models?capability=bogus")).status_code == 200   # unknown terms are ignored


async def test_models_sorts(client):
    for sort in ("", "price", "newest", "name", "nonsense"):
        assert (await client.get(f"/models?sort={sort}")).status_code == 200


def test_name_adds():
    from voicedex.web.views import name_adds
    assert not name_adds(Model(id="eleven_v4", name="Eleven v4", type="tts"))
    assert name_adds(Model(id="16k_ar", name="Arabic", type="stt"))


async def test_voices_facets(client):
    html = (await client.get("/voices?gender=male")).text
    assert re.search(r'href="/voices\?gender=female"[^>]*>Female<i>[\d,]+</i>', html)            # gender tabs with counts
    assert "Has a sample" in html and 'class="filters fbar"' in html and 'class="data voices-table"' in html


def test_voice_facet_buckets():
    from voicedex.catalog.schema import Voice
    from voicedex.web.views import _age_bucket, _uses
    assert _age_bucket("middle_aged") == _age_bucket("Middle age") == "Middle-aged"
    assert _age_bucket("young adult") == "Young" and _age_bucket("elder") == "Older" and _age_bucket(None) is None
    v = Voice(id="v", name="v", use_cases=["Conversational"], tags=["use-case:audiobook-long-form", "calm"])
    assert _uses(v) == {"Conversational", "Audiobooks & stories"}


async def test_voice_extra_filters(client):
    for q in ("use=Narration", "age=Young", "accent=British", "emotion=1", "multi=1", "use=Nope"):
        assert (await client.get(f"/voices?{q}")).status_code == 200
    html = (await client.get("/voices")).text
    assert 'name="use"' in html and 'name="emotion"' in html
