"""
Business Strategy Proposal Generator module.

Uses Claude API to generate a structured strategy & action plan proposal
in Japanese, based on web search results.

Outputs:
  - Word document (.docx)
  - PDF document (.pdf)
  - List of section dicts (for writing to Google Sheets)

Usage:
    from modules.proposal_generator import ProposalGenerator
    gen = ProposalGenerator()
    sections, docx_path, pdf_path = gen.generate(query, search_results)
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import anthropic
from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont

import config
from modules.web_search import SearchResult

# Register Japanese font for PDF
try:
    pdfmetrics.registerFont(UnicodeCIDFont("HeiseiKakuGo-W5"))
    PDF_FONT = "HeiseiKakuGo-W5"
except Exception:
    PDF_FONT = "Helvetica"


def _results_to_summary(results: list[SearchResult], max_items: int = 10) -> str:
    lines = []
    for r in results[:max_items]:
        lines.append(
            f"[{r.position}] {r.title}\n  URL: {r.url}\n  概要: {r.snippet}\n  ソース: {r.source}"
        )
    return "\n\n".join(lines)


PROPOSAL_SCHEMA = """
{
  "title": "提案書タイトル",
  "executive_summary": "エグゼクティブサマリー（200字以内）",
  "market_analysis": {
    "overview": "市場概況テキスト",
    "key_trends": ["トレンド1", "トレンド2", "トレンド3"],
    "opportunities": ["機会1", "機会2"],
    "threats": ["脅威1", "脅威2"]
  },
  "strategic_objectives": [
    {"objective": "目標1", "kpi": "KPI指標", "timeline": "期間"}
  ],
  "action_plan": [
    {
      "phase": "フェーズ名（例: Phase 1 - 調査・準備）",
      "duration": "期間（例: 1〜2ヶ月）",
      "actions": ["施策1", "施策2", "施策3"],
      "expected_outcome": "期待成果"
    }
  ],
  "budget_estimate": {
    "total": "概算総額",
    "breakdown": [
      {"item": "項目", "cost": "費用", "note": "備考"}
    ]
  },
  "risk_mitigation": [
    {"risk": "リスク", "probability": "高/中/低", "impact": "高/中/低", "countermeasure": "対策"}
  ],
  "conclusion": "まとめ・推奨アクション（200字以内）"
}
"""


class ProposalGenerator:
    """Generate a business strategy proposal document from search results."""

    def __init__(self):
        self._client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self._out_dir = config.OUTPUT_DIR

    # ── Public ──────────────────────────────────────────────────────────────

    def generate(
        self,
        query: str,
        search_results: list[SearchResult],
        company_context: str = "",
    ) -> tuple[list[dict[str, str]], Path, Path]:
        """
        Generate a full strategy proposal.

        Args:
            query: The research topic / search query.
            search_results: List of SearchResult objects.
            company_context: Optional company background info (name, industry, goals).

        Returns:
            (sections_list, docx_path, pdf_path)
        """
        summary = _results_to_summary(search_results)
        proposal_data = self._call_claude(query, summary, company_context)
        sections = self._to_sections(proposal_data)

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        docx_path = self._out_dir / f"proposal_{ts}.docx"
        pdf_path = self._out_dir / f"proposal_{ts}.pdf"

        self._write_docx(proposal_data, query, docx_path)
        self._write_pdf(proposal_data, query, pdf_path)

        return sections, docx_path, pdf_path

    # ── AI generation ────────────────────────────────────────────────────────

    def _call_claude(
        self, query: str, summary: str, company_context: str
    ) -> dict[str, Any]:
        system_prompt = (
            "あなたは一流の経営コンサルタントです。"
            "Web検索結果をもとに、論理的かつ実践的な企業向け戦略提案書を日本語で作成します。"
            "必ずJSON形式のみで出力してください。"
        )

        context_section = ""
        if company_context:
            context_section = f"\n## 企業情報\n{company_context}\n"

        user_prompt = f"""
## リサーチテーマ
{query}
{context_section}
## Web検索結果（最新情報）
{summary}

## 出力要件
以下のJSONスキーマに厳密に従い、企業向け戦略提案書を作成してください。
JSON以外のテキストは一切含めないでください。

{PROPOSAL_SCHEMA}

## 作成ガイドライン
- 市場分析は客観的なデータと引用ソースに基づくこと
- 戦略目標はSMART原則（具体的・測定可能・達成可能・関連性・期限付き）に従うこと
- アクションプランは3フェーズ以上で、具体的なマイルストーンを含めること
- 予算は規模感を示す概算値で構わない
- リスクは確率×影響度で評価し、具体的な対策を示すこと
"""

        response = self._client.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )

        raw = response.content[0].text.strip()
        if raw.startswith("```"):
            raw = raw.split("```", 2)[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.rsplit("```", 1)[0].strip()

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"title": query, "executive_summary": raw, "conclusion": ""}

    # ── Section list for Sheets ───────────────────────────────────────────────

    def _to_sections(self, data: dict[str, Any]) -> list[dict[str, str]]:
        sections = []

        def add(section: str, content: Any):
            if isinstance(content, list):
                content = "\n".join(f"• {item}" for item in content)
            elif isinstance(content, dict):
                content = json.dumps(content, ensure_ascii=False, indent=2)
            sections.append({"section": section, "content": str(content)})

        add("タイトル", data.get("title", ""))
        add("エグゼクティブサマリー", data.get("executive_summary", ""))

        mkt = data.get("market_analysis", {})
        add("市場概況", mkt.get("overview", ""))
        add("主要トレンド", mkt.get("key_trends", []))
        add("機会", mkt.get("opportunities", []))
        add("脅威", mkt.get("threats", []))

        for i, obj in enumerate(data.get("strategic_objectives", []), 1):
            add(
                f"戦略目標{i}",
                f"{obj.get('objective','')} | KPI: {obj.get('kpi','')} | 期限: {obj.get('timeline','')}",
            )

        for phase in data.get("action_plan", []):
            add(
                f"施策: {phase.get('phase','')}",
                f"期間: {phase.get('duration','')}\n"
                + "\n".join(f"• {a}" for a in phase.get("actions", []))
                + f"\n期待成果: {phase.get('expected_outcome','')}",
            )

        budget = data.get("budget_estimate", {})
        add("予算概算", f"合計: {budget.get('total','')}")
        for item in budget.get("breakdown", []):
            add("予算明細", f"{item.get('item','')} : {item.get('cost','')} ({item.get('note','')})")

        for risk in data.get("risk_mitigation", []):
            add(
                f"リスク: {risk.get('risk','')}",
                f"確率: {risk.get('probability','')} / 影響: {risk.get('impact','')} / 対策: {risk.get('countermeasure','')}",
            )

        add("まとめ", data.get("conclusion", ""))
        return sections

    # ── Word document ─────────────────────────────────────────────────────────

    def _write_docx(self, data: dict[str, Any], query: str, path: Path) -> None:
        doc = Document()

        # Page margins
        for section in doc.sections:
            section.top_margin = Cm(2.5)
            section.bottom_margin = Cm(2.5)
            section.left_margin = Cm(3)
            section.right_margin = Cm(2.5)

        def _heading(text: str, level: int = 1):
            h = doc.add_heading(text, level=level)
            h.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = h.runs[0] if h.runs else h.add_run(text)
            run.font.color.rgb = RGBColor(0x1A, 0x73, 0xE8)
            return h

        def _para(text: str, bold: bool = False):
            p = doc.add_paragraph(text)
            if bold and p.runs:
                p.runs[0].bold = True
            return p

        def _bullet(items: list[str]):
            for item in items:
                p = doc.add_paragraph(style="List Bullet")
                p.add_run(item)

        # Cover
        doc.add_paragraph()
        title_para = doc.add_paragraph()
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title_para.add_run(data.get("title", query))
        title_run.font.size = Pt(24)
        title_run.bold = True
        title_run.font.color.rgb = RGBColor(0x1A, 0x73, 0xE8)

        doc.add_paragraph()
        sub_para = doc.add_paragraph()
        sub_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        sub_para.add_run(f"作成日: {datetime.now().strftime('%Y年%m月%d日')}")
        doc.add_page_break()

        # Executive Summary
        _heading("エグゼクティブサマリー")
        _para(data.get("executive_summary", ""))
        doc.add_paragraph()

        # Market Analysis
        mkt = data.get("market_analysis", {})
        _heading("市場分析")
        _heading("1-1 市場概況", level=2)
        _para(mkt.get("overview", ""))
        _heading("1-2 主要トレンド", level=2)
        _bullet(mkt.get("key_trends", []))
        _heading("1-3 機会と脅威", level=2)
        _para("【機会】", bold=True)
        _bullet(mkt.get("opportunities", []))
        _para("【脅威】", bold=True)
        _bullet(mkt.get("threats", []))

        # Strategic Objectives
        _heading("戦略目標")
        objectives = data.get("strategic_objectives", [])
        if objectives:
            table = doc.add_table(rows=1, cols=3)
            table.style = "Table Grid"
            hdr = table.rows[0].cells
            hdr[0].text = "目標"
            hdr[1].text = "KPI"
            hdr[2].text = "期限"
            for obj in objectives:
                row = table.add_row().cells
                row[0].text = obj.get("objective", "")
                row[1].text = obj.get("kpi", "")
                row[2].text = obj.get("timeline", "")

        # Action Plan
        _heading("アクションプラン")
        for phase in data.get("action_plan", []):
            _heading(f"{phase.get('phase','')} ({phase.get('duration','')})", level=2)
            _bullet(phase.get("actions", []))
            _para(f"期待成果: {phase.get('expected_outcome','')}")

        # Budget
        _heading("予算概算")
        budget = data.get("budget_estimate", {})
        _para(f"総額: {budget.get('total','')}", bold=True)
        breakdown = budget.get("breakdown", [])
        if breakdown:
            table = doc.add_table(rows=1, cols=3)
            table.style = "Table Grid"
            hdr = table.rows[0].cells
            hdr[0].text = "項目"
            hdr[1].text = "費用"
            hdr[2].text = "備考"
            for item in breakdown:
                row = table.add_row().cells
                row[0].text = item.get("item", "")
                row[1].text = item.get("cost", "")
                row[2].text = item.get("note", "")

        # Risk
        _heading("リスクと対策")
        risks = data.get("risk_mitigation", [])
        if risks:
            table = doc.add_table(rows=1, cols=4)
            table.style = "Table Grid"
            hdr = table.rows[0].cells
            for i, label in enumerate(["リスク", "確率", "影響度", "対策"]):
                hdr[i].text = label
            for risk in risks:
                row = table.add_row().cells
                row[0].text = risk.get("risk", "")
                row[1].text = risk.get("probability", "")
                row[2].text = risk.get("impact", "")
                row[3].text = risk.get("countermeasure", "")

        # Conclusion
        _heading("まとめ・推奨アクション")
        _para(data.get("conclusion", ""))

        doc.save(str(path))
        print(f"[Proposal] Word文書を保存しました: {path}")

    # ── PDF document ─────────────────────────────────────────────────────────

    def _write_pdf(self, data: dict[str, Any], query: str, path: Path) -> None:
        doc = SimpleDocTemplate(
            str(path),
            pagesize=A4,
            rightMargin=2 * cm,
            leftMargin=2.5 * cm,
            topMargin=2.5 * cm,
            bottomMargin=2.5 * cm,
        )

        styles = getSampleStyleSheet()
        font = PDF_FONT

        title_style = ParagraphStyle(
            "ProposalTitle",
            parent=styles["Title"],
            fontName=font,
            fontSize=22,
            textColor=colors.HexColor("#1A73E8"),
            spaceAfter=12,
            alignment=1,
        )
        h1_style = ParagraphStyle(
            "ProposalH1",
            parent=styles["Heading1"],
            fontName=font,
            fontSize=14,
            textColor=colors.HexColor("#1A73E8"),
            spaceBefore=16,
            spaceAfter=6,
        )
        h2_style = ParagraphStyle(
            "ProposalH2",
            parent=styles["Heading2"],
            fontName=font,
            fontSize=12,
            textColor=colors.HexColor("#34A853"),
            spaceBefore=10,
            spaceAfter=4,
        )
        body_style = ParagraphStyle(
            "ProposalBody",
            parent=styles["Normal"],
            fontName=font,
            fontSize=10,
            leading=16,
            spaceAfter=6,
        )
        bullet_style = ParagraphStyle(
            "ProposalBullet",
            parent=styles["Normal"],
            fontName=font,
            fontSize=10,
            leftIndent=20,
            spaceAfter=3,
        )

        story = []

        def h1(text: str):
            story.append(Paragraph(text, h1_style))
            story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#1A73E8")))

        def h2(text: str):
            story.append(Paragraph(text, h2_style))

        def body(text: str):
            if text:
                story.append(Paragraph(text.replace("\n", "<br/>"), body_style))

        def bullets(items: list[str]):
            for item in items:
                story.append(Paragraph(f"• {item}", bullet_style))

        def spacer(h: float = 0.3):
            story.append(Spacer(1, h * cm))

        # Title page
        story.append(Spacer(1, 2 * cm))
        story.append(Paragraph(data.get("title", query), title_style))
        spacer(0.5)
        story.append(
            Paragraph(
                f"作成日: {datetime.now().strftime('%Y年%m月%d日')}",
                ParagraphStyle("date", fontName=font, fontSize=11, alignment=1),
            )
        )
        story.append(Spacer(1, 1.5 * cm))
        story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1A73E8")))
        spacer()

        # Executive Summary
        h1("エグゼクティブサマリー")
        body(data.get("executive_summary", ""))
        spacer()

        # Market Analysis
        mkt = data.get("market_analysis", {})
        h1("市場分析")
        h2("市場概況")
        body(mkt.get("overview", ""))
        h2("主要トレンド")
        bullets(mkt.get("key_trends", []))
        h2("機会")
        bullets(mkt.get("opportunities", []))
        h2("脅威")
        bullets(mkt.get("threats", []))
        spacer()

        # Strategic Objectives
        h1("戦略目標")
        objectives = data.get("strategic_objectives", [])
        if objectives:
            tbl_data = [["目標", "KPI", "期限"]] + [
                [o.get("objective", ""), o.get("kpi", ""), o.get("timeline", "")]
                for o in objectives
            ]
            tbl = Table(tbl_data, colWidths=[7 * cm, 6 * cm, 3 * cm])
            tbl.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1A73E8")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, -1), font),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F3F4")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ])
            )
            story.append(tbl)
        spacer()

        # Action Plan
        h1("アクションプラン")
        for phase in data.get("action_plan", []):
            h2(f"{phase.get('phase','')} ({phase.get('duration','')})")
            bullets(phase.get("actions", []))
            body(f"期待成果: {phase.get('expected_outcome','')}")
            spacer(0.2)
        spacer()

        # Budget
        h1("予算概算")
        budget = data.get("budget_estimate", {})
        body(f"総額: {budget.get('total','')}")
        breakdown = budget.get("breakdown", [])
        if breakdown:
            tbl_data = [["項目", "費用", "備考"]] + [
                [b.get("item", ""), b.get("cost", ""), b.get("note", "")]
                for b in breakdown
            ]
            tbl = Table(tbl_data, colWidths=[6 * cm, 4 * cm, 6 * cm])
            tbl.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#34A853")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, -1), font),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F3F4")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ])
            )
            story.append(tbl)
        spacer()

        # Risk
        h1("リスクと対策")
        risks = data.get("risk_mitigation", [])
        if risks:
            tbl_data = [["リスク", "確率", "影響度", "対策"]] + [
                [r.get("risk", ""), r.get("probability", ""), r.get("impact", ""), r.get("countermeasure", "")]
                for r in risks
            ]
            tbl = Table(tbl_data, colWidths=[4 * cm, 1.5 * cm, 1.5 * cm, 9 * cm])
            tbl.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EA4335")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, -1), font),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F3F4")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ])
            )
            story.append(tbl)
        spacer()

        # Conclusion
        h1("まとめ・推奨アクション")
        body(data.get("conclusion", ""))

        doc.build(story)
        print(f"[Proposal] PDF文書を保存しました: {path}")
