"""
Search-to-Sheets Agent
======================
指定KWでWeb検索を実行し、結果をGoogleシートに追記するエージェント。
Claude API のツールユース機能を使ったエージェントループで動作します。

Usage:
  # 単一キーワード
  python search_sheets_agent.py --query "生成AI 2025"

  # 複数キーワード（カンマ区切り）
  python search_sheets_agent.py --queries "生成AI,ChatGPT活用,LLM ビジネス"

  # キーワードをファイルから読み込む（1行1KW）
  python search_sheets_agent.py --queries-file keywords.txt

  # 取得件数を指定
  python search_sheets_agent.py --query "DX推進" --num 20

  # 定期実行（N分ごとに繰り返す）
  python search_sheets_agent.py --queries "AI トレンド" --interval 60

  # Googleシートへの書き込みをスキップ（検索結果のみ表示）
  python search_sheets_agent.py --query "量子コンピュータ" --no-sheets
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Optional

import anthropic
import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

import config
from modules.web_search import WebSearcher, SearchResult, WebSearchError
from modules.google_sheets import SheetsWriter

console = Console()

# ── Tool definitions ──────────────────────────────────────────────────────────

TOOL_WEB_SEARCH = {
    "name": "web_search",
    "description": "指定クエリでWeb検索を実行し、上位結果（タイトル・URL・スニペット等）を返す。",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "検索クエリ文字列",
            },
            "num": {
                "type": "integer",
                "description": "取得件数（デフォルト10、最大20）",
                "default": 10,
            },
            "lang": {
                "type": "string",
                "description": "検索言語コード（例: ja, en）",
                "default": "ja",
            },
            "country": {
                "type": "string",
                "description": "検索国コード（例: jp, us）",
                "default": "jp",
            },
        },
        "required": ["query"],
    },
}

TOOL_WRITE_TO_SHEETS = {
    "name": "write_to_sheets",
    "description": "Web検索結果をGoogleスプレッドシートの「検索結果」シートに追記する。",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "元の検索クエリ",
            },
            "results": {
                "type": "array",
                "description": "web_searchで取得した検索結果リスト",
                "items": {
                    "type": "object",
                    "properties": {
                        "position": {"type": "integer"},
                        "title": {"type": "string"},
                        "url": {"type": "string"},
                        "snippet": {"type": "string"},
                        "source": {"type": "string"},
                        "published_date": {"type": "string"},
                    },
                },
            },
        },
        "required": ["query", "results"],
    },
}


# ── Agent core ────────────────────────────────────────────────────────────────

def _results_to_json(results: list[SearchResult]) -> str:
    """SearchResult list → JSON string for tool result."""
    return json.dumps(
        [
            {
                "position": r.position,
                "title": r.title,
                "url": r.url,
                "snippet": r.snippet,
                "source": r.source,
                "published_date": r.published_date,
            }
            for r in results
        ],
        ensure_ascii=False,
    )


def run_agent_for_query(
    query: str,
    num: int,
    lang: str,
    country: str,
    no_sheets: bool,
    searcher: WebSearcher,
    sheets_writer: Optional[SheetsWriter],
) -> dict:
    """
    Run one agent loop for a single keyword query.
    Returns: {"results": list[SearchResult], "sheets_written": bool, "summary": str}
    """
    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    tools = [TOOL_WEB_SEARCH] if no_sheets else [TOOL_WEB_SEARCH, TOOL_WRITE_TO_SHEETS]

    sheets_instruction = (
        "3. write_to_sheetsツールで結果をGoogleシートに追記する\n"
        "4. 書き込み完了を報告する"
        if not no_sheets
        else "3. 検索結果の概要を日本語で報告する"
    )

    messages = [
        {
            "role": "user",
            "content": (
                f"以下のキーワードでWeb検索を実行し、結果を整理してください。\n\n"
                f"キーワード: {query}\n"
                f"取得件数: {num}\n"
                f"言語: {lang} / 国: {country}\n\n"
                f"手順:\n"
                f"1. web_searchツールで検索を実行する\n"
                f"2. 取得した結果を確認する\n"
                f"{sheets_instruction}"
            ),
        }
    ]

    search_results: list[SearchResult] = []
    sheets_written = False
    final_summary = ""

    # Agent loop
    while True:
        response = client.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=4096,
            tools=tools,
            messages=messages,
        )

        # Collect any text content for summary
        for block in response.content:
            if hasattr(block, "text"):
                final_summary = block.text

        if response.stop_reason == "end_turn":
            break

        if response.stop_reason != "tool_use":
            break

        # Process tool calls
        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue

            if block.name == "web_search":
                try:
                    results = searcher.search(
                        query=block.input["query"],
                        num=block.input.get("num", num),
                        lang=block.input.get("lang", lang),
                        country=block.input.get("country", country),
                    )
                    search_results = results
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": _results_to_json(results),
                        }
                    )
                except WebSearchError as exc:
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": f"検索エラー: {exc}",
                            "is_error": True,
                        }
                    )

            elif block.name == "write_to_sheets" and sheets_writer:
                raw = block.input.get("results", [])
                sr_list = [
                    SearchResult(
                        title=r.get("title", ""),
                        url=r.get("url", ""),
                        snippet=r.get("snippet", ""),
                        source=r.get("source", ""),
                        published_date=r.get("published_date", ""),
                        position=r.get("position", 0),
                    )
                    for r in raw
                ]
                try:
                    sheets_writer.write_search_results(sr_list, block.input["query"])
                    sheets_written = True
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": f"{len(sr_list)}件をGoogleシートに書き込みました。",
                        }
                    )
                except Exception as exc:
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": f"シート書き込みエラー: {exc}",
                            "is_error": True,
                        }
                    )

        # Append assistant turn + tool results and continue loop
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results})

    return {
        "results": search_results,
        "sheets_written": sheets_written,
        "summary": final_summary,
    }


# ── CLI ───────────────────────────────────────────────────────────────────────

def _load_queries(
    query: Optional[str],
    queries: Optional[str],
    queries_file: Optional[str],
) -> list[str]:
    kw_list: list[str] = []
    if query:
        kw_list.append(query.strip())
    if queries:
        kw_list.extend([q.strip() for q in queries.split(",") if q.strip()])
    if queries_file:
        p = Path(queries_file)
        if not p.exists():
            console.print(f"[red]キーワードファイルが見つかりません: {queries_file}[/]")
            sys.exit(1)
        kw_list.extend([line.strip() for line in p.read_text(encoding="utf-8").splitlines() if line.strip()])
    return kw_list


def _check_config(no_sheets: bool) -> list[str]:
    missing = []
    if not config.ANTHROPIC_API_KEY:
        missing.append("ANTHROPIC_API_KEY")
    if not config.SERPAPI_KEY and not (config.GOOGLE_CSE_KEY and config.GOOGLE_CSE_CX):
        missing.append("SERPAPI_KEY (または GOOGLE_CSE_KEY + GOOGLE_CSE_CX)")
    if not no_sheets and not config.GOOGLE_SPREADSHEET_ID:
        missing.append("GOOGLE_SPREADSHEET_ID (--no-sheets で省略可)")
    return missing


def _print_results_table(results: list[SearchResult], query: str) -> None:
    tbl = Table(title=f"検索結果: {query}", show_lines=True)
    tbl.add_column("#", style="cyan", width=4)
    tbl.add_column("タイトル", style="white", max_width=48)
    tbl.add_column("ソース", style="dim", max_width=28)
    tbl.add_column("スニペット", style="white", max_width=50)
    for r in results[:10]:
        tbl.add_row(
            str(r.position),
            r.title,
            r.source or r.url[:28],
            r.snippet[:80] + ("…" if len(r.snippet) > 80 else ""),
        )
    console.print(tbl)


@click.command()
@click.option("--query", "-q", default=None, help="検索キーワード（単一）")
@click.option("--queries", default=None, help="複数キーワード（カンマ区切り）例: 'AI,DX,クラウド'")
@click.option("--queries-file", default=None, type=click.Path(), help="キーワードファイル（1行1KW）")
@click.option("--num", "-n", default=10, show_default=True, help="取得件数（最大20）")
@click.option("--lang", default="ja", show_default=True, help="検索言語コード")
@click.option("--country", default="jp", show_default=True, help="検索国コード")
@click.option("--no-sheets", is_flag=True, help="Googleシートへの書き込みをスキップ")
@click.option(
    "--interval",
    default=0,
    show_default=True,
    help="定期実行の間隔（分）。0 で一回のみ実行。",
)
def main(
    query: Optional[str],
    queries: Optional[str],
    queries_file: Optional[str],
    num: int,
    lang: str,
    country: str,
    no_sheets: bool,
    interval: int,
):
    """指定KWでWeb検索を実行し、結果をGoogleシートに追記するエージェント。"""

    kw_list = _load_queries(query, queries, queries_file)
    if not kw_list:
        console.print("[red]キーワードが指定されていません。--query / --queries / --queries-file のいずれかを指定してください。[/]")
        sys.exit(1)

    missing = _check_config(no_sheets)
    if missing:
        console.print("[red]設定エラー: 以下の環境変数が .env に設定されていません:[/]")
        for m in missing:
            console.print(f"  • {m}")
        console.print("\n[dim]cp .env.example .env  → .env を編集してAPIキーを入力してください[/]")
        sys.exit(1)

    console.print(
        Panel(
            f"[bold blue]Search-to-Sheets Agent[/]\n"
            f"キーワード数: {len(kw_list)} | 取得件数: {num} | "
            f"{'定期実行: ' + str(interval) + '分ごと' if interval else '単発実行'}",
            border_style="blue",
        )
    )

    run_count = 0
    while True:
        run_count += 1
        if interval:
            console.rule(f"[dim]実行 #{run_count}[/]")

        # Initialize shared clients once per run
        try:
            searcher = WebSearcher()
        except Exception as exc:
            console.print(f"[red]検索APIの初期化エラー: {exc}[/]")
            sys.exit(1)

        sheets_writer: Optional[SheetsWriter] = None
        if not no_sheets:
            try:
                sheets_writer = SheetsWriter()
            except Exception as exc:
                console.print(f"[yellow]⚠️  Googleシートの初期化エラー（書き込みをスキップします）: {exc}[/]")

        # Process each keyword
        for kw in kw_list:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
                transient=True,
            ) as progress:
                task = progress.add_task(f"エージェント実行中: [yellow]{kw}[/]", total=None)

                try:
                    result = run_agent_for_query(
                        query=kw,
                        num=num,
                        lang=lang,
                        country=country,
                        no_sheets=no_sheets or (sheets_writer is None),
                        searcher=searcher,
                        sheets_writer=sheets_writer,
                    )
                    status = "✅ 完了"
                    if result["sheets_written"]:
                        status += f" → シートに {len(result['results'])} 件書き込み"
                    progress.update(task, description=status)
                except Exception as exc:
                    progress.update(task, description=f"❌ エラー: {kw}")
                    console.print(f"[red]エラー ({kw}): {exc}[/]")
                    continue

            # Display results table
            if result["results"]:
                _print_results_table(result["results"], kw)

            if result["summary"]:
                console.print(f"\n[dim]{result['summary']}[/]\n")

        # Show spreadsheet URL
        if sheets_writer and not no_sheets:
            console.print(f"\n[green]📊 スプレッドシート: {sheets_writer.spreadsheet_url}[/]")

        # Interval loop or exit
        if not interval:
            break

        console.print(f"\n[dim]次の実行まで {interval} 分待機します… (Ctrl+C で停止)[/]")
        try:
            time.sleep(interval * 60)
        except KeyboardInterrupt:
            console.print("\n[yellow]定期実行を停止しました。[/]")
            break


if __name__ == "__main__":
    main()
