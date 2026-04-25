"""
Curated list of crawlable, high-value websites.

Organized by category with metadata for filtering and prioritizing
search results. Sites here:
  - Allow crawling (permissive robots.txt, no aggressive anti-bot)
  - Provide structured HTML content (not JS-SPA-only or paywalled)
  - Have high information density relevant to business / tech research
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SiteEntry:
    domain: str
    name: str
    category: str
    lang: str          # "ja", "en", "both"
    content_type: str  # "news", "tech", "government", "academic", "community", "reference"
    note: str = ""
    priority: int = 2  # 1=high, 2=medium, 3=low


# ─────────────────────────────────────────────────────────────────────────────
# Site registry
# ─────────────────────────────────────────────────────────────────────────────

SITES: list[SiteEntry] = [

    # ── 日本語ニュース・メディア ───────────────────────────────────────────
    SiteEntry("www3.nhk.or.jp",       "NHK Web",              "ニュース",       "ja", "news",       priority=1),
    SiteEntry("www.asahi.com",        "朝日新聞デジタル",      "ニュース",       "ja", "news",       note="一部有料だが速報・要約は取得可"),
    SiteEntry("mainichi.jp",          "毎日新聞",              "ニュース",       "ja", "news"),
    SiteEntry("www.yomiuri.co.jp",    "読売新聞",              "ニュース",       "ja", "news"),
    SiteEntry("www.sankei.com",       "産経新聞",              "ニュース",       "ja", "news",       priority=1),
    SiteEntry("www.tokyo-np.co.jp",   "東京新聞",              "ニュース",       "ja", "news"),
    SiteEntry("www.jiji.com",         "時事通信",              "ニュース",       "ja", "news",       priority=1),
    SiteEntry("www.kyodo.co.jp",      "共同通信",              "ニュース",       "ja", "news",       priority=1),
    SiteEntry("news.yahoo.co.jp",     "Yahoo!ニュース",        "ニュース",       "ja", "news",       priority=1),

    # ── 日本語ビジネス・経済 ──────────────────────────────────────────────
    SiteEntry("toyokeizai.net",       "東洋経済オンライン",    "ビジネス",       "ja", "news",       priority=1),
    SiteEntry("diamond.jp",           "ダイヤモンド・オンライン", "ビジネス",    "ja", "news",       priority=1),
    SiteEntry("president.jp",         "PRESIDENT Online",     "ビジネス",       "ja", "news"),
    SiteEntry("www.itmedia.co.jp",    "ITmedia",              "テクノロジー",   "ja", "tech",       priority=1),
    SiteEntry("ascii.jp",             "ASCII.jp",             "テクノロジー",   "ja", "tech"),
    SiteEntry("www.watch.impress.co.jp", "Impress Watch",     "テクノロジー",   "ja", "tech",       priority=1),
    SiteEntry("internet.watch.impress.co.jp", "INTERNET Watch", "テクノロジー", "ja", "tech"),
    SiteEntry("xtech.nikkei.com",     "日経クロステック",      "テクノロジー",   "ja", "tech",       note="一部有料"),
    SiteEntry("tech.nikkeibp.co.jp",  "日経BP Tech",          "テクノロジー",   "ja", "tech"),
    SiteEntry("www.sbbit.jp",         "ビジネス+IT",          "テクノロジー",   "ja", "tech",       priority=1),
    SiteEntry("enterprisezine.jp",    "EnterpriseZine",       "テクノロジー",   "ja", "tech",       priority=1),
    SiteEntry("codezine.jp",          "CodeZine",             "テクノロジー",   "ja", "tech"),
    SiteEntry("logmi.jp",             "ログミーBiz",           "ビジネス",       "ja", "news",       priority=1),
    SiteEntry("prtimes.jp",           "PR TIMES",             "プレスリリース", "ja", "news",       priority=1),
    SiteEntry("www.businessinsider.jp", "Business Insider Japan", "ビジネス",   "ja", "news",       priority=1),
    SiteEntry("jp.techcrunch.com",    "TechCrunch Japan",     "テクノロジー",   "ja", "tech",       priority=1),
    SiteEntry("wired.jp",             "WIRED.jp",             "テクノロジー",   "ja", "tech",       priority=1),
    SiteEntry("forbesjapan.com",      "Forbes JAPAN",         "ビジネス",       "ja", "news",       priority=1),

    # ── 日本語コミュニティ・ナレッジ ──────────────────────────────────────
    SiteEntry("qiita.com",            "Qiita",                "コミュニティ",   "ja", "community",  priority=1),
    SiteEntry("zenn.dev",             "Zenn",                 "コミュニティ",   "ja", "community",  priority=1),
    SiteEntry("note.com",             "note",                 "コミュニティ",   "ja", "community"),
    SiteEntry("hatenablog.com",       "はてなブログ",          "コミュニティ",   "ja", "community"),
    SiteEntry("b.hatena.ne.jp",       "はてなブックマーク",    "コミュニティ",   "ja", "community"),
    SiteEntry("dev.classmethod.jp",   "DevelopersIO",         "テクノロジー",   "ja", "tech",       priority=1),
    SiteEntry("future-architect.github.io", "フューチャー技術ブログ", "テクノロジー", "ja", "tech"),

    # ── 日本政府・公的機関 ────────────────────────────────────────────────
    SiteEntry("www.meti.go.jp",       "経済産業省",            "官公庁",         "ja", "government", priority=1),
    SiteEntry("www.soumu.go.jp",      "総務省",                "官公庁",         "ja", "government", priority=1),
    SiteEntry("www.mof.go.jp",        "財務省",                "官公庁",         "ja", "government"),
    SiteEntry("www.cas.go.jp",        "内閣官房",              "官公庁",         "ja", "government"),
    SiteEntry("www.cao.go.jp",        "内閣府",                "官公庁",         "ja", "government", priority=1),
    SiteEntry("www.kantei.go.jp",     "首相官邸",              "官公庁",         "ja", "government"),
    SiteEntry("www.digital.go.jp",    "デジタル庁",            "官公庁",         "ja", "government", priority=1),
    SiteEntry("www.e-gov.go.jp",      "e-Gov",                "官公庁",         "ja", "government", priority=1),
    SiteEntry("www.stat.go.jp",       "総務省統計局",          "統計",           "ja", "government", priority=1),
    SiteEntry("www.esri.cao.go.jp",   "内閣府経済社会総合研究所", "統計・研究",  "ja", "government"),
    SiteEntry("www.nta.go.jp",        "国税庁",                "官公庁",         "ja", "government"),
    SiteEntry("www.jstage.jst.go.jp", "J-STAGE",              "学術",           "ja", "academic",   priority=1),
    SiteEntry("ci.nii.ac.jp",         "CiNii Research",       "学術",           "ja", "academic",   priority=1),
    SiteEntry("www.ipa.go.jp",        "IPA 情報処理推進機構",  "テクノロジー",   "ja", "government", priority=1),
    SiteEntry("www.nisc.go.jp",       "内閣サイバーセキュリティセンター", "セキュリティ", "ja", "government"),
    SiteEntry("www.jetro.go.jp",      "JETRO",                "ビジネス",       "ja", "government", priority=1),

    # ── 日本シンクタンク・調査機関 ────────────────────────────────────────
    SiteEntry("www.nri.com",          "野村総合研究所",        "調査・研究",     "ja", "reference",  priority=1),
    SiteEntry("www.mri.co.jp",        "三菱総合研究所",        "調査・研究",     "ja", "reference",  priority=1),
    SiteEntry("www.rieti.go.jp",      "RIETI 経済産業研究所",  "調査・研究",     "ja", "academic",   priority=1),
    SiteEntry("www.dbj.jp",           "日本政策投資銀行",      "調査・研究",     "ja", "reference"),
    SiteEntry("www.jri.co.jp",        "日本総合研究所",        "調査・研究",     "ja", "reference"),
    SiteEntry("www.fujitsu.com/jp/group/fri/", "富士通総研",   "調査・研究",     "ja", "reference"),

    # ── 英語テクノロジー ──────────────────────────────────────────────────
    SiteEntry("techcrunch.com",       "TechCrunch",           "テクノロジー",   "en", "tech",       priority=1),
    SiteEntry("www.wired.com",        "WIRED",                "テクノロジー",   "en", "tech",       priority=1),
    SiteEntry("www.theverge.com",     "The Verge",            "テクノロジー",   "en", "tech",       priority=1),
    SiteEntry("arstechnica.com",      "Ars Technica",         "テクノロジー",   "en", "tech",       priority=1),
    SiteEntry("www.technologyreview.com", "MIT Technology Review", "テクノロジー", "en", "tech",    priority=1),
    SiteEntry("venturebeat.com",      "VentureBeat",          "テクノロジー",   "en", "tech",       priority=1),
    SiteEntry("www.zdnet.com",        "ZDNet",                "テクノロジー",   "en", "tech"),
    SiteEntry("thenextweb.com",       "The Next Web",         "テクノロジー",   "en", "tech"),
    SiteEntry("www.infoq.com",        "InfoQ",                "テクノロジー",   "en", "tech",       priority=1),
    SiteEntry("hackernoon.com",       "HackerNoon",           "テクノロジー",   "en", "community",  priority=1),

    # ── 英語AI・機械学習 ─────────────────────────────────────────────────
    SiteEntry("openai.com",           "OpenAI Blog",          "AI",             "en", "tech",       priority=1),
    SiteEntry("www.anthropic.com",    "Anthropic",            "AI",             "en", "tech",       priority=1),
    SiteEntry("ai.google",            "Google AI",            "AI",             "en", "tech",       priority=1),
    SiteEntry("research.google",      "Google Research",      "AI・研究",       "en", "academic",   priority=1),
    SiteEntry("deepmind.google",      "Google DeepMind",      "AI",             "en", "academic",   priority=1),
    SiteEntry("huggingface.co",       "Hugging Face",         "AI",             "en", "community",  priority=1),
    SiteEntry("arxiv.org",            "arXiv",                "学術",           "en", "academic",   priority=1),
    SiteEntry("paperswithcode.com",   "Papers With Code",     "AI・学術",       "en", "academic",   priority=1),
    SiteEntry("machinelearningmastery.com", "ML Mastery",     "AI",             "en", "tech"),
    SiteEntry("towardsdatascience.com", "Towards Data Science", "AI",           "en", "community"),

    # ── 英語ニュース・ビジネス ────────────────────────────────────────────
    SiteEntry("www.reuters.com",      "Reuters",              "ニュース",       "en", "news",       priority=1),
    SiteEntry("apnews.com",           "AP News",              "ニュース",       "en", "news",       priority=1),
    SiteEntry("www.bbc.com",          "BBC",                  "ニュース",       "en", "news",       priority=1),
    SiteEntry("www.theguardian.com",  "The Guardian",         "ニュース",       "en", "news",       priority=1),
    SiteEntry("www.businessinsider.com", "Business Insider",  "ビジネス",       "en", "news",       priority=1),
    SiteEntry("www.forbes.com",       "Forbes",               "ビジネス",       "en", "news",       priority=1),
    SiteEntry("hbr.org",              "Harvard Business Review", "ビジネス",    "en", "reference",  priority=1),
    SiteEntry("sloanreview.mit.edu",  "MIT Sloan Management Review", "ビジネス", "en", "academic",  priority=1),

    # ── 英語コミュニティ・リファレンス ────────────────────────────────────
    SiteEntry("github.com",           "GitHub",               "コミュニティ",   "en", "community",  priority=1),
    SiteEntry("stackoverflow.com",    "Stack Overflow",       "コミュニティ",   "en", "community",  priority=1),
    SiteEntry("dev.to",               "DEV Community",        "コミュニティ",   "en", "community",  priority=1),
    SiteEntry("medium.com",           "Medium",               "コミュニティ",   "en", "community"),
    SiteEntry("en.wikipedia.org",     "Wikipedia (EN)",       "リファレンス",   "en", "reference",  priority=1),
    SiteEntry("ja.wikipedia.org",     "Wikipedia (JA)",       "リファレンス",   "ja", "reference",  priority=1),

    # ── 国際機関・調査 ────────────────────────────────────────────────────
    SiteEntry("www.oecd.org",         "OECD",                 "調査・研究",     "en", "government", priority=1),
    SiteEntry("www.worldbank.org",    "World Bank",           "調査・研究",     "en", "government", priority=1),
    SiteEntry("www.imf.org",          "IMF",                  "調査・研究",     "en", "government", priority=1),
    SiteEntry("www.weforum.org",      "World Economic Forum", "調査・研究",     "en", "government", priority=1),
    SiteEntry("www.mckinsey.com",     "McKinsey Global Institute", "調査・研究", "en", "reference",  priority=1),
    SiteEntry("www.gartner.com",      "Gartner",              "調査・研究",     "en", "reference",  priority=1),
    SiteEntry("www.idc.com",          "IDC",                  "調査・研究",     "en", "reference"),
]


# ─────────────────────────────────────────────────────────────────────────────
# Helper utilities
# ─────────────────────────────────────────────────────────────────────────────

def _domain_of(url: str) -> str:
    """Extract domain from a URL string."""
    try:
        from urllib.parse import urlparse
        return urlparse(url).netloc.lower().lstrip("www.")
    except Exception:
        return ""


def _build_index() -> dict[str, SiteEntry]:
    index: dict[str, SiteEntry] = {}
    for site in SITES:
        index[site.domain.lower()] = site
        # also index without www. prefix
        bare = site.domain.lower().lstrip("www.")
        index[bare] = site
    return index


_INDEX: dict[str, SiteEntry] = _build_index()


def lookup(url: str) -> Optional[SiteEntry]:
    """Return the SiteEntry for a URL, or None if not in the list."""
    netloc = _domain_of(url)
    if not netloc:
        return None
    # exact match
    if netloc in _INDEX:
        return _INDEX[netloc]
    # subdomain match (e.g. "tech.nikkeibp.co.jp" should match "tech.nikkeibp.co.jp")
    for domain, entry in _INDEX.items():
        if netloc.endswith("." + domain) or netloc == domain:
            return entry
    return None


def is_crawlable(url: str) -> bool:
    """Return True if the URL's domain is in the crawlable allowlist."""
    return lookup(url) is not None


def filter_crawlable(results: list) -> list:
    """
    Filter a list of SearchResult objects to only those from crawlable sites.
    Falls back to the full list if no crawlable results are found.
    """
    filtered = [r for r in results if is_crawlable(r.url)]
    return filtered if filtered else results


def sort_by_priority(results: list) -> list:
    """
    Sort SearchResult objects so that high-priority crawlable sites come first.
    Results from unknown sites are placed at the end.
    """
    def _key(r):
        entry = lookup(r.url)
        if entry is None:
            return (9, r.position)
        return (entry.priority, r.position)

    return sorted(results, key=_key)


def get_sites_by_category(category: str) -> list[SiteEntry]:
    """Return all sites matching the given category name."""
    return [s for s in SITES if s.category == category]


def get_sites_by_lang(lang: str) -> list[SiteEntry]:
    """Return all sites matching the given language ('ja', 'en', 'both')."""
    return [s for s in SITES if s.lang in (lang, "both")]


def summary() -> dict:
    """Return a summary dict of the site list for display."""
    from collections import Counter
    cats = Counter(s.category for s in SITES)
    langs = Counter(s.lang for s in SITES)
    return {
        "total": len(SITES),
        "by_category": dict(cats.most_common()),
        "by_lang": dict(langs.most_common()),
        "priority_1": sum(1 for s in SITES if s.priority == 1),
    }
