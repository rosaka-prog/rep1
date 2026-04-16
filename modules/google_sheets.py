"""
Google Sheets integration module.

Writes search results, SNS posts, and proposal summaries to a Google Spreadsheet.

Authentication options (set GOOGLE_AUTH_METHOD in .env):
  - "service_account"  → uses credentials/service_account.json
  - "oauth"            → opens browser OAuth flow (suitable for local dev)

Usage:
    from modules.google_sheets import SheetsWriter
    writer = SheetsWriter()
    writer.write_search_results(results, query="AI トレンド 2025")
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import gspread
from google.oauth2.service_account import Credentials
from google.oauth2 import credentials as oauth2_credentials
from google_auth_oauthlib.flow import InstalledAppFlow

import config
from modules.web_search import SearchResult

SCOPES = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

# Header definitions
SEARCH_HEADERS = [
    "取得日時",
    "検索クエリ",
    "順位",
    "タイトル",
    "URL",
    "スニペット",
    "ソース",
    "公開日",
]

SNS_HEADERS = [
    "作成日時",
    "検索クエリ",
    "プラットフォーム",
    "投稿文",
    "ハッシュタグ",
    "画像ファイル",
    "インフォグラフィック",
]

PROPOSAL_HEADERS = [
    "作成日時",
    "検索クエリ",
    "セクション",
    "内容",
]


class SheetsWriter:
    """Write content to a Google Spreadsheet."""

    def __init__(self):
        self._gc = self._authenticate()
        self._spreadsheet = self._open_spreadsheet()

    # ── Authentication ────────────────────────────────────────────────────────

    def _authenticate(self) -> gspread.Client:
        if config.GOOGLE_AUTH_METHOD == "oauth":
            return self._auth_oauth()
        return self._auth_service_account()

    def _auth_service_account(self) -> gspread.Client:
        cred_path = Path(config.GOOGLE_SERVICE_ACCOUNT_JSON)
        if not cred_path.exists():
            raise FileNotFoundError(
                f"サービスアカウントJSONが見つかりません: {cred_path}\n"
                "credentials/service_account.json を配置するか、"
                "GOOGLE_AUTH_METHOD=oauth に変更してください。"
            )
        creds = Credentials.from_service_account_file(str(cred_path), scopes=SCOPES)
        return gspread.authorize(creds)

    def _auth_oauth(self) -> gspread.Client:
        token_file = config.CREDENTIALS_DIR / "token.json"
        client_secret = config.CREDENTIALS_DIR / "client_secret.json"

        if token_file.exists():
            creds = oauth2_credentials.Credentials.from_authorized_user_file(
                str(token_file), SCOPES
            )
            if creds and creds.valid:
                return gspread.authorize(creds)

        if not client_secret.exists():
            raise FileNotFoundError(
                f"OAuth クライアントシークレットが見つかりません: {client_secret}"
            )

        flow = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES)
        creds = flow.run_local_server(port=0)
        token_file.write_text(creds.to_json())
        return gspread.authorize(creds)

    # ── Spreadsheet access ────────────────────────────────────────────────────

    def _open_spreadsheet(self) -> gspread.Spreadsheet:
        if config.GOOGLE_SPREADSHEET_ID:
            return self._gc.open_by_key(config.GOOGLE_SPREADSHEET_ID)
        # Create a new spreadsheet if no ID provided
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        ss = self._gc.create(f"WebSearch_ContentGenerator_{ts}")
        print(f"[Sheets] 新しいスプレッドシートを作成しました: {ss.url}")
        return ss

    def _get_or_create_sheet(self, title: str, headers: list[str]) -> gspread.Worksheet:
        try:
            ws = self._spreadsheet.worksheet(title)
        except gspread.WorksheetNotFound:
            ws = self._spreadsheet.add_worksheet(title=title, rows=1000, cols=len(headers))
            ws.append_row(headers, value_input_option="USER_ENTERED")
        return ws

    # ── Public write methods ──────────────────────────────────────────────────

    def write_search_results(
        self, results: list[SearchResult], query: str
    ) -> gspread.Worksheet:
        """Append search results to the '検索結果' sheet."""
        ws = self._get_or_create_sheet(config.SHEET_SEARCH_RESULTS, SEARCH_HEADERS)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        rows = [
            [
                now,
                query,
                r.position,
                r.title,
                r.url,
                r.snippet,
                r.source,
                r.published_date,
            ]
            for r in results
        ]
        ws.append_rows(rows, value_input_option="USER_ENTERED")
        print(f"[Sheets] 検索結果 {len(rows)} 件を書き込みました → シート: {config.SHEET_SEARCH_RESULTS}")
        return ws

    def write_sns_posts(
        self,
        posts: list[dict[str, Any]],
        query: str,
    ) -> gspread.Worksheet:
        """
        Append SNS posts to the 'SNS投稿文' sheet.

        Each post dict should have keys:
            platform, text, hashtags, image_file, infographic_file
        """
        ws = self._get_or_create_sheet(config.SHEET_SNS_POSTS, SNS_HEADERS)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        rows = [
            [
                now,
                query,
                p.get("platform", ""),
                p.get("text", ""),
                p.get("hashtags", ""),
                p.get("image_file", ""),
                p.get("infographic_file", ""),
            ]
            for p in posts
        ]
        ws.append_rows(rows, value_input_option="USER_ENTERED")
        print(f"[Sheets] SNS投稿文 {len(rows)} 件を書き込みました → シート: {config.SHEET_SNS_POSTS}")
        return ws

    def write_proposal_sections(
        self,
        sections: list[dict[str, str]],
        query: str,
    ) -> gspread.Worksheet:
        """
        Append proposal sections to the '戦略提案' sheet.

        Each section dict should have keys: section, content
        """
        ws = self._get_or_create_sheet(config.SHEET_PROPOSAL, PROPOSAL_HEADERS)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        rows = [
            [now, query, s.get("section", ""), s.get("content", "")]
            for s in sections
        ]
        ws.append_rows(rows, value_input_option="USER_ENTERED")
        print(f"[Sheets] 戦略提案 {len(rows)} セクションを書き込みました → シート: {config.SHEET_PROPOSAL}")
        return ws

    @property
    def spreadsheet_url(self) -> str:
        return self._spreadsheet.url
