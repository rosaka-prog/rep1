"""
Image and Infographic generator module.

Creates two types of visuals from SNS post data:

1. SNS Card Image  – branded rectangular image with post text overlay
2. Infographic     – data visualization (bar chart / stat cards)
   using matplotlib with Japanese font support.

Usage:
    from modules.image_generator import ImageGenerator
    gen = ImageGenerator()
    img_path = gen.create_sns_card(post, query)
    info_path = gen.create_infographic(post, query, search_results)
"""
from __future__ import annotations

import re
import textwrap
from datetime import datetime
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")  # non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib import font_manager
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import config

# ── Color palette ──────────────────────────────────────────────────────────────
PALETTE = {
    "primary": "#1A73E8",
    "secondary": "#34A853",
    "accent": "#FBBC04",
    "danger": "#EA4335",
    "bg": "#FFFFFF",
    "dark": "#202124",
    "gray": "#5F6368",
    "light_gray": "#F1F3F4",
}

# ── Font fallback list (Japanese) ─────────────────────────────────────────────
JP_FONT_CANDIDATES = [
    "Noto Sans CJK JP",
    "Noto Sans JP",
    "IPAGothic",
    "IPAPGothic",
    "TakaoGothic",
    "VL Gothic",
    "DejaVu Sans",
]


def _find_jp_font() -> str | None:
    available = {f.name for f in font_manager.fontManager.ttflist}
    for name in JP_FONT_CANDIDATES:
        if name in available:
            return name
    return None


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


class ImageGenerator:
    """Create SNS card images and infographics."""

    def __init__(self):
        self._out_dir = config.OUTPUT_DIR
        self._jp_font = _find_jp_font()
        # Set matplotlib font
        if self._jp_font:
            plt.rcParams["font.family"] = self._jp_font
        plt.rcParams["axes.unicode_minus"] = False

    # ── Public ──────────────────────────────────────────────────────────────

    def create_sns_card(
        self,
        post: dict[str, Any],
        query: str,
        width: int | None = None,
        height: int | None = None,
    ) -> Path:
        """
        Create a branded SNS card image (PNG).
        Returns the path to the saved image.
        """
        w = width or config.SNS_IMAGE_WIDTH
        h = height or config.SNS_IMAGE_HEIGHT
        platform = post.get("platform", "SNS")
        text = post.get("text", "")
        hashtags = post.get("hashtags", "")

        img = Image.new("RGB", (w, h), color=_hex_to_rgb(PALETTE["bg"]))
        draw = ImageDraw.Draw(img)

        # Background gradient simulation (top stripe)
        stripe_h = h // 6
        primary_rgb = _hex_to_rgb(PALETTE["primary"])
        for y in range(stripe_h):
            alpha = int(255 * (1 - y / stripe_h))
            r = primary_rgb[0]
            g = primary_rgb[1]
            b = primary_rgb[2]
            draw.line([(0, y), (w, y)], fill=(r, g, b))

        # White content area
        padding = 60
        draw.rectangle(
            [padding, stripe_h + 20, w - padding, h - padding],
            fill=_hex_to_rgb(PALETTE["bg"]),
            outline=_hex_to_rgb(PALETTE["light_gray"]),
            width=2,
        )

        # Platform badge
        badge_color = self._platform_color(platform)
        badge_w, badge_h = 160, 36
        draw.rounded_rectangle(
            [padding + 20, stripe_h + 40, padding + 20 + badge_w, stripe_h + 40 + badge_h],
            radius=18,
            fill=_hex_to_rgb(badge_color),
        )

        # Load fonts (fallback to default if not available)
        try:
            font_path = self._get_font_path()
            title_font = ImageFont.truetype(font_path, 28) if font_path else ImageFont.load_default()
            body_font = ImageFont.truetype(font_path, 22) if font_path else ImageFont.load_default()
            small_font = ImageFont.truetype(font_path, 18) if font_path else ImageFont.load_default()
            badge_font = ImageFont.truetype(font_path, 16) if font_path else ImageFont.load_default()
        except Exception:
            title_font = body_font = small_font = badge_font = ImageFont.load_default()

        # Platform text on badge
        draw.text(
            (padding + 30, stripe_h + 47),
            platform,
            font=badge_font,
            fill=_hex_to_rgb(PALETTE["bg"]),
        )

        # Query label
        draw.text(
            (padding + 20, stripe_h + 90),
            f"テーマ: {query[:50]}",
            font=small_font,
            fill=_hex_to_rgb(PALETTE["gray"]),
        )

        # Post text (wrapped)
        max_chars = (w - padding * 2 - 40) // 13  # approx chars per line
        wrapped = textwrap.wrap(text[:300], width=max(20, max_chars))
        y_text = stripe_h + 130
        for line in wrapped[:8]:
            draw.text(
                (padding + 20, y_text),
                line,
                font=body_font,
                fill=_hex_to_rgb(PALETTE["dark"]),
            )
            y_text += 32

        # Hashtags
        draw.text(
            (padding + 20, h - padding - 40),
            hashtags[:100],
            font=small_font,
            fill=_hex_to_rgb(PALETTE["primary"]),
        )

        # Bottom accent line
        draw.rectangle(
            [0, h - 8, w, h],
            fill=_hex_to_rgb(PALETTE["accent"]),
        )

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_platform = re.sub(r"[^\w]", "_", platform)
        out_path = self._out_dir / f"sns_card_{safe_platform}_{ts}.png"
        img.save(out_path, "PNG")
        return out_path

    def create_infographic(
        self,
        post: dict[str, Any],
        query: str,
        search_results: list | None = None,
    ) -> Path:
        """
        Create an infographic PNG showing key stats and search result data.
        Returns the path to the saved image.
        """
        key_stats: list[str] = post.get("key_stats", [])
        platform = post.get("platform", "SNS")
        image_concept = post.get("image_concept", "")

        fig = plt.figure(figsize=(12, 7), facecolor=PALETTE["bg"])
        fig.patch.set_facecolor(PALETTE["bg"])

        # ── Header ───────────────────────────────────────────────────────────
        ax_header = fig.add_axes([0, 0.85, 1, 0.15])
        ax_header.set_xlim(0, 1)
        ax_header.set_ylim(0, 1)
        ax_header.axis("off")
        ax_header.add_patch(
            mpatches.FancyBboxPatch(
                (0, 0), 1, 1,
                boxstyle="square,pad=0",
                facecolor=PALETTE["primary"],
            )
        )
        ax_header.text(
            0.5, 0.6,
            query,
            ha="center", va="center",
            fontsize=18, fontweight="bold",
            color="white",
        )
        ax_header.text(
            0.5, 0.2,
            f"Web検索インサイト ／ {platform}",
            ha="center", va="center",
            fontsize=11,
            color="#AECBFA",
        )

        # ── Key Stats Cards ──────────────────────────────────────────────────
        n_stats = min(len(key_stats), 4)
        if n_stats > 0:
            ax_stats = fig.add_axes([0.02, 0.44, 0.96, 0.38])
            ax_stats.set_xlim(0, 1)
            ax_stats.set_ylim(0, 1)
            ax_stats.axis("off")
            ax_stats.text(
                0.01, 0.95,
                "主要インサイト",
                fontsize=13, fontweight="bold",
                color=PALETTE["dark"],
                va="top",
            )
            colors = [
                PALETTE["primary"],
                PALETTE["secondary"],
                PALETTE["accent"],
                PALETTE["danger"],
            ]
            card_w = 0.22
            card_gap = 0.03
            for i, stat in enumerate(key_stats[:4]):
                x_start = 0.01 + i * (card_w + card_gap)
                ax_stats.add_patch(
                    mpatches.FancyBboxPatch(
                        (x_start, 0.05),
                        card_w, 0.75,
                        boxstyle="round,pad=0.01",
                        facecolor=colors[i % len(colors)],
                        alpha=0.15,
                        linewidth=2,
                        edgecolor=colors[i % len(colors)],
                    )
                )
                wrapped = textwrap.fill(stat, width=22)
                ax_stats.text(
                    x_start + card_w / 2,
                    0.42,
                    wrapped,
                    ha="center", va="center",
                    fontsize=10,
                    color=PALETTE["dark"],
                    multialignment="center",
                )

        # ── Search Result Bar Chart ───────────────────────────────────────────
        if search_results:
            top_n = search_results[:6]
            labels = [r.title[:20] + "…" if len(r.title) > 20 else r.title for r in top_n]
            values = list(range(len(top_n), 0, -1))  # relevance score by position

            ax_bar = fig.add_axes([0.08, 0.05, 0.88, 0.35])
            ax_bar.set_facecolor(PALETTE["light_gray"])
            bar_colors = [PALETTE["primary"]] * len(values)
            bars = ax_bar.barh(labels, values, color=bar_colors, height=0.6)
            ax_bar.set_xlabel("検索順位スコア（高いほど上位）", fontsize=9, color=PALETTE["gray"])
            ax_bar.set_title("上位検索結果", fontsize=11, fontweight="bold", color=PALETTE["dark"])
            ax_bar.tick_params(axis="y", labelsize=9)
            ax_bar.tick_params(axis="x", labelsize=8)
            ax_bar.spines["top"].set_visible(False)
            ax_bar.spines["right"].set_visible(False)
            for bar, val in zip(bars, values):
                ax_bar.text(
                    val + 0.05,
                    bar.get_y() + bar.get_height() / 2,
                    f"#{len(values) - val + 1}",
                    va="center", fontsize=8, color=PALETTE["gray"],
                )
        else:
            # Concept text placeholder
            ax_concept = fig.add_axes([0.05, 0.05, 0.9, 0.35])
            ax_concept.axis("off")
            ax_concept.text(
                0.5, 0.5,
                image_concept,
                ha="center", va="center",
                fontsize=12, color=PALETTE["gray"],
                style="italic",
                wrap=True,
            )

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_platform = re.sub(r"[^\w]", "_", platform)
        out_path = self._out_dir / f"infographic_{safe_platform}_{ts}.png"
        plt.savefig(out_path, dpi=150, bbox_inches="tight", facecolor=PALETTE["bg"])
        plt.close(fig)
        return out_path

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _platform_color(self, platform: str) -> str:
        mapping = {
            "Twitter/X": "#000000",
            "Instagram": "#C13584",
            "LinkedIn": "#0A66C2",
            "Facebook": "#1877F2",
        }
        for key, color in mapping.items():
            if key.lower() in platform.lower():
                return color
        return PALETTE["primary"]

    def _get_font_path(self) -> str | None:
        """Return file path for a Japanese-capable TTF font, or None."""
        search_paths = [
            "/usr/share/fonts/truetype/noto",
            "/usr/share/fonts/truetype/ipafont-gothic",
            "/usr/share/fonts/truetype/vlgothic",
            "/usr/share/fonts/opentype/noto",
        ]
        extensions = [".ttf", ".otf"]
        for dir_path in search_paths:
            p = Path(dir_path)
            if p.exists():
                for ext in extensions:
                    candidates = list(p.glob(f"*{ext}"))
                    if candidates:
                        return str(candidates[0])
        return None
