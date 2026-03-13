# MixTeach

リファレンス音源とユーザーのミックスを音響特徴量で比較分析し、AIがプロのミキシングエンジニアの視点で差分と改善提案を提供するWebアプリケーション。

## 機能

- **5軸の音響分析**: EQ（7バンド）、ダイナミクス（LUFS/クレストファクター）、トランジェント（オンセット検出）、ステレオ（M/S比/相関）、音色（MFCC/スペクトラルコントラスト）
- **楽曲自動識別**: AcoustID + MusicBrainz によるフィンガープリント
- **AIレポート生成**: LiteLLM経由でOpenRouter/Anthropic/OpenAI等のLLMが自然言語で改善提案を生成
- **リアルタイムメーター**: Web Audio API + AudioWorklet によるスペクトラム/M/S/RMSメーター
- **波形表示**: wavesurfer.js による再生・シーク
- **分析履歴**: 過去の分析結果をアーカイブ・再閲覧

## 技術スタック

| レイヤー | 技術 |
|---------|------|
| フロントエンド | Next.js 15 (React) / TailwindCSS / D3.js / wavesurfer.js |
| APIサーバー | FastAPI (Python 3.12) |
| 音声解析 | librosa / pyloudnorm / scipy |
| 楽曲識別 | pyacoustid / musicbrainzngs |
| AI | LiteLLM (プロバイダー差し替え可能) |
| DB | SQLite (WALモード) |
| デプロイ | Docker |

## クイックスタート（Docker）

```bash
# 1. リポジトリをクローン
git clone <repository-url>
cd mix-teach

# 2. 環境変数を設定
cp .env.example .env
# .env を編集して API キーを入力

# 3. 起動
docker compose up -d

# 4. ブラウザでアクセス
# フロントエンド: http://localhost:3000
# バックエンドAPI: http://localhost:8000
```

## ローカル開発

### 前提条件

- Python 3.12+
- Node.js 22+
- chromaprint (`brew install chromaprint`)
- ffmpeg (`brew install ffmpeg`)

### バックエンド

```bash
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"

# テスト実行
.venv/bin/python -m pytest tests/ -v

# サーバー起動
.venv/bin/uvicorn main:create_app --factory --port 8000 --reload
```

### フロントエンド

```bash
cd frontend
npm install

# 開発サーバー起動
npm run dev
```

http://localhost:3000 でアクセス。バックエンドは http://localhost:8000 で動作している必要があります。

## 環境変数

| 変数名 | 説明 | 必須 |
|--------|------|------|
| `OPENROUTER_API_KEY` | OpenRouter APIキー（AI レポート生成） | はい |
| `ACOUSTID_API_KEY` | AcoustID APIキー（楽曲識別） | はい |
| `LLM_MODEL` | 使用するLLMモデル（デフォルト: `openrouter/anthropic/claude-sonnet-4`） | いいえ |
| `UPLOAD_DIR` | アップロードファイル保存先 | いいえ |
| `DATABASE_PATH` | SQLiteデータベースパス | いいえ |

APIキーの取得先:
- OpenRouter: https://openrouter.ai/keys
- AcoustID: https://acoustid.org/api-key

## プロジェクト構成

```
mix-teach/
├── backend/                  # FastAPI (Python)
│   ├── features/             #   音響特徴量抽出（spectral, dynamics, loudness, transients, stereo）
│   ├── services/             #   ビジネスロジック（analyzer, fingerprint, ai_report）
│   ├── routers/              #   APIエンドポイント（upload, references, analyze, reports, settings）
│   ├── db/                   #   SQLiteデータベース
│   ├── tests/                #   テスト（73件）
│   ├── main.py               #   FastAPIアプリケーション
│   └── config.py             #   設定
├── frontend/                 # Next.js (React)
│   └── src/
│       ├── app/              #   ページ（分析, 履歴, 設定）
│       ├── components/       #   UIコンポーネント
│       ├── hooks/            #   Web Audio APIフック
│       ├── lib/              #   APIクライアント, AudioWorklet
│       └── types/            #   TypeScript型定義
├── docs/                     # 設計ドキュメント
├── docker-compose.yml
└── .env.example
```

## API エンドポイント

| Method | Path | 概要 |
|--------|------|------|
| POST | /api/upload | 音声ファイルアップロード |
| GET | /api/references | リファレンス一覧 |
| GET | /api/references/{id} | リファレンス詳細 |
| DELETE | /api/references/{id} | リファレンス削除 |
| POST | /api/analyze | 分析開始 |
| GET | /api/analyze/{id} | 分析結果取得 |
| GET | /api/reports | レポート一覧 |
| GET | /api/reports/{id} | レポート詳細 |
| GET | /api/settings | AI設定取得 |
| PUT | /api/settings | AI設定変更 |

## テスト

```bash
cd backend
.venv/bin/python -m pytest tests/ -v
```

73件のテスト:
- **特徴量抽出** (28件): 各モジュールの入出力契約
- **データベース** (8件): CRUD操作
- **オーケストレーター** (8件): 特徴量抽出の統合・エラーハンドリング
- **楽曲識別** (5件): AcoustID/MusicBrainz連携（モック）
- **AIレポート** (7件): LLM呼び出し・リトライ（モック）
- **API** (14件): エンドポイントの HTTP 契約
- **E2E** (3件): アップロード→分析→レポートの全フロー

## 使い方

1. **リファレンス音源をアップロード** - ドラッグ&ドロップまたはファイル選択。AcoustIDで楽曲が自動識別されます
2. **インプット音源をアップロード** - 比較したい自分のミックスをアップロード
3. **分析開始** - 5軸の特徴量を抽出し、リファレンスとの差分を算出
4. **AIレポート** - LLMが差分データを元にプロの視点で改善提案を生成
5. **結果確認** - EQバンド比較チャート、ダイナミクス比較、ステレオ比較、AIレポートを確認

## ライセンス

MIT
