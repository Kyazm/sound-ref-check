# MixTeach - 実装計画

作成日: 2026-03-11
更新日: 2026-03-11

---

## フェーズ概要

| フェーズ | 内容 | 依存 | 受入条件 | 状態 |
|---------|------|------|---------|------|
| **Phase 1** | プロジェクト基盤 + 音声解析エンジン | なし | 全特徴量のユニットテストが通る | 完了 |
| **Phase 2** | FastAPI サーバー + DB | Phase 1 | APIテストが通る。curlでアップロード→分析→結果取得が動く | 完了 |
| **Phase 3** | フロントエンド基盤 + 波形表示 | Phase 2 | ブラウザでアップロード→波形表示→分析結果表示ができる | 完了 |
| **Phase 4** | リアルタイムメーター | Phase 3 | 再生中にSpectrum/M/S/RMSメーターが動く | 完了 |
| **Phase 5** | AI レポート生成 | Phase 2 | LLMから自然言語レポートが返り、DBに保存される | 完了 |
| **Phase 6** | 統合 + Docker | Phase 3-5 | `docker compose up` で全機能が動作する | 完了 |

### MVP定義（Phase 1+2+3+5 完了時点）

ブラウザで以下ができる状態:
1. リファレンス音源をアップロード → 楽曲名が自動識別される
2. インプット音源をアップロード → リファレンスを選択して分析開始
3. EQ/ダイナミクス/ステレオの差分チャートが表示される
4. AIによる自然言語レポートが表示される

---

## Phase 1: プロジェクト基盤 + 音声解析エンジン (完了)

**TDD で実装。テストファーストで各特徴量抽出を構築。**

### 1-1. プロジェクトセットアップ
- [x] pyproject.toml（pip）、依存: librosa, pyloudnorm, pyacoustid, musicbrainzngs, soundfile, numpy, scipy, pytest
- [x] pytest + conftest.py 設定
- [x] テスト用合成音源を `conftest.py` の fixture として生成（サイン波、無音、モノラル、極短）
- [x] `backend/` ディレクトリ構造作成

### 1-2. 特徴量抽出（テストファースト）- 28テスト

各モジュールを独立してテスト可能に設計。入力はファイルパス。

- [x] `features/spectral.py` - 帯域別RMS, セントロイド, ロールオフ, 7バンド分析 (6テスト)
- [x] `features/dynamics.py` - RMS, ピーク, クレストファクター, ダイナミックレンジ (5テスト)
- [x] `features/loudness.py` - LUFS (Integrated, Short-term) (5テスト)
- [x] `features/transients.py` - オンセット検出, オンセット強度 (6テスト)
- [x] `features/stereo.py` - M/S比, L/R相関, 帯域別ステレオ幅 (6テスト)
- [x] `services/analyzer.py` - 全特徴量のオーケストレーター + 差分算出 (8テスト)

### 1-3. 楽曲識別 - 5テスト
- [x] `services/fingerprint.py` - pyacoustid + musicbrainzngs 連携
- [x] テスト（AcoustID/MusicBrainz APIはモック）
- [x] AcoustID失敗時の graceful degradation（楽曲情報なしで続行）

---

## Phase 2: FastAPI サーバー + DB (完了)

### 2-1. DB - 8テスト
- [x] `db/database.py` - SQLite接続（WALモード）、テーブル自動作成
- [x] CRUD操作、ページネーション、重複検出
- [x] マイグレーション: 初回起動時にCREATE TABLE IF NOT EXISTS

### 2-2. APIエンドポイント（テストファースト）- 14テスト
- [x] `routers/upload.py` - ファイルアップロード + フィンガープリント + 特徴量抽出
- [x] `routers/references.py` - 一覧(GET, ページネーション), 詳細(GET), 削除(DELETE)
- [x] `routers/analyze.py` - 分析開始(POST→202) + 結果取得(GET)
- [x] `routers/reports.py` - レポート一覧・詳細
- [x] `routers/settings.py` - AIモデル設定の取得・変更
- [x] セキュリティ: 拡張子検証、UUID置換、パラメータバインディング、CORS設定

---

## Phase 3: フロントエンド基盤 (完了)

### 3-1. Next.js セットアップ
- [x] create-next-app + TypeScript + App Router
- [x] TailwindCSS
- [x] API クライアント (`lib/api.ts` - fetch wrapper with error handling)
- [x] TypeScript型定義（`types/index.ts` - バックエンドのPydanticモデルと対応）

### 3-2. メインページ
- [x] AudioUploader コンポーネント（react-dropzone、drag & drop + click、プログレスバー付き）
- [x] WaveformPlayer コンポーネント（wavesurfer.js、再生/停止/シーク）
- [x] フィンガープリント結果表示（楽曲名・アーティスト名）
- [x] 分析開始ボタン + ローディング表示

### 3-3. 結果表示
- [x] AnalysisChart - EQ帯域別比較バーチャート（D3.js、差分の色分け: 緑/黄/赤）
- [x] DynamicsChart - ダイナミクスサマリー表示
- [x] StereoChart - ステレオイメージサマリー
- [x] ReportView - AIレポート（スコア表示 + アクションアイテム）

### 3-4. サブページ
- [x] 履歴ページ（分析セッション一覧、ページネーション）
- [x] 設定ページ（AIモデル選択）

---

## Phase 4: リアルタイムメーター (完了)

### 4-1. Web Audio API 基盤
- [x] `hooks/useAudioAnalyser.ts` - AnalyserNode管理フック（FFT, RMS, ピーク）
- [x] `lib/audio-worklet/ms-processor.ts` - M/S変換 AudioWorklet
- [x] `hooks/useMidSide.ts` - M/S AudioWorklet管理フック

### 4-2. メーターコンポーネント（Canvas描画）
- [x] SpectrumMeter - FFT スペクトラム表示（帯域カラーコード）
- [x] MSMeter - Mid/Side RMSバーメーター（dB表示）
- [x] RMSMeter - dBFSメーター + ピークホールド

---

## Phase 5: AI レポート生成 (完了)

### 5-1. LiteLLM 統合 - 7テスト
- [x] `config.py` - 環境変数からモデル設定読み込み
- [x] `services/ai_report.py` - レポート生成ロジック（3回リトライ、exponential backoff）

### 5-2. プロンプト設計
- [x] ミックス分析用システムプロンプト（ミキシングエンジニアのペルソナ、5軸の分析指示）
- [x] Structured Outputs: `AnalysisReport` Pydanticスキーマ定義

### 5-3. テスト
- [x] モックLLMでのレポート生成テスト
- [x] リトライ・エラーハンドリングテスト

---

## Phase 6: 統合 + Docker (完了)

### 6-1. Docker
- [x] `backend/Dockerfile` - Python 3.12-slim + ffmpeg + chromaprint
- [x] `frontend/Dockerfile` - Node.js 22-slim マルチステージビルド
- [x] `docker-compose.yml` - backend + frontend + volumes(uploads/, db)
- [x] `.env.example` 作成

### 6-2. 統合テスト - 3テスト
- [x] E2E: アップロード → フィンガープリント → 分析 → レポート
- [x] フィンガープリント失敗時のフロー
- [x] LLM失敗時のフロー

---

## テスト総数: 73件

```
tests/test_features/    28件  特徴量抽出の契約テスト
tests/test_database.py   8件  DB CRUD
tests/test_analyzer.py   8件  オーケストレーション
tests/test_fingerprint.py 5件  楽曲識別（モック）
tests/test_ai_report.py  7件  AIレポート生成（モック）
tests/test_api.py       14件  APIエンドポイント
tests/test_e2e.py        3件  E2Eフルフロー
```
