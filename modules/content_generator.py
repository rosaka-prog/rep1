"""
SNS content generator module.

Uses the Claude API to generate:
  - Twitter/X posts
  - Instagram captions
  - LinkedIn articles (short form)
  - Facebook posts

Each post includes:
  - post text
  - recommended hashtags
  - image prompt / concept description (passed to image_generator)

Usage:
    from modules.content_generator import SNSContentGenerator
    gen = SNSContentGenerator()
    posts = gen.generate(query="AI トレンド", search_results=results)
"""
from __future__ import annotations

import json
from typing import Any

import anthropic

import config
from modules.web_search import SearchResult

PLATFORMS = ["Twitter/X", "Instagram", "LinkedIn", "Facebook"]


def _results_to_summary(results: list[SearchResult], max_items: int = 8) -> str:
    lines = []
    for r in results[:max_items]:
        lines.append(
            f"[{r.position}] {r.title}\n  URL: {r.url}\n  概要: {r.snippet}\n  ソース: {r.source}"
        )
    return "\n\n".join(lines)


class SNSContentGenerator:
    """Generate SNS posts from web search results using Claude."""

    def __init__(self):
        self._client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    # ── Public ──────────────────────────────────────────────────────────────

    def generate(
        self,
        query: str,
        search_results: list[SearchResult],
        platforms: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Generate SNS posts for each platform.

        Returns a list of dicts with keys:
            platform, text, hashtags, image_concept, image_file (initially empty)
        """
        if platforms is None:
            platforms = PLATFORMS

        summary = _results_to_summary(search_results)
        posts = []

        for platform in platforms:
            post = self._generate_for_platform(query, summary, platform)
            posts.append(post)

        return posts

    # ── Private ──────────────────────────────────────────────────────────────

    def _generate_for_platform(
        self, query: str, summary: str, platform: str
    ) -> dict[str, Any]:
        char_limit = {
            "Twitter/X": 280,
            "Instagram": 2200,
            "LinkedIn": 700,
            "Facebook": 500,
        }.get(platform, 500)

        system_prompt = (
            "あなたはSNSマーケティングの専門家です。"
            "Web検索結果をもとに、各SNSプラットフォームに最適化された投稿文を作成します。"
            "必ずJSON形式で回答してください。"
        )

        user_prompt = f"""
## 検索クエリ
{query}

## Web検索結果（上位）
{summary}

## 作成するプラットフォーム
{platform}（文字数上限: {char_limit}文字）

## 出力形式（JSONのみ）
下記のJSON形式で出力してください。JSON以外のテキストは含めないでください。

{{
  "platform": "{platform}",
  "text": "投稿本文（{char_limit}文字以内、改行可）",
  "hashtags": "#タグ1 #タグ2 #タグ3（5〜10個）",
  "image_concept": "添付画像のコンセプト説明（日本語100字以内）。インフォグラフィックに使用するデータポイントや視覚化アイデアも含めること。",
  "key_stats": ["箇条書きの重要数値や事実1", "重要数値2", "重要数値3"]
}}

## 注意事項
- {platform} のトーンと文化に合わせること
- 読者の関心を引く冒頭文にすること
- CTAを含めること（「詳しくは→」「コメントで教えて」等）
- ハッシュタグはトレンドと関連性を考慮して選定すること
"""

        response = self._client.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=1024,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )

        raw = response.content[0].text.strip()
        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("```", 2)[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.rsplit("```", 1)[0].strip()

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = {
                "platform": platform,
                "text": raw,
                "hashtags": "",
                "image_concept": "",
                "key_stats": [],
            }

        data["image_file"] = ""
        data["infographic_file"] = ""
        return data
