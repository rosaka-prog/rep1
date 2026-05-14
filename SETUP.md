# セットアップガイド

## 必要なAPIキー

| サービス | 取得先 | 用途 |
|---|---|---|
| SerpAPI または Google Custom Search | serpapi.com / GCP Console | Web検索 |
| Anthropic API | console.anthropic.com | コンテンツ生成 |
| Google Service Account | GCP Console | Googleシート書き込み |

---

## 手順

### 1. 依存パッケージのインストール

```bash
pip install -r requirements.txt
```

### 2. 環境変数の設定

```bash
cp .env.example .env
# .env をエディタで開いてAPIキーを入力
```

### 3. Google Sheets 認証の設定（2択）

#### A) サービスアカウント（推奨・本番向け）

1. [GCP Console](https://console.cloud.google.com/) でプロジェクトを作成
2. **Google Sheets API** と **Google Drive API** を有効化
3. 「IAMと管理」→「サービスアカウント」からアカウント作成
4. JSONキーをダウンロードして `credentials/service_account.json` に配置
5. 使用するGoogleシートをサービスアカウントのメールアドレスと共有

#### B) OAuth2（ローカル開発向け）

1. GCP Console で OAuth 2.0 クライアントIDを作成（種類: デスクトップアプリ）
2. JSONを `credentials/client_secret.json` に配置
3. `.env` で `GOOGLE_AUTH_METHOD=oauth` に設定
4. 初回実行時にブラウザが開き認証を求められます

---

## 実行例

```bash
# 基本的な使い方
python main.py --query "生成AI 最新トレンド 2025"

# 企業情報を含めた提案書生成
python main.py \
  --query "DX推進 中小企業" \
  --company "株式会社Example / 製造業 / 従業員300名 / 目標: 工場DX" \
  --num 15

# SNSコンテンツのみ（提案書スキップ）
python main.py --query "サステナビリティ" --skip-proposal

# Googleシートへの書き込みをスキップ（ローカルファイルのみ）
python main.py --query "メタバース ビジネス活用" --no-sheets

# 特定プラットフォームのみ
python main.py --query "AI 採用活用" --platforms "LinkedIn,Twitter/X"
```

---

## Search-to-Sheets Agent（検索→シート追記エージェント）

Claude API のツールユース機能を使ったエージェントが、指定KWでWeb検索を実行してGoogleシートに自動追記します。

```bash
# 単一キーワード
python search_sheets_agent.py --query "生成AI 2025"

# 複数キーワード（カンマ区切り）
python search_sheets_agent.py --queries "生成AI,ChatGPT活用,LLM ビジネス"

# キーワードをファイルから読み込む（1行1KW）
python search_sheets_agent.py --queries-file keywords.txt

# 取得件数を変更（デフォルト10件）
python search_sheets_agent.py --query "DX推進" --num 20

# 定期実行（60分ごとに繰り返す）
python search_sheets_agent.py --queries "AI トレンド" --interval 60

# Googleシートへの書き込みをスキップ（検索結果のみ表示）
python search_sheets_agent.py --query "量子コンピュータ" --no-sheets
```

### エージェントの動作フロー

```
ユーザー指定KW
    ↓
Claude (tool_use)
    ├─ web_searchツール呼び出し → WebSearcher (SerpAPI / Google CSE)
    └─ write_to_sheetsツール呼び出し → SheetsWriter (gspread)
    ↓
Googleシート「検索結果」シートに追記
```

---

## 出力物

実行後、`output/` ディレクトリに以下が生成されます：

| ファイル | 内容 |
|---|---|
| `sns_card_<platform>_<timestamp>.png` | SNSカード画像（1200×630px） |
| `infographic_<platform>_<timestamp>.png` | インフォグラフィック（検索データ可視化） |
| `proposal_<timestamp>.docx` | 戦略提案書（Word形式） |
| `proposal_<timestamp>.pdf` | 戦略提案書（PDF形式） |

Googleスプレッドシートには以下の3シートが作成・更新されます：

| シート名 | 内容 |
|---|---|
| 検索結果 | Web検索で取得した生データ |
| SNS投稿文 | 各プラットフォームの投稿文・ハッシュタグ |
| 戦略提案 | 提案書の各セクション内容 |
