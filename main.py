"""
Web Search → Google Sheets → SNS Content + Business Proposal Generator
=======================================================================

Usage examples:

  # Basic: search + generate all outputs
  python main.py --query "生成AI 最新トレンド 2025"

  # With company context for a more tailored proposal
  python main.py --query "生成AI 最新トレンド 2025" \\
      --company "株式会社Example / SaaS企業 / 目標: AI活用で業務効率30%向上"

  # Only specific SNS platforms
  python main.py --query "DX推進" --platforms "Twitter/X,LinkedIn"

  # Skip Google Sheets write (offline/test mode)
  python main.py --query "サステナビリティ経営" --no-sheets

  # Only generate SNS content, skip proposal
  python main.py --query "メタバース" --skip-proposal

  # Only generate proposal, skip SNS
  python main.py --query "カーボンニュートラル" --skip-sns

  # Set number of search results
  python main.py --query "量子コンピュータ" --num 15
"""
from __future__ import annotations

import sys
import traceback
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

console = Console()


def _print_crawlable_sites() -> None:
    from modules.crawlable_sites import SITES, summary
    from collections import defaultdict

    info = summary()
    console.print(
        Panel(
            f"[bold cyan]クロール可能サイト一覧[/]\n"
            f"合計: [yellow]{info['total']}[/] サイト  |  "
            f"優先度1(高): [green]{info['priority_1']}[/] サイト",
            border_style="cyan",
        )
    )

    by_cat: dict[str, list] = defaultdict(list)
    for site in SITES:
        by_cat[site.category].append(site)

    for cat, entries in sorted(by_cat.items()):
        tbl = Table(title=f"[bold]{cat}[/]", show_lines=False, box=None, pad_edge=False)
        tbl.add_column("ドメイン", style="cyan", min_width=35)
        tbl.add_column("名称", style="white", min_width=25)
        tbl.add_column("言語", style="dim", width=5)
        tbl.add_column("優先度", style="green", width=5)
        tbl.add_column("備考", style="dim")
        for e in sorted(entries, key=lambda x: x.priority):
            pri_str = "[bold green]★★[/]" if e.priority == 1 else "★"
            tbl.add_row(e.domain, e.name, e.lang, pri_str, e.note)
        console.print(tbl)
        console.print()

    console.print("[dim]★★ = 優先度高（priority=1）  ★ = 標準[/]")


def _check_config() -> list[str]:
    """Return a list of missing required config items."""
    import config
    missing = []
    if not config.ANTHROPIC_API_KEY:
        missing.append("ANTHROPIC_API_KEY")
    if not config.SERPAPI_KEY and not (config.GOOGLE_CSE_KEY and config.GOOGLE_CSE_CX):
        missing.append("SERPAPI_KEY (または GOOGLE_CSE_KEY + GOOGLE_CSE_CX)")
    return missing


@click.command()
@click.option("--query", "-q", default="", help="検索クエリ（例: '生成AI トレンド 2025'）")
@click.option(
    "--num", "-n", default=10, show_default=True, help="取得する検索結果数（最大20）"
)
@click.option(
    "--platforms",
    "-p",
    default="Twitter/X,Instagram,LinkedIn,Facebook",
    show_default=True,
    help="SNSプラットフォーム（カンマ区切り）",
)
@click.option(
    "--company",
    "-c",
    default="",
    help="企業情報（提案書の文脈づけに使用）。例: '株式会社X / IT業 / 従業員200名'",
)
@click.option("--no-sheets", is_flag=True, help="Google Sheetsへの書き込みをスキップ")
@click.option("--skip-sns", is_flag=True, help="SNSコンテンツ生成をスキップ")
@click.option("--skip-proposal", is_flag=True, help="提案書生成をスキップ")
@click.option("--lang", default="ja", show_default=True, help="検索言語コード")
@click.option("--country", default="jp", show_default=True, help="検索国コード")
@click.option(
    "--crawlable-only",
    is_flag=True,
    default=False,
    help="クロール可能なサイト（allowlist）の結果のみを使用する",
)
@click.option(
    "--list-sites",
    is_flag=True,
    default=False,
    help="クロール可能サイトのリストを表示して終了する",
)
def main(
    query: str,
    num: int,
    platforms: str,
    company: str,
    no_sheets: bool,
    skip_sns: bool,
    skip_proposal: bool,
    lang: str,
    country: str,
    crawlable_only: bool,
    list_sites: bool,
):
    """Web検索 → Googleシート → SNS投稿文 + 戦略提案書 を自動生成します。"""

    if list_sites:
        _print_crawlable_sites()
        return

    if not query:
        console.print("[red]エラー: --query / -q オプションが必要です。[/]")
        sys.exit(1)

    console.print(
        Panel(
            f"[bold blue]Web Search Content Generator[/]\n"
            f"クエリ: [yellow]{query}[/] | 結果数: {num} | 言語: {lang}",
            border_style="blue",
        )
    )

    # ── Config check ──────────────────────────────────────────────────────────
    missing = _check_config()
    if missing:
        console.print("[red]設定エラー: 以下のAPIキーが .env に設定されていません:[/]")
        for m in missing:
            console.print(f"  • {m}")
        console.print("\n[dim].env.example をコピーして .env を作成してください:[/]")
        console.print("  cp .env.example .env")
        sys.exit(1)

    platform_list = [p.strip() for p in platforms.split(",") if p.strip()]

    results = []
    sns_posts = []
    proposal_sections = []
    docx_path = None
    pdf_path = None

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:

        # ── Step 1: Web Search ────────────────────────────────────────────────
        task = progress.add_task("Web検索中...", total=None)
        try:
            from modules.web_search import WebSearcher
            searcher = WebSearcher()
            results = searcher.search(
                query,
                num=num,
                lang=lang,
                country=country,
                crawlable_only=crawlable_only,
                prioritize_crawlable=True,
            )
            progress.update(task, description=f"✅ Web検索完了 ({len(results)} 件)")
        except Exception as exc:
            progress.stop()
            console.print(f"[red]Web検索エラー: {exc}[/]")
            sys.exit(1)

        # ── Step 2: Google Sheets ─────────────────────────────────────────────
        sheets_writer = None
        if not no_sheets:
            task2 = progress.add_task("Googleシートへ書き込み中...", total=None)
            try:
                from modules.google_sheets import SheetsWriter
                sheets_writer = SheetsWriter()
                sheets_writer.write_search_results(results, query)
                progress.update(task2, description="✅ 検索結果 → Googleシート書き込み完了")
            except Exception as exc:
                progress.update(task2, description=f"⚠️  Googleシート書き込みスキップ ({exc})")

        # ── Step 3: SNS Content ───────────────────────────────────────────────
        if not skip_sns:
            task3 = progress.add_task("SNSコンテンツ生成中...", total=None)
            try:
                from modules.content_generator import SNSContentGenerator
                from modules.image_generator import ImageGenerator

                gen = SNSContentGenerator()
                img_gen = ImageGenerator()
                sns_posts = gen.generate(query, results, platforms=platform_list)

                for post in sns_posts:
                    img_path = img_gen.create_sns_card(post, query)
                    info_path = img_gen.create_infographic(post, query, results)
                    post["image_file"] = str(img_path)
                    post["infographic_file"] = str(info_path)

                progress.update(
                    task3,
                    description=f"✅ SNSコンテンツ生成完了 ({len(sns_posts)} プラットフォーム)",
                )

                if sheets_writer:
                    sheets_writer.write_sns_posts(sns_posts, query)
            except Exception as exc:
                progress.update(task3, description=f"❌ SNSコンテンツ生成エラー: {exc}")
                console.print_exception()

        # ── Step 4: Proposal ──────────────────────────────────────────────────
        if not skip_proposal:
            task4 = progress.add_task("戦略提案書生成中...", total=None)
            try:
                from modules.proposal_generator import ProposalGenerator

                prop_gen = ProposalGenerator()
                proposal_sections, docx_path, pdf_path = prop_gen.generate(
                    query, results, company_context=company
                )

                progress.update(task4, description="✅ 戦略提案書生成完了")

                if sheets_writer:
                    sheets_writer.write_proposal_sections(proposal_sections, query)
            except Exception as exc:
                progress.update(task4, description=f"❌ 提案書生成エラー: {exc}")
                console.print_exception()

    # ── Summary ───────────────────────────────────────────────────────────────
    console.print()
    console.print(Panel("[bold green]処理完了 ✅[/]", border_style="green"))

    # Search results table
    if results:
        tbl = Table(title="検索結果（上位5件）", show_lines=True)
        tbl.add_column("#", style="cyan", width=4)
        tbl.add_column("タイトル", style="white", max_width=50)
        tbl.add_column("ソース", style="dim", max_width=30)
        for r in results[:5]:
            tbl.add_row(str(r.position), r.title, r.source or r.url[:30])
        console.print(tbl)

    # SNS summary
    if sns_posts:
        console.print()
        tbl2 = Table(title="生成されたSNSコンテンツ", show_lines=True)
        tbl2.add_column("プラットフォーム", style="cyan", width=14)
        tbl2.add_column("投稿文（冒頭）", style="white", max_width=50)
        tbl2.add_column("画像", style="green", max_width=30)
        for post in sns_posts:
            tbl2.add_row(
                post.get("platform", ""),
                post.get("text", "")[:80] + "…",
                Path(post.get("image_file", "")).name if post.get("image_file") else "-",
            )
        console.print(tbl2)

    # Output files
    console.print()
    console.print("[bold]出力ファイル:[/]")
    for post in sns_posts:
        if post.get("image_file"):
            console.print(f"  📸 SNSカード: {post['image_file']}")
        if post.get("infographic_file"):
            console.print(f"  📊 インフォグラフィック: {post['infographic_file']}")
    if docx_path:
        console.print(f"  📄 提案書 (Word): {docx_path}")
    if pdf_path:
        console.print(f"  📄 提案書 (PDF):  {pdf_path}")
    if sheets_writer:
        console.print(f"  📊 Googleスプレッドシート: {sheets_writer.spreadsheet_url}")

    console.print()


if __name__ == "__main__":
    main()
