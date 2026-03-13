# MixTeach - アーキテクチャ設計書

作成日: 2026-03-11
更新日: 2026-03-11

---

## 1. プロダクト概要

**MixTeach** は、リファレンス音源とユーザーのミックスを音響特徴量で比較分析し、AIがプロのミキシングエンジニアの視点で差分と改善提案を提供するWebアプリケーション。

### 1.1 コアコンセプト

- リファレンス音源の音響的特徴を定量化し、ユーザーのミックスとの差分を可視化
- EQ、ダイナミクス、トランジェント、ステレオイメージ、ラウドネスの5軸で分析
- AIによる自然言語レポートで具体的な改善アクションを提示（プロバイダー/モデル差し替え可能）
- まず2mix同士の比較から実装。stem分析は将来対応
- リファレンス楽曲は音声フィンガープリント（AcoustID）で自動識別し、AIがバックグラウンド（ジャンル、影響、文化的コンテキスト）を調査・言語化
- 再生中のリアルタイムスペクトラム、M/S、RMSメーター表示

### 1.2 ターゲットユーザー

- ミキシングを学習中のプロデューサー/エンジニア
- 自分のミックスを客観的に評価したい制作者
- 特定のジャンルのミックス特徴を理解したい人

### 1.3 設計方針

- **Python統一**: バックエンドもオーディオ解析も1言語で完結（依存を最小化）
- **AIプロバイダー非依存**: LiteLLM経由でOpenRouter/Anthropic/OpenAI等を環境変数で切り替え
- **シンプルデプロイ**: Docker対応、最小限の依存

---

## 2. システムアーキテクチャ

```
┌─────────────────────────────────────────────────────────────┐
│                   Frontend (Next.js / React)                 │
│  ┌──────────┐  ┌──────────────┐  ┌────────────────────────┐ │
│  │ Upload   │  │ Waveform     │  │ Analysis Report        │ │
│  │ (drag&   │  │ (wavesurfer) │  │ (charts + AI text)     │ │
│  │  drop)   │  │              │  │                        │ │
│  └──────────┘  └──────────────┘  └────────────────────────┘ │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Real-time Meters (Web Audio API + AudioWorklet)      │   │
│  │ Spectrum / M/S / RMS                                 │   │
│  └──────────────────────────────────────────────────────┘   │
└───────────────────────┬─────────────────────────────────────┘
                        │ REST API / WebSocket
┌───────────────────────┴─────────────────────────────────────┐
│                  API Server (FastAPI / Python)                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────────┐  │
│  │ Upload   │  │ Analysis │  │Reference │  │ Fingerprint│  │
│  │ Handler  │  │ Router   │  │ Manager  │  │ (AcoustID) │  │
│  └──────────┘  └──────────┘  └──────────┘  └────────────┘  │
│                       │                                      │
│  ┌────────────────────┴──────────────────────────────────┐  │
│  │          Audio Analysis Engine                         │  │
│  │  librosa / essentia / pyloudnorm / pyacoustid          │  │
│  └───────────────────────────────────────────────────────┘  │
│                       │                                      │
│              ┌────────┴────────┐                             │
│              │   SQLite (WAL)  │                             │
│              └─────────────────┘                             │
└───────────────────────┬─────────────────────────────────────┘
                        │ LiteLLM
┌───────────────────────┴─────────────────────────────────────┐
│          AI Provider (差し替え可能)                           │
│  OpenRouter / Anthropic / OpenAI / Google / etc.             │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ 特徴量JSON → 自然言語ミックスレポート生成               │   │
│  │ リファレンス楽曲のバックグラウンド調査 (Web検索含む)      │   │
│  │ Structured Outputs for type-safe results              │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. 技術スタック

| レイヤー | 技術 | 理由 |
|---------|------|------|
| フロントエンド | **Next.js 15 (React)** | エコシステムの充実、情報量の多さ |
| 波形表示 | **wavesurfer.js** | シンプルなプレイヤー+波形、プラグインが豊富 |
| リアルタイムメーター | **Web Audio API** + **AudioWorklet** | Spectrum/M/S/RMS のリアルタイム描画 |
| チャート | **D3.js** | スペクトル・EQカーブ・ダイナミクスの可視化 |
| APIサーバー | **FastAPI** (Python) | 非同期、WebSocket対応、Pydanticバリデーション |
| 音声解析 | **librosa** + **essentia** + **pyloudnorm** | 音声分析ライブラリが最も充実 |
| 楽曲識別 | **pyacoustid** + **musicbrainzngs** | AcoustID + MusicBrainz で楽曲名・アーティスト自動取得 |
| DB | **SQLite** (WALモード) | 認証不要のローカルアプリに最適、依存なし |
| AI | **LiteLLM** | プロバイダー/モデルを環境変数で差し替え可能 |
| デプロイ | **Docker** | Mac/Linux 両対応、依存の封じ込め |

---

## 4. データフロー

### 4.1 リファレンス登録フロー

```
1. ユーザーがリファレンス音源をアップロード
2. FastAPIが音声ファイルをディスクに保存、メタデータをSQLiteに登録
3. pyacoustid で音声フィンガープリント生成 → AcoustID API で楽曲識別
4. musicbrainzngs で MusicBrainz からメタデータ取得（楽曲名、アーティスト、タグ）
5. 音声解析エンジンが特徴量を抽出 → SQLiteに保存
6. LLM にアーティスト・楽曲情報を送信
   → ジャンル、文化的背景、影響を受けた音楽、ミックスの特徴を調査・言語化
7. リファレンス分析結果をDBにキャッシュ（再利用可能）
```

### 4.2 ミックス分析フロー

```
1. ユーザーがインプット音源をアップロード + リファレンスを選択
2. 音声解析エンジンがインプットの特徴量を抽出
3. リファレンスとインプットの差分を算出
4. 差分データをLLMに送信 → 自然言語レポート生成（Structured Outputs）
5. 結果をDBにアーカイブ保存
6. フロントエンドに返却（チャート + テキスト）
```

### 4.3 リアルタイム表示フロー（フロントエンド完結）

```
1. ユーザーが音源を再生開始
2. Web Audio API の AudioContext → AnalyserNode で周波数データ取得
3. AudioWorklet で M/S 変換（L+R → Mid, L-R → Side）
4. requestAnimationFrame ループで Canvas に描画:
   - スペクトラム（周波数帯域ごとのdB）
   - M/S メーター（Mid/Side のRMS比率）
   - RMS メーター（dBFS表示）
```

---

## 5. 分析軸と特徴量

### 5.1 EQ / 周波数バランス

| 帯域名 | 周波数範囲 | 分析内容 |
|--------|-----------|---------|
| Sub | 20-60Hz | サブベースのエネルギー |
| Low | 60-200Hz | ベース・キックの存在感 |
| Low-Mid | 200-500Hz | ウォームさ/マッディさ |
| Mid | 500Hz-2kHz | 楽器のボディ |
| High-Mid | 2-6kHz | プレゼンス・アタック |
| High | 6-12kHz | ブライトネス・ディテール |
| Air | 12-20kHz | エア感・シマー |

**特徴量**: 帯域別RMS(dB), スペクトラルセントロイド, スペクトラルロールオフ, 1/3オクターブ分析

### 5.2 ダイナミクス

| 特徴量 | 意味 |
|--------|------|
| LUFS (Integrated) | 全体のラウドネス |
| LUFS (Short-term max) | 最大瞬間ラウドネス |
| LUFS (Momentary) | 時系列のラウドネス推移 |
| クレストファクター | ピーク/RMS比 → コンプレッション感 |
| ダイナミックレンジ | RMS最大/最小比 |

### 5.3 トランジェント

| 特徴量 | 意味 |
|--------|------|
| オンセット数 | トランジェントの密度 |
| オンセット強度 | アタック感の強さ |
| 平均アタックタイム | 音の立ち上がりの速さ |

### 5.4 ステレオイメージ

| 特徴量 | 意味 |
|--------|------|
| M/S比 (全体) | ステレオ幅 |
| L/R相関係数 | モノ互換性 |
| 帯域別M/S比 | 帯域ごとのステレオ幅 |

### 5.5 音色

| 特徴量 | 意味 |
|--------|------|
| スペクトラルフラットネス | ノイズ的 vs トーナル |
| スペクトラルコントラスト | 帯域間のダイナミクス差 |
| MFCC | 音色の全体的な質感 |

---

## 6. DBスキーマ

```sql
-- 音声ファイル管理
CREATE TABLE audio_files (
    id INTEGER PRIMARY KEY,
    filename TEXT NOT NULL,
    filepath TEXT NOT NULL,
    format TEXT NOT NULL,
    sample_rate INTEGER NOT NULL,
    channels INTEGER NOT NULL,
    duration_sec REAL NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    file_hash TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL,             -- 'reference' or 'input'
    -- フィンガープリントで取得したメタデータ
    acoustid_score REAL,           -- AcoustID 一致度
    musicbrainz_id TEXT,           -- MusicBrainz Recording ID
    track_title TEXT,
    artist_name TEXT,
    album_name TEXT,
    tags TEXT,                     -- MusicBrainz tags (JSON array)
    created_at TEXT DEFAULT (datetime('now'))
);

-- リファレンスの背景分析（AI生成）
CREATE TABLE reference_backgrounds (
    id INTEGER PRIMARY KEY,
    file_id INTEGER NOT NULL REFERENCES audio_files(id),
    genre_analysis TEXT,
    cultural_context TEXT,
    mix_characteristics TEXT,
    model_used TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

-- スペクトル特徴量（バンドごと）
CREATE TABLE spectral_features (
    id INTEGER PRIMARY KEY,
    file_id INTEGER NOT NULL REFERENCES audio_files(id),
    band_name TEXT NOT NULL,
    freq_low_hz REAL NOT NULL,
    freq_high_hz REAL NOT NULL,
    energy_db REAL NOT NULL,
    peak_db REAL NOT NULL
);

-- ダイナミクス特徴量
CREATE TABLE dynamics_features (
    id INTEGER PRIMARY KEY,
    file_id INTEGER NOT NULL REFERENCES audio_files(id),
    rms_db REAL,
    peak_db REAL,
    crest_factor_db REAL,
    dynamic_range_db REAL,
    lufs_integrated REAL,
    lufs_short_term_max REAL
);

-- 全体特徴量（JSON格納 - 可変構造データ用）
CREATE TABLE audio_features (
    id INTEGER PRIMARY KEY,
    file_id INTEGER NOT NULL REFERENCES audio_files(id),
    feature_type TEXT NOT NULL,    -- 'mfcc', 'chroma', 'stereo', 'onset', 'spectral_full'
    data JSON NOT NULL
);

-- 分析セッション
CREATE TABLE analysis_sessions (
    id INTEGER PRIMARY KEY,
    reference_file_id INTEGER NOT NULL REFERENCES audio_files(id),
    input_file_id INTEGER NOT NULL REFERENCES audio_files(id),
    status TEXT DEFAULT 'pending', -- 'pending', 'analyzing', 'completed', 'failed'
    created_at TEXT DEFAULT (datetime('now')),
    completed_at TEXT
);

-- AI分析レポート（アーカイブ）
CREATE TABLE analysis_reports (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES analysis_sessions(id),
    report_text TEXT NOT NULL,
    features_diff JSON,
    eq_recommendations JSON,
    dynamics_recommendations JSON,
    overall_score INTEGER,
    model_used TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX idx_audio_files_hash ON audio_files(file_hash);
CREATE INDEX idx_spectral_file ON spectral_features(file_id);
CREATE INDEX idx_dynamics_file ON dynamics_features(file_id);
CREATE INDEX idx_features_file ON audio_features(file_id);
CREATE INDEX idx_sessions_status ON analysis_sessions(status);
CREATE INDEX idx_reports_session ON analysis_reports(session_id);
```

---

## 7. API設計（概要）

エンドポイント一覧。リクエスト/レスポンスの詳細スキーマは「§15. API設計（詳細）」を参照。

| Method | Path | 概要 |
|--------|------|------|
| POST | /api/upload | 音声ファイルアップロード（フィンガープリント自動実行） |
| GET | /api/references | リファレンス一覧（ページネーション対応） |
| GET | /api/references/{id} | リファレンス詳細（特徴量 + 背景分析含む） |
| DELETE | /api/references/{id} | リファレンス削除 |
| POST | /api/analyze | 分析開始 → 202 Accepted + WebSocket URL |
| GET | /api/analyze/{id} | 分析結果取得 |
| GET | /api/features/{file_id} | 特徴量データ取得（チャート用） |
| GET | /api/reports | 分析レポートアーカイブ一覧 |
| GET | /api/reports/{id} | 分析レポート詳細 |
| GET | /api/settings | AIモデル設定取得 |
| PUT | /api/settings | AIモデル設定変更 |
| WS | /ws/analyze/{id} | 分析進捗リアルタイム通知 |

---

## 8. フロントエンド画面構成

### 8.1 メインページ（分析）

```
┌──────────────────────────────────────────────────┐
│ MixTeach                          [設定] [履歴]   │
├──────────────────────────────────────────────────┤
│                                                   │
│  [Reference]  ドラッグ&ドロップ or ファイル選択      │
│  ┌────────────────────────────────────────────┐   │
│  │ ▶ waveform ▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░         │   │
│  │ 🎵 Artist - Track Name (AcoustID: 95%)     │   │
│  └────────────────────────────────────────────┘   │
│                                                   │
│  [Input]  ドラッグ&ドロップ or ファイル選択          │
│  ┌────────────────────────────────────────────┐   │
│  │ ▶ waveform ▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░         │   │
│  └────────────────────────────────────────────┘   │
│                                                   │
│  ┌──────────────────────────────────────────┐     │
│  │ Real-time Meters (再生中に表示)            │     │
│  │ [Spectrum] [M/S Meter] [RMS/LUFS Meter]  │     │
│  └──────────────────────────────────────────┘     │
│                                                   │
│  [分析開始]                                        │
│                                                   │
├──────────────────────────────────────────────────┤
│  分析結果                                         │
│  ┌─────────┬─────────┬─────────┬──────────┐      │
│  │ EQ      │Dynamics │Transit. │ Stereo   │      │
│  │ ref ██  │ ref ██  │ ref ██  │ ref ██   │      │
│  │ inp ░░  │ inp ░░  │ inp ░░  │ inp ░░   │      │
│  │ diff▓▓  │ diff▓▓  │ diff▓▓  │ diff▓▓   │      │
│  └─────────┴─────────┴─────────┴──────────┘      │
│                                                   │
│  リファレンス背景:                                 │
│  "Charli XCX - 360 はハイパーポップの代表作で..."   │
│                                                   │
│  AI分析レポート:                                   │
│  "リファレンスと比較して、インプットは               │
│   Low-Mid (200-500Hz) が +3.2dB 過剰です。        │
│   808ベースのサチュレーションが不足しています..."    │
│                                                   │
└──────────────────────────────────────────────────┘
```

### 8.2 履歴ページ

- 過去の分析セッション一覧
- 各セッションのレポートを再閲覧
- リファレンス/インプットのファイル名、分析日時、スコア表示

### 8.3 設定ページ

- AIプロバイダー / モデル選択
- APIキー設定
- 分析パラメータ調整

---

## 9. ディレクトリ構成

```
mix-teach/
├── CLAUDE.md
├── docker-compose.yml
├── Dockerfile
├── docs/
│   ├── architecture.md
│   ├── mixing-research.md
│   ├── research-ai-mixing-audio-analysis.md
│   └── tech-research.md
├── frontend/                       # Next.js (React)
│   ├── src/
│   │   ├── app/                    # App Router
│   │   │   ├── page.tsx            # メインページ
│   │   │   ├── history/page.tsx    # 履歴
│   │   │   └── settings/page.tsx   # 設定
│   │   ├── components/
│   │   │   ├── AudioUploader.tsx
│   │   │   ├── WaveformPlayer.tsx
│   │   │   ├── SpectrumMeter.tsx
│   │   │   ├── MSMeter.tsx
│   │   │   ├── RMSMeter.tsx
│   │   │   ├── AnalysisChart.tsx
│   │   │   └── ReportView.tsx
│   │   ├── hooks/
│   │   │   ├── useAudioAnalyser.ts
│   │   │   └── useMidSide.ts
│   │   ├── lib/
│   │   │   ├── api.ts              # FastAPI クライアント
│   │   │   └── audio-worklet/
│   │   │       └── ms-processor.ts # M/S AudioWorklet
│   │   └── types/
│   ├── public/
│   ├── next.config.ts
│   ├── package.json
│   └── tsconfig.json
├── backend/                        # FastAPI (Python)
│   ├── main.py                     # エントリポイント
│   ├── config.py                   # 設定（環境変数）
│   ├── routers/
│   │   ├── upload.py
│   │   ├── references.py
│   │   ├── analyze.py
│   │   ├── reports.py
│   │   └── settings.py
│   ├── services/
│   │   ├── fingerprint.py          # AcoustID + MusicBrainz
│   │   ├── analyzer.py             # 音声解析オーケストレーター
│   │   └── ai_report.py            # LiteLLM でレポート生成
│   ├── features/
│   │   ├── spectral.py
│   │   ├── dynamics.py
│   │   ├── transients.py
│   │   ├── stereo.py
│   │   └── loudness.py
│   ├── db/
│   │   ├── database.py             # SQLite接続
│   │   └── models.py               # Pydanticモデル
│   ├── tests/
│   │   ├── test_features/
│   │   ├── test_fingerprint.py
│   │   └── test_analyzer.py
│   ├── requirements.txt
│   └── pyproject.toml
└── uploads/                        # アップロードされた音声ファイル
```

---

## 10. AI プロバイダー設定

### 環境変数による切り替え

```bash
# .env
LLM_MODEL=openrouter/anthropic/claude-sonnet-4    # デフォルト
# LLM_MODEL=anthropic/claude-sonnet-4             # Anthropic直接
# LLM_MODEL=openai/gpt-4o                         # OpenAI
# LLM_MODEL=openrouter/google/gemini-2.5-pro      # Google via OpenRouter

OPENROUTER_API_KEY=sk-or-...
# ANTHROPIC_API_KEY=sk-ant-...
# OPENAI_API_KEY=sk-...

ACOUSTID_API_KEY=...                               # AcoustID API
```

### LiteLLM による抽象化

```python
from litellm import completion
import os

LLM_MODEL = os.getenv("LLM_MODEL", "openrouter/anthropic/claude-sonnet-4")

def generate_report(features_diff: dict, context: dict) -> str:
    response = completion(
        model=LLM_MODEL,
        messages=[...],
    )
    return response.choices[0].message.content
```

---

## 11. 楽曲識別フロー

```python
# pyacoustid + musicbrainzngs
import acoustid
import musicbrainzngs

def identify_track(filepath: str) -> dict:
    # Returns: {"status": "matched", "score": ..., "title": ..., "artist": ..., "tags": ..., "recording_id": ...}
    #       or {"status": "no_match"}
    #       or {"status": "error", "message": "..."}
    for score, recording_id, title, artist in acoustid.match(API_KEY, filepath):
        if score < 0.5:
            continue
        mb = musicbrainzngs.get_recording_by_id(
            recording_id, includes=["artists", "releases", "tags"]
        )
        return {
            "status": "matched",
            "score": score,
            "title": mb["recording"]["title"],
            "artist": mb["recording"].get("artist-credit-phrase"),
            "tags": [t["name"] for t in mb["recording"].get("tag-list", [])],
        }
    return {"status": "no_match"}
```

依存: `chromaprint` ライブラリ（`brew install chromaprint` / `apt install libchromaprint-tools`）

---

## 12. リアルタイムメーター実装方針

### Spectrum (Web Audio API AnalyserNode)

- `AnalyserNode.getFloatFrequencyData()` で周波数別dB値を取得
- Canvas に帯域カラーコード付きでバー描画
- fftSize: 4096（十分な周波数分解能）

### M/S Meter (AudioWorklet)

- `AudioWorklet` で L/R → Mid/Side 変換
- Mid/Side それぞれの RMS を算出
- 2本のバーメーターで視覚化（Mid=センター音像, Side=広がり）

### RMS Meter

- `AnalyserNode.getFloatTimeDomainData()` から RMS 算出
- dBFS 表示、ピークホールド付き

---

## 13. モジュール間依存関係

### 13.1 バックエンド依存関係図

```
                    main.py (FastAPI app)
                         │
              ┌──────────┼──────────┐
              │          │          │
          routers/   config.py   db/database.py
         ┌──┬──┬──┐               │
         │  │  │  │          db/models.py
    upload│ ref│ analyze│ reports│ settings
         │  │  │  │  │
         └──┴──┼──┴──┘
               │
         services/
    ┌──────────┼──────────┐
    │          │          │
fingerprint  analyzer  ai_report
(AcoustID)   │         (LiteLLM)
    │        │              │
    │   features/           │
    │  ┌──┬──┬──┬──┐       │
    │  │  │  │  │  │       │
    │ spec dyn loud trans stereo
    │  │  │  │  │  │       │
    └──┴──┴──┴──┴──┘       │
         │                  │
    外部ライブラリ          外部API
    ├── librosa            ├── LiteLLM
    ├── essentia           │   ├── OpenRouter
    ├── pyloudnorm         │   ├── Anthropic
    ├── pyacoustid         │   └── OpenAI
    ├── musicbrainzngs     │
    ├── numpy              │
    └── soundfile          │
                           │
                      SQLite (WAL)
```

### 13.2 依存ルール

| ルール | 説明 |
|--------|------|
| **features/ → 外部ライブラリのみ** | features モジュールは DB や API に依存しない。入力は `ndarray + sr`、出力は `dict` |
| **services/ → features/ + 外部API** | services はオーケストレーション層。features を呼び出し、結果を組み立てる |
| **routers/ → services/ + db/** | routers は HTTP の入出力のみ担当。ビジネスロジックは services に委譲 |
| **db/ → 誰にも依存しない** | DB層は Pydantic モデルのみ。他モジュールが db/ を利用する |

### 13.3 フロントエンド依存関係図

```
app/
├── page.tsx ──────────────────┐
├── history/page.tsx ──────┐   │
└── settings/page.tsx ──┐  │   │
                        │  │   │
                    components/
     ┌──────────────────┼──────────────────┐
     │                  │                  │
  AudioUploader    WaveformPlayer    AnalysisChart
  ReportView       SpectrumMeter     MSMeter
                   RMSMeter
     │                  │
     │            hooks/
     │         useAudioAnalyser ──→ Web Audio API (AnalyserNode)
     │         useMidSide ────────→ AudioWorklet (ms-processor)
     │
  lib/api.ts ──→ FastAPI (REST / WebSocket)
```

### 13.4 データ型の流れ

```
features/ モジュール                    services/analyzer.py            services/ai_report.py
┌──────────────┐                     ┌─────────────────┐           ┌──────────────────┐
│ ndarray + sr │ ──→ SpectralResult  │                 │           │                  │
│              │ ──→ DynamicsResult  │ AnalysisResult  │ ──diff──→ │ AnalysisReport   │
│              │ ──→ LoudnessResult ─┤ (all features)  │           │ (LLM generated)  │
│              │ ──→ TransientResult │                 │           │                  │
│              │ ──→ StereoResult   │                 │           │                  │
└──────────────┘                     └────────┬────────┘           └────────┬─────────┘
                                              │                            │
                                              ▼                            ▼
                                         SQLite                       SQLite
                                    (audio_features)              (analysis_reports)
```

---

## 14. エッジケース・異常系の処理

### 13.1 音声ファイル関連

| ケース | 対処 |
|--------|------|
| 不正なファイル（非音声、破損） | librosで読み込み失敗 → HTTP 422 + エラーメッセージ返却 |
| 対応外フォーマット | MIME type + 拡張子チェック → HTTP 415 |
| ファイルサイズ超過（>200MB） | FastAPIの`UploadFile`でストリーミング読み込み、閾値超過時に即中断 → HTTP 413 |
| モノラル音源のステレオ分析 | M/S比=0, L/R相関=1.0 として処理。レポートで「モノラル音源」と明記 |
| 極端に短い音源（<1秒） | LUFS Integrated が計測不能 → 該当項目を `null` で返却、レポートで注記 |
| サンプルレート差異 | librosa.loadのsr=44100で統一リサンプル。元サンプルレートはメタデータに保持 |

### 13.2 楽曲識別（AcoustID）

| ケース | 対処 |
|--------|------|
| AcoustID API接続失敗 | タイムアウト5秒。失敗しても分析は続行。楽曲情報は空で保存 |
| 一致スコアが低い（<0.5） | 楽曲識別失敗として扱う。ユーザーに手入力フォームを表示 |
| AcoustIDに未登録の楽曲 | 同上。手入力でタイトル/アーティストを入力可能にする |
| MusicBrainz API失敗 | AcoustIDの結果（タイトル/アーティスト）のみ使用 |

### 13.3 AI レポート生成

| ケース | 対処 |
|--------|------|
| LLM API接続失敗 | 3回リトライ（exponential backoff: 1s, 3s, 9s）後、エラー返却 |
| LLM APIレート制限 | Retry-After ヘッダーに従い待機 |
| レスポンスのJSON解析失敗 | Structured Outputs使用時は発生しにくいが、fallbackとしてテキスト形式で保存 |
| トークン数超過 | 特徴量JSONを必要最小限に削減してリトライ |

### 13.4 同時リクエスト

| ケース | 対処 |
|--------|------|
| 同一ファイルの重複アップロード | file_hash(SHA-256)で検出、既存レコードを返却 |
| 分析中に同じペアの再分析要求 | 既存セッションのステータスを返却 |

---

## 14. セキュリティ（ローカルアプリ向け最小限）

- アップロードファイル名を UUID に置換（パストラバーサル防止）
- ファイルサイズ制限 200MB をサーバーレベルで強制
- `.env` で APIキー管理、`.gitignore` に追加
- SQLite クエリはパラメータバインディング必須

---

## 15. API設計（詳細）

### 15.1 共通レスポンス形式

```python
# 成功時
{ "data": {...}, "error": null }

# エラー時
{ "data": null, "error": { "code": "INVALID_FORMAT", "message": "..." } }
```

### 15.2 エンドポイント詳細

#### POST /api/upload

リファレンスまたはインプット音源のアップロード。

```python
# Request: multipart/form-data
# - file: UploadFile (音声ファイル, max 200MB)
# - role: str ("reference" | "input")

# Response: 201 Created
class UploadResponse(BaseModel):
    id: int
    filename: str
    format: str
    sample_rate: int
    channels: int
    duration_sec: float
    file_hash: str
    role: str
    # フィンガープリント結果
    fingerprint_status: str  # "matched" | "no_match" | "error" | "skipped"
    track_title: str | None       # fingerprint_status == "matched" の場合のみ
    artist_name: str | None       # fingerprint_status == "matched" の場合のみ
    acoustid_score: float | None  # fingerprint_status == "matched" の場合のみ

# Errors: 413 (ファイルサイズ超過), 415 (非対応フォーマット), 422 (ファイル破損)
```

#### GET /api/references

```python
# Query params: ?page=1&per_page=20&search=artist_name

class ReferenceListResponse(BaseModel):
    items: list[ReferenceItem]
    total: int
    page: int
    per_page: int

class ReferenceItem(BaseModel):
    id: int
    filename: str
    track_title: str | None
    artist_name: str | None
    duration_sec: float
    created_at: str
```

#### GET /api/references/{id}

```python
class ReferenceDetailResponse(BaseModel):
    file: AudioFileDetail
    background: ReferenceBackground | None
    spectral: list[SpectralBand]
    dynamics: DynamicsFeatures
```

#### POST /api/analyze

```python
# Request
class AnalyzeRequest(BaseModel):
    reference_id: int
    input_file: UploadFile  # or input_id: int (既にアップロード済みの場合)

# Response: 202 Accepted
class AnalyzeStartResponse(BaseModel):
    session_id: int
    status: str  # "pending"
    ws_url: str  # WebSocket URL for progress
```

#### GET /api/analyze/{id}

```python
class AnalysisResult(BaseModel):
    session_id: int
    status: str
    reference: AudioFileSummary
    input: AudioFileSummary
    report: AnalysisReport | None

class AnalysisReport(BaseModel):
    report_text: str
    overall_score: int          # 1-100
    eq_analysis: list[EQBandDiff]
    dynamics_summary: str
    transient_summary: str
    stereo_summary: str
    action_items: list[str]

class EQBandDiff(BaseModel):
    band: str                   # "Sub", "Low", etc.
    reference_db: float
    input_db: float
    diff_db: float
    recommendation: str
```

#### GET /api/reports

```python
# Query params: ?page=1&per_page=20

class ReportListItem(BaseModel):
    id: int
    session_id: int
    reference_title: str | None
    input_filename: str
    overall_score: int | None
    model_used: str | None
    created_at: str
```

#### PUT /api/settings

```python
class SettingsUpdate(BaseModel):
    llm_model: str | None       # e.g. "openrouter/anthropic/claude-sonnet-4"
    llm_api_key: str | None     # 更新時のみ送信

class SettingsResponse(BaseModel):
    llm_model: str
    llm_api_key_masked: str     # "sk-or-****...****"
```

### 15.3 WebSocket メッセージ

```python
# Server → Client
class ProgressMessage(BaseModel):
    step: str        # "upload" | "fingerprint" | "features" | "ai_report" | "done" | "error"
    progress: float  # 0.0 ~ 1.0
    message: str     # 人間可読のステータス（"スペクトル分析中..."）
    error: str | None
```

---

## 16. テスト設計（TDDの設計書として）

テストが仕様であり設計。各モジュールは「まずテストを書き、テストを通す実装を書く」の順で開発する。

### テスト方針

- **音響的な正確性はテスト対象外**: 「440Hzのセントロイドが440Hz付近か」のような音響的精度はライブラリ（librosa等）の責務
- **テスト対象**: 各コンポーネントの契約（入出力の型・構造）、エラーハンドリング、コンポーネント間の結合
- レイヤーごとに分離: features → services → routers → E2E

### 16.1 テストデータ（conftest.py fixtures）

最小限の合成音源をfixture化。音響的な性質よりも「正常系/異常系の入力」としての役割。

```python
# backend/tests/conftest.py
import numpy as np
import soundfile as sf
import pytest

@pytest.fixture(scope="session")
def test_audio_dir(tmp_path_factory):
    return tmp_path_factory.mktemp("audio")

@pytest.fixture(scope="session")
def stereo_wav(test_audio_dir):
    """正常なステレオWAV（テスト入力として最低限の音源）"""
    path = test_audio_dir / "stereo.wav"
    sr = 44100
    t = np.linspace(0, 3.0, sr * 3, endpoint=False)
    left = 0.5 * np.sin(2 * np.pi * 440 * t)
    right = 0.4 * np.sin(2 * np.pi * 440 * t)
    sf.write(path, np.column_stack([left, right]), sr)
    return path

@pytest.fixture(scope="session")
def mono_wav(test_audio_dir):
    """モノラルWAV"""
    path = test_audio_dir / "mono.wav"
    sr = 44100
    t = np.linspace(0, 3.0, sr * 3, endpoint=False)
    sf.write(path, 0.5 * np.sin(2 * np.pi * 440 * t), sr)
    return path

@pytest.fixture(scope="session")
def silence_wav(test_audio_dir):
    """無音WAV"""
    path = test_audio_dir / "silence.wav"
    sf.write(path, np.zeros((44100 * 2, 2)), 44100)
    return path

@pytest.fixture(scope="session")
def short_wav(test_audio_dir):
    """極短WAV (100ms)"""
    path = test_audio_dir / "short.wav"
    sr = 44100
    n = int(sr * 0.1)
    t = np.linspace(0, 0.1, n, endpoint=False)
    mono = 0.5 * np.sin(2 * np.pi * 440 * t)
    sf.write(path, np.column_stack([mono, mono]), sr)
    return path

@pytest.fixture
def non_audio_file(tmp_path):
    """音声ではないファイル"""
    path = tmp_path / "fake.txt"
    path.write_text("this is not audio")
    return path

@pytest.fixture
def db(tmp_path):
    """テスト用SQLiteインスタンス（各テスト関数ごとに独立）"""
    from db.database import Database
    return Database(tmp_path / "test.db")

@pytest.fixture
def client(db, mocker):
    """FastAPI TestClient（DBをテスト用に差し替え）"""
    from fastapi.testclient import TestClient
    from main import create_app
    mocker.patch("main.get_db", return_value=db)
    return TestClient(create_app())
```

### 16.2 単体テスト: features/ 各モジュールの契約

各featureモジュールの責務は「ndarray + sr を受け取り、決まった構造のdictを返す」。
テストは**出力の構造・型・エッジケースでのエラーハンドリング**を検証する。

```python
# backend/tests/test_features/test_spectral.py

class TestExtractSpectralContract:
    """extract_spectral の入出力契約"""

    def test_returns_required_keys(self, stereo_wav):
        """必須キーが全て含まれる"""
        result = extract_spectral(stereo_wav)
        assert "centroid_hz" in result
        assert "rolloff_hz" in result
        assert "bands" in result

    def test_bands_has_all_7_bands(self, stereo_wav):
        """7バンドすべてが bands に含まれる"""
        result = extract_spectral(stereo_wav)
        expected = {"sub", "low", "low_mid", "mid", "high_mid", "high", "air"}
        assert set(result["bands"].keys()) == expected

    def test_each_band_has_energy_and_peak(self, stereo_wav):
        """各バンドが energy_db, peak_db を持つ"""
        result = extract_spectral(stereo_wav)
        for band_data in result["bands"].values():
            assert "energy_db" in band_data
            assert "peak_db" in band_data
            assert isinstance(band_data["energy_db"], (float, int, type(None)))

    def test_mono_input_returns_same_structure(self, mono_wav):
        """モノラル入力でもステレオと同じ構造を返す"""
        result = extract_spectral(mono_wav)
        assert "bands" in result
        assert len(result["bands"]) == 7

    def test_silence_doesnt_raise(self, silence_wav):
        """無音入力でも例外を投げない"""
        result = extract_spectral(silence_wav)
        assert result is not None

    def test_short_input_doesnt_raise(self, short_wav):
        """100ms入力でも例外を投げない"""
        result = extract_spectral(short_wav)
        assert result is not None
```

```python
# backend/tests/test_features/test_dynamics.py

class TestExtractDynamicsContract:
    """extract_dynamics の入出力契約"""

    def test_returns_required_keys(self, stereo_wav):
        result = extract_dynamics(stereo_wav)
        for key in ["rms_db", "peak_db", "crest_factor_db", "dynamic_range_db"]:
            assert key in result

    def test_values_are_numeric_or_none(self, stereo_wav):
        """全値が float, int, or None"""
        result = extract_dynamics(stereo_wav)
        for v in result.values():
            assert isinstance(v, (float, int, type(None)))

    def test_silence_returns_none_for_derived_values(self, silence_wav):
        """無音 → クレストファクター等の導出値は None"""
        result = extract_dynamics(silence_wav)
        assert result["crest_factor_db"] is None

    def test_mono_input_works(self, mono_wav):
        result = extract_dynamics(mono_wav)
        assert "rms_db" in result

    def test_short_input_works(self, short_wav):
        result = extract_dynamics(short_wav)
        assert result is not None
```

```python
# backend/tests/test_features/test_loudness.py

class TestExtractLoudnessContract:
    """extract_loudness の入出力契約"""

    def test_returns_required_keys(self, stereo_wav):
        result = extract_loudness(stereo_wav)
        assert "lufs_integrated" in result
        assert "lufs_short_term_max" in result

    def test_lufs_is_float_or_none(self, stereo_wav):
        result = extract_loudness(stereo_wav)
        assert isinstance(result["lufs_integrated"], (float, type(None)))

    def test_silence_integrated_is_none(self, silence_wav):
        """無音 → integrated LUFS は None"""
        result = extract_loudness(silence_wav)
        assert result["lufs_integrated"] is None

    def test_short_file_short_term_is_none(self, short_wav):
        """100ms → short-term LUFS は計算不能で None"""
        result = extract_loudness(short_wav)
        assert result["lufs_short_term_max"] is None

    def test_mono_input_works(self, mono_wav):
        result = extract_loudness(mono_wav)
        assert result["lufs_integrated"] is not None
```

```python
# backend/tests/test_features/test_transients.py

class TestExtractTransientsContract:
    """extract_transients の入出力契約"""

    def test_returns_required_keys(self, stereo_wav):
        result = extract_transients(stereo_wav)
        assert "onset_count" in result
        assert "onset_times_sec" in result
        assert "mean_onset_strength" in result

    def test_onset_count_is_int(self, stereo_wav):
        result = extract_transients(stereo_wav)
        assert isinstance(result["onset_count"], int)

    def test_onset_times_is_list(self, stereo_wav):
        result = extract_transients(stereo_wav)
        assert isinstance(result["onset_times_sec"], list)

    def test_onset_count_matches_times_length(self, stereo_wav):
        """onset_count と onset_times_sec の長さが一致"""
        result = extract_transients(stereo_wav)
        assert result["onset_count"] == len(result["onset_times_sec"])

    def test_silence_zero_onsets(self, silence_wav):
        result = extract_transients(silence_wav)
        assert result["onset_count"] == 0
        assert result["onset_times_sec"] == []

    def test_mono_input_works(self, mono_wav):
        result = extract_transients(mono_wav)
        assert "onset_count" in result
```

```python
# backend/tests/test_features/test_stereo.py

class TestExtractStereoContract:
    """extract_stereo の入出力契約"""

    def test_returns_required_keys(self, stereo_wav):
        result = extract_stereo(stereo_wav)
        assert "ms_ratio" in result
        assert "correlation" in result
        assert "band_ms_ratio" in result

    def test_band_ms_ratio_has_7_bands(self, stereo_wav):
        result = extract_stereo(stereo_wav)
        assert len(result["band_ms_ratio"]) == 7

    def test_correlation_in_valid_range(self, stereo_wav):
        """相関係数は -1.0 〜 1.0"""
        result = extract_stereo(stereo_wav)
        assert -1.0 <= result["correlation"] <= 1.0

    def test_ms_ratio_non_negative(self, stereo_wav):
        """M/S比は 0 以上"""
        result = extract_stereo(stereo_wav)
        assert result["ms_ratio"] >= 0

    def test_mono_input_returns_mono_defaults(self, mono_wav):
        """モノラル → ms_ratio=0, correlation=1.0"""
        result = extract_stereo(mono_wav)
        assert result["ms_ratio"] == 0
        assert result["correlation"] == 1.0

    def test_silence_doesnt_raise(self, silence_wav):
        result = extract_stereo(silence_wav)
        assert result is not None
```

### 16.3 単体テスト: services/analyzer.py（オーケストレーション）

```python
# backend/tests/test_analyzer.py

class TestAnalyzeFile:
    """analyze_file: ファイルパス → 全特徴量dict"""

    def test_calls_all_feature_extractors(self, mocker, stereo_wav):
        """5つの feature 関数すべてが呼ばれる"""
        spies = {
            "spectral": mocker.patch("features.spectral.extract_spectral", return_value={}),
            "dynamics": mocker.patch("features.dynamics.extract_dynamics", return_value={}),
            "loudness": mocker.patch("features.loudness.extract_loudness", return_value={}),
            "transients": mocker.patch("features.transients.extract_transients", return_value={}),
            "stereo": mocker.patch("features.stereo.extract_stereo", return_value={}),
        }
        analyze_file(stereo_wav)
        for spy in spies.values():
            spy.assert_called_once()

    def test_returns_all_5_categories(self, mocker, stereo_wav):
        """結果に5カテゴリすべてのキーが含まれる"""
        for mod in ["spectral", "dynamics", "loudness", "transients", "stereo"]:
            mocker.patch(f"features.{mod}.extract_{mod}", return_value={"dummy": 1})
        result = analyze_file(stereo_wav)
        assert set(result.keys()) == {"spectral", "dynamics", "loudness", "transients", "stereo"}

    def test_one_extractor_fails_others_still_run(self, mocker, stereo_wav):
        """1つのfeatureが例外 → 他は正常実行、失敗分はエラー情報を含む"""
        mocker.patch("features.spectral.extract_spectral", side_effect=Exception("boom"))
        mocker.patch("features.dynamics.extract_dynamics", return_value={"ok": True})
        mocker.patch("features.loudness.extract_loudness", return_value={"ok": True})
        mocker.patch("features.transients.extract_transients", return_value={"ok": True})
        mocker.patch("features.stereo.extract_stereo", return_value={"ok": True})
        result = analyze_file(stereo_wav)
        assert result["spectral"] is None or "error" in result["spectral"]
        assert result["dynamics"]["ok"] is True

    def test_loads_audio_once_and_passes_to_all(self, mocker, stereo_wav):
        """音声ファイルの読み込みは1回のみ（各featureにndarray+srを渡す）"""
        load_spy = mocker.patch("librosa.load", return_value=(np.zeros(44100), 44100))
        for mod in ["spectral", "dynamics", "loudness", "transients", "stereo"]:
            mocker.patch(f"features.{mod}.extract_{mod}", return_value={})
        analyze_file(stereo_wav)
        load_spy.assert_called_once()

class TestCalculateDiff:
    """calculate_diff: 2つの特徴量dict → 差分dict"""

    def test_returns_spectral_diff_for_each_band(self):
        """帯域別の差分が7バンド分返る"""
        ref = {"spectral": {"bands": {b: {"energy_db": -10} for b in ["sub","low","low_mid","mid","high_mid","high","air"]}}}
        inp = {"spectral": {"bands": {b: {"energy_db": -8} for b in ["sub","low","low_mid","mid","high_mid","high","air"]}}}
        diff = calculate_diff(ref, inp)
        assert len(diff["spectral_diff"]) == 7

    def test_diff_db_is_input_minus_reference(self):
        """diff_db = input - reference"""
        ref = {"spectral": {"bands": {"sub": {"energy_db": -12}}}, "dynamics": {"crest_factor_db": 5}}
        inp = {"spectral": {"bands": {"sub": {"energy_db": -9}}}, "dynamics": {"crest_factor_db": 3}}
        diff = calculate_diff(ref, inp)
        sub_diff = next(b for b in diff["spectral_diff"] if b["band"] == "sub")
        assert sub_diff["diff_db"] == pytest.approx(3.0)

    def test_handles_none_values(self):
        """片方がNoneのフィールド → diffもNone"""
        ref = {"dynamics": {"crest_factor_db": None}}
        inp = {"dynamics": {"crest_factor_db": 5}}
        diff = calculate_diff(ref, inp)
        assert diff["crest_factor_diff_db"] is None

    def test_identical_inputs_zero_diff(self):
        """同一データ → 全diff=0"""
        data = {"spectral": {"bands": {"sub": {"energy_db": -10}}}, "dynamics": {"crest_factor_db": 3}}
        diff = calculate_diff(data, data)
        assert diff["spectral_diff"][0]["diff_db"] == 0
        assert diff["crest_factor_diff_db"] == 0
```

### 16.4 単体テスト: services/fingerprint.py（外部API結合）

```python
# backend/tests/test_fingerprint.py

class TestIdentifyTrack:
    """identify_track: 外部API（AcoustID + MusicBrainz）との結合"""

    def test_success_returns_metadata(self, mocker):
        """正常マッチ → title, artist, score, tags"""
        mocker.patch("acoustid.match", return_value=[
            (0.95, "rec-123", "Track", "Artist")
        ])
        mocker.patch("musicbrainzngs.get_recording_by_id", return_value={
            "recording": {"title": "Track", "artist-credit-phrase": "Artist", "tag-list": [{"name": "pop"}]}
        })
        result = identify_track("/any.wav")
        assert result["title"] == "Track"
        assert result["artist"] == "Artist"
        assert result["score"] == 0.95
        assert isinstance(result["tags"], list)

    def test_low_score_returns_none(self, mocker):
        """スコア < 0.5 → None"""
        mocker.patch("acoustid.match", return_value=[(0.3, "id", "T", "A")])
        assert identify_track("/any.wav") is None

    def test_no_match_returns_none(self, mocker):
        """結果0件 → None"""
        mocker.patch("acoustid.match", return_value=[])
        assert identify_track("/any.wav") is None

    def test_acoustid_error_returns_none(self, mocker):
        """AcoustID APIエラー → None（例外を飲む）"""
        mocker.patch("acoustid.match", side_effect=Exception("timeout"))
        assert identify_track("/any.wav") is None

    def test_musicbrainz_error_falls_back_to_acoustid(self, mocker):
        """MusicBrainzエラー → AcoustIDの結果のみ返却"""
        mocker.patch("acoustid.match", return_value=[(0.9, "id", "Title", "Artist")])
        mocker.patch("musicbrainzngs.get_recording_by_id", side_effect=Exception("error"))
        result = identify_track("/any.wav")
        assert result is not None
        assert result["title"] == "Title"
        assert result["tags"] == []  # MBから取れないのでタグは空
```

### 16.5 単体テスト: services/ai_report.py（LLM結合）

```python
# backend/tests/test_ai_report.py

class TestGenerateReport:
    """generate_report: 差分dict → AnalysisReport（LLM経由）"""

    def test_calls_litellm_with_correct_model(self, mocker):
        """環境変数のモデル名でLiteLLMを呼ぶ"""
        mocker.patch("config.LLM_MODEL", "test/model")
        completion = mocker.patch("litellm.completion", return_value=mock_llm_response(valid_report()))
        generate_report(sample_diff(), sample_context())
        completion.assert_called_once()
        assert completion.call_args.kwargs["model"] == "test/model"

    def test_returns_pydantic_model(self, mocker):
        """戻り値が AnalysisReport Pydanticモデル"""
        mocker.patch("litellm.completion", return_value=mock_llm_response(valid_report()))
        result = generate_report(sample_diff(), sample_context())
        assert isinstance(result, AnalysisReport)
        assert isinstance(result.overall_score, int)
        assert isinstance(result.eq_analysis, list)
        assert isinstance(result.action_items, list)

    def test_system_prompt_contains_engineer_persona(self, mocker):
        """システムプロンプトにミキシングエンジニアのペルソナが含まれる"""
        completion = mocker.patch("litellm.completion", return_value=mock_llm_response(valid_report()))
        generate_report(sample_diff(), sample_context())
        system_msg = completion.call_args.kwargs["messages"][0]
        assert system_msg["role"] == "system"
        assert "ミキシング" in system_msg["content"] or "エンジニア" in system_msg["content"]

    def test_diff_data_included_in_user_message(self, mocker):
        """差分データがユーザーメッセージに含まれる"""
        completion = mocker.patch("litellm.completion", return_value=mock_llm_response(valid_report()))
        diff = {"spectral_diff": [{"band": "sub", "diff_db": -3.0}]}
        generate_report(diff, sample_context())
        user_msg = completion.call_args.kwargs["messages"][1]
        assert "sub" in user_msg["content"]

    def test_retries_on_api_error(self, mocker):
        """1回目失敗、2回目成功 → リトライで成功"""
        mocker.patch("litellm.completion", side_effect=[
            Exception("rate limit"),
            mock_llm_response(valid_report()),
        ])
        result = generate_report(sample_diff(), sample_context())
        assert result is not None

    def test_returns_none_after_max_retries(self, mocker):
        """3回失敗 → None"""
        mocker.patch("litellm.completion", side_effect=Exception("error"))
        result = generate_report(sample_diff(), sample_context())
        assert result is None

    def test_invalid_json_from_llm_returns_none(self, mocker):
        """LLMが不正なJSON → None"""
        mocker.patch("litellm.completion", return_value=mock_llm_raw("not json"))
        result = generate_report(sample_diff(), sample_context())
        assert result is None
```

### 16.6 単体テスト: db/database.py（データ永続化）

```python
# backend/tests/test_database.py

class TestAudioFilesCRUD:
    """audio_files テーブルのCRUD"""

    def test_insert_and_get_by_id(self, db):
        file_id = db.insert_audio_file(filename="test.wav", filepath="/tmp/test.wav",
            format="wav", sample_rate=44100, channels=2, duration_sec=3.0,
            file_size_bytes=1000, file_hash="abc123", role="reference")
        row = db.get_audio_file(file_id)
        assert row["filename"] == "test.wav"
        assert row["role"] == "reference"

    def test_duplicate_hash_raises_or_returns_existing(self, db):
        """同一ハッシュの再挿入 → 既存IDを返す or エラー"""
        id1 = db.insert_audio_file(filename="a.wav", filepath="/a", format="wav",
            sample_rate=44100, channels=2, duration_sec=3.0,
            file_size_bytes=1000, file_hash="dup123", role="reference")
        id2 = db.get_audio_file_by_hash("dup123")
        assert id2["id"] == id1

    def test_delete_removes_record(self, db):
        file_id = db.insert_audio_file(filename="del.wav", filepath="/del", format="wav",
            sample_rate=44100, channels=2, duration_sec=1.0,
            file_size_bytes=500, file_hash="del456", role="reference")
        db.delete_audio_file(file_id)
        assert db.get_audio_file(file_id) is None

    def test_list_references_with_pagination(self, db):
        for i in range(5):
            db.insert_audio_file(filename=f"ref{i}.wav", filepath=f"/ref{i}",
                format="wav", sample_rate=44100, channels=2, duration_sec=3.0,
                file_size_bytes=1000, file_hash=f"hash{i}", role="reference")
        page1 = db.list_references(page=1, per_page=3)
        assert len(page1["items"]) == 3
        assert page1["total"] == 5

class TestAnalysisSessionsCRUD:
    """analysis_sessions + analysis_reports のCRUD"""

    def test_create_session_and_update_status(self, db):
        ref_id = db.insert_audio_file(filename="r.wav", filepath="/r", format="wav",
            sample_rate=44100, channels=2, duration_sec=3.0,
            file_size_bytes=1000, file_hash="ref1", role="reference")
        inp_id = db.insert_audio_file(filename="i.wav", filepath="/i", format="wav",
            sample_rate=44100, channels=2, duration_sec=3.0,
            file_size_bytes=1000, file_hash="inp1", role="input")
        session_id = db.create_session(ref_id, inp_id)
        assert db.get_session(session_id)["status"] == "pending"
        db.update_session_status(session_id, "completed")
        assert db.get_session(session_id)["status"] == "completed"

    def test_save_and_retrieve_report(self, db):
        session_id = 1  # 既にセッション作成済みと仮定
        report_id = db.save_report(session_id, report_text="テスト",
            features_diff={}, overall_score=80, model_used="test/model")
        report = db.get_report(report_id)
        assert report["overall_score"] == 80
        assert report["model_used"] == "test/model"

class TestFeatureStorage:
    """特徴量の保存・取得"""

    def test_save_and_get_spectral_features(self, db):
        file_id = 1
        db.save_spectral_features(file_id, [
            {"band_name": "sub", "freq_low_hz": 20, "freq_high_hz": 60, "energy_db": -15, "peak_db": -10},
        ])
        features = db.get_spectral_features(file_id)
        assert len(features) == 1
        assert features[0]["band_name"] == "sub"

    def test_save_and_get_dynamics_features(self, db):
        file_id = 1
        db.save_dynamics_features(file_id, rms_db=-9, peak_db=-6,
            crest_factor_db=3, dynamic_range_db=10,
            lufs_integrated=-14, lufs_short_term_max=-12)
        features = db.get_dynamics_features(file_id)
        assert features["lufs_integrated"] == -14
```

### 16.7 結合テスト: API エンドポイント

```python
# backend/tests/test_api.py

class TestUploadEndpoint:
    """POST /api/upload のリクエスト/レスポンス契約"""

    def test_valid_wav_returns_201(self, client, stereo_wav):
        with open(stereo_wav, "rb") as f:
            resp = client.post("/api/upload", files={"file": ("test.wav", f)}, data={"role": "reference"})
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert "id" in data
        assert "file_hash" in data
        assert data["role"] == "reference"

    def test_response_contains_audio_metadata(self, client, stereo_wav):
        """レスポンスに format, sample_rate, channels, duration_sec が含まれる"""
        with open(stereo_wav, "rb") as f:
            resp = client.post("/api/upload", files={"file": ("test.wav", f)}, data={"role": "reference"})
        data = resp.json()["data"]
        assert data["format"] == "wav"
        assert isinstance(data["sample_rate"], int)
        assert isinstance(data["channels"], int)
        assert isinstance(data["duration_sec"], float)

    def test_non_audio_returns_422(self, client, non_audio_file):
        with open(non_audio_file, "rb") as f:
            resp = client.post("/api/upload", files={"file": ("fake.txt", f)}, data={"role": "reference"})
        assert resp.status_code == 422
        assert resp.json()["error"] is not None

    def test_missing_role_returns_422(self, client, stereo_wav):
        """roleパラメータなし → 422"""
        with open(stereo_wav, "rb") as f:
            resp = client.post("/api/upload", files={"file": ("test.wav", f)})
        assert resp.status_code == 422

    def test_duplicate_upload_returns_existing_id(self, client, stereo_wav):
        """同一ファイル再アップロード → 同じID"""
        with open(stereo_wav, "rb") as f:
            r1 = client.post("/api/upload", files={"file": ("a.wav", f)}, data={"role": "reference"})
        with open(stereo_wav, "rb") as f:
            r2 = client.post("/api/upload", files={"file": ("b.wav", f)}, data={"role": "reference"})
        assert r1.json()["data"]["id"] == r2.json()["data"]["id"]

class TestReferencesEndpoint:
    """GET/DELETE /api/references"""

    def test_list_returns_paginated(self, client, stereo_wav):
        # 先にアップロード
        with open(stereo_wav, "rb") as f:
            client.post("/api/upload", files={"file": ("test.wav", f)}, data={"role": "reference"})
        resp = client.get("/api/references")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert "items" in data
        assert "total" in data

    def test_get_detail_returns_features(self, client, stereo_wav, mocker):
        """詳細取得 → 特徴量が含まれる"""
        mocker.patch("services.fingerprint.identify_track", return_value=None)
        with open(stereo_wav, "rb") as f:
            r = client.post("/api/upload", files={"file": ("test.wav", f)}, data={"role": "reference"})
        file_id = r.json()["data"]["id"]
        resp = client.get(f"/api/references/{file_id}")
        assert resp.status_code == 200

    def test_delete_returns_200(self, client, stereo_wav):
        with open(stereo_wav, "rb") as f:
            r = client.post("/api/upload", files={"file": ("test.wav", f)}, data={"role": "reference"})
        file_id = r.json()["data"]["id"]
        resp = client.delete(f"/api/references/{file_id}")
        assert resp.status_code == 200

    def test_delete_nonexistent_returns_404(self, client):
        resp = client.delete("/api/references/99999")
        assert resp.status_code == 404

class TestAnalyzeEndpoint:
    """POST /api/analyze + GET /api/analyze/{id}"""

    def test_analyze_returns_202_with_session_id(self, client, stereo_wav, mocker):
        mocker.patch("services.fingerprint.identify_track", return_value=None)
        mocker.patch("services.ai_report.generate_report", return_value=None)
        # upload reference
        with open(stereo_wav, "rb") as f:
            ref = client.post("/api/upload", files={"file": ("ref.wav", f)}, data={"role": "reference"})
        ref_id = ref.json()["data"]["id"]
        # analyze
        with open(stereo_wav, "rb") as f:
            resp = client.post("/api/analyze",
                data={"reference_id": str(ref_id)},
                files={"input_file": ("input.wav", f)})
        assert resp.status_code == 202
        assert "session_id" in resp.json()["data"]

    def test_analyze_nonexistent_reference_returns_404(self, client, stereo_wav):
        with open(stereo_wav, "rb") as f:
            resp = client.post("/api/analyze",
                data={"reference_id": "99999"},
                files={"input_file": ("input.wav", f)})
        assert resp.status_code == 404

    def test_get_analysis_result(self, client, stereo_wav, mocker):
        """分析結果取得 → status + report"""
        mocker.patch("services.fingerprint.identify_track", return_value=None)
        mocker.patch("services.ai_report.generate_report", return_value=None)
        with open(stereo_wav, "rb") as f:
            ref = client.post("/api/upload", files={"file": ("ref.wav", f)}, data={"role": "reference"})
        ref_id = ref.json()["data"]["id"]
        with open(stereo_wav, "rb") as f:
            resp = client.post("/api/analyze",
                data={"reference_id": str(ref_id)},
                files={"input_file": ("input.wav", f)})
        session_id = resp.json()["data"]["session_id"]
        result = client.get(f"/api/analyze/{session_id}")
        assert result.status_code == 200
        assert "status" in result.json()["data"]

class TestSettingsEndpoint:
    """GET/PUT /api/settings"""

    def test_get_returns_current_model(self, client):
        resp = client.get("/api/settings")
        assert resp.status_code == 200
        assert "llm_model" in resp.json()["data"]

    def test_put_updates_model(self, client):
        resp = client.put("/api/settings", json={"llm_model": "openai/gpt-4o"})
        assert resp.status_code == 200
        get_resp = client.get("/api/settings")
        assert get_resp.json()["data"]["llm_model"] == "openai/gpt-4o"

class TestErrorFormat:
    """エラーレスポンスの共通フォーマット"""

    def test_error_response_has_code_and_message(self, client, non_audio_file):
        with open(non_audio_file, "rb") as f:
            resp = client.post("/api/upload", files={"file": ("fake.txt", f)}, data={"role": "reference"})
        body = resp.json()
        assert body["data"] is None
        assert "code" in body["error"]
        assert "message" in body["error"]
```

### 16.8 E2Eテスト: 全フロー結合

```python
# backend/tests/test_e2e.py

class TestFullAnalysisFlow:
    """アップロード → 特徴量抽出 → 差分算出 → AIレポート → アーカイブ保存"""

    def test_complete_flow(self, client, stereo_wav, mocker):
        """全コンポーネントが正しく連携し、最終的にレポートがDBに保存される"""
        # 外部APIのみモック（内部コンポーネントは実物を使う）
        mocker.patch("services.fingerprint.identify_track", return_value={
            "title": "Test Track", "artist": "Test Artist", "score": 0.9, "tags": ["test"]
        })
        mocker.patch("litellm.completion", return_value=mock_llm_response(valid_report()))

        # 1. リファレンスアップロード → DB保存される
        with open(stereo_wav, "rb") as f:
            ref = client.post("/api/upload", files={"file": ("ref.wav", f)}, data={"role": "reference"})
        assert ref.status_code == 201
        ref_id = ref.json()["data"]["id"]

        # 2. フィンガープリント結果がDBに反映される
        ref_detail = client.get(f"/api/references/{ref_id}")
        assert ref_detail.json()["data"]["file"]["track_title"] == "Test Track"

        # 3. 分析開始 → セッション作成
        with open(stereo_wav, "rb") as f:
            analyze = client.post("/api/analyze",
                data={"reference_id": str(ref_id)},
                files={"input_file": ("input.wav", f)})
        assert analyze.status_code == 202
        session_id = analyze.json()["data"]["session_id"]

        # 4. 分析結果取得 → 特徴量 + レポートが返る
        result = client.get(f"/api/analyze/{session_id}")
        assert result.json()["data"]["status"] == "completed"
        assert result.json()["data"]["report"] is not None

        # 5. レポートアーカイブに保存されている
        reports = client.get("/api/reports")
        assert reports.json()["data"]["total"] >= 1

    def test_flow_without_fingerprint_match(self, client, stereo_wav, mocker):
        """フィンガープリント失敗でもフロー全体は完走する"""
        mocker.patch("services.fingerprint.identify_track", return_value=None)
        mocker.patch("litellm.completion", return_value=mock_llm_response(valid_report()))

        with open(stereo_wav, "rb") as f:
            ref = client.post("/api/upload", files={"file": ("ref.wav", f)}, data={"role": "reference"})
        ref_id = ref.json()["data"]["id"]
        with open(stereo_wav, "rb") as f:
            analyze = client.post("/api/analyze",
                data={"reference_id": str(ref_id)},
                files={"input_file": ("input.wav", f)})
        assert analyze.status_code == 202

    def test_flow_with_llm_failure(self, client, stereo_wav, mocker):
        """LLM失敗 → 特徴量は保存され、レポートのみNone"""
        mocker.patch("services.fingerprint.identify_track", return_value=None)
        mocker.patch("litellm.completion", side_effect=Exception("API down"))

        with open(stereo_wav, "rb") as f:
            ref = client.post("/api/upload", files={"file": ("ref.wav", f)}, data={"role": "reference"})
        ref_id = ref.json()["data"]["id"]
        with open(stereo_wav, "rb") as f:
            analyze = client.post("/api/analyze",
                data={"reference_id": str(ref_id)},
                files={"input_file": ("input.wav", f)})
        session_id = analyze.json()["data"]["session_id"]
        result = client.get(f"/api/analyze/{session_id}")
        # ステータスは failed だが特徴量は保存済み
        assert result.json()["data"]["status"] in ["completed", "failed"]
```

### 16.9 テストディレクトリ構成

```
backend/tests/
├── conftest.py                  # fixtures: 合成音源, DB, TestClient
├── test_features/               # 単体: 各featureの入出力契約
│   ├── test_spectral.py
│   ├── test_dynamics.py
│   ├── test_loudness.py
│   ├── test_transients.py
│   └── test_stereo.py
├── test_analyzer.py             # 単体: オーケストレーション（モック使用）
├── test_fingerprint.py          # 単体: 外部API結合（モック使用）
├── test_ai_report.py            # 単体: LLM結合（モック使用）
├── test_database.py             # 単体: DB CRUD
├── test_api.py                  # 結合: APIエンドポイント
└── test_e2e.py                  # E2E: 全フロー
```

---

## 17. スコープ定義

### v1（初期リリース）に含むもの

- 2mix同士のアップロード・比較分析
- 音声フィンガープリントによる楽曲自動識別
- 5軸の特徴量抽出（EQ/ダイナミクス/トランジェント/ステレオ/音色）
- AIによる自然言語レポート生成
- リアルタイムスペクトラム/M/S/RMSメーター
- 分析履歴のアーカイブ
- Docker対応

### v1に含まないもの（将来対応）

- stem単位での分析（個別トラック比較）
- ジャンルプロファイルとの比較（リファレンスなし分析）
- PDFエクスポート
- マルチユーザー/認証
- 空間オーディオ（Dolby Atmos）分析
- リアルタイム録音入力からの分析
- モバイル対応

---

## 18. 技術選定の根拠

### 採用した技術

| 技術 | 採用理由 | 不採用候補と理由 |
|------|---------|----------------|
| **FastAPI** | 非同期、WebSocket対応、Pydanticバリデーション、AI系での採用実績 | Flask（WebSocket非ネイティブ、同期）、Litestar（エコシステム未成熟） |
| **Next.js (React)** | エコシステム最大、ライブラリ豊富、採用容易 | SvelteKit（軽量だがWeb Audio関連ライブラリが少ない）、Solid（ニッチ） |
| **librosa** | MIR標準、STFT/特徴量抽出が充実 | essentia単体（Pythonバインディングが扱いにくい場合がある） |
| **wavesurfer.js** | シンプル、プラグイン豊富、スペクトログラムプラグインあり | peaks.js（波形セグメント機能は強いがリアルタイム分析機能なし） |
| **LiteLLM** | プロバイダー非依存、OpenAI互換API、環境変数で切替可 | openai SDK直接（プロバイダー固定）、Anthropic SDK直接 |
| **SQLite (WAL)** | 依存ゼロ、ファイルベース、ローカルアプリに最適 | PostgreSQL（オーバースペック）、Redis（永続化に不向き） |
| **Docker** | 依存の封じ込め（chromaprint等のシステム依存）、Mac/Linux対応 | 直接インストール（依存管理が煩雑） |

### Python統一の根拠

- 音声解析ライブラリ（librosa, essentia, pyloudnorm）がPython最強
- FastAPIでWebサーバーも十分な性能（ローカル利用なので高負荷なし）
- Go + Python の2言語構成は通信レイヤー（gRPC/subprocess）が追加の複雑性を生む
- 認証なし・ローカル運用のため、Goの高並行性能は不要

---

## 19. 非機能要件

- 認証なし（tailscale限定公開）、日本語UI
- 対応フォーマット: WAV, FLAC, MP3, AAC, OGG（max 200MB）
- データ保持: ローカルSQLite + ディスク上の音声ファイル
- デプロイ: Docker / docker-compose
