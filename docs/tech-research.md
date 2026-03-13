# ミックス分析アプリ 技術調査レポート

調査日: 2026-03-11

---

## 1. Webベースの音声分析アプリに適した技術スタック

### 1.1 フロントエンドフレームワーク比較（Web Audio API連携の観点）

| 項目 | React / Next.js | SvelteKit | Solid |
|------|----------------|-----------|-------|
| ランタイムサイズ | 42KB (ReactDOM含む) | 1.6KB | ~7KB |
| パフォーマンス | RSCで改善されたがランタイムオーバーヘッドあり | コンパイル時に最適化、バニラJSに変換 | 細粒度リアクティビティで高速 |
| エコシステム | 圧倒的に大きい（npmパッケージ、ライブラリ豊富） | 成長中（GitHub stars 80,000+）だが小規模 | 最小 |
| Web Audio API連携 | hooks（useRef, useEffect）で管理。AudioContextのライフサイクル管理がやや煩雑 | リアクティブ宣言でシンプル。onMount/onDestroyで明確なライフサイクル | createSignal/createEffectで細粒度制御が可能 |
| SSR/SSG対応 | Next.js App Routerで充実 | SvelteKit標準搭載 | SolidStart |
| 開発者採用市場 | React開発者は非常に多い（採用容易） | 開発者利用率8%→約20%に成長中 | ニッチ |

**推奨**: Web Audio APIを多用するアプリでは**SvelteKit**が軽量でライフサイクル管理がシンプル。ただしエコシステムの充実度とチーム拡大を考慮するなら**Next.js（React）**が安全な選択。個人/小規模プロジェクトならSvelteKitが最適。

### 1.2 バックエンド言語比較（音声処理の観点）

| 項目 | Go | Python | Rust |
|------|-----|--------|------|
| 処理速度 | 40,000 req/s程度 | 遅い（CPythonの制約） | 60,000 req/s程度 |
| メモリ使用量 | 100-320MB | 1.2GB（推論時） | 50-80MB |
| AI推論時間 | 180ms | 420ms | 120ms |
| 音声処理ライブラリ | 限定的 | librosa, essentia等が非常に充実 | 成長中だがPythonほどではない |
| 開発速度 | 高速（シンプルな言語仕様） | 最速（プロトタイピング） | 低速（学習曲線が急） |
| 並行処理 | goroutineで優秀 | asyncio / マルチプロセス | async/tokioで優秀 |

**2026年のトレンド**: ポリグロット戦略が主流。Python（音声解析・ML）+ Go（API・オーケストレーション）or Rust（高性能推論）の組み合わせ。

**推奨**: 音声解析パイプラインは**Python**（librosa/essentia）、APIサーバーは**Go**が現実的なバランス。

### 1.3 音声波形表示ライブラリ

#### wavesurfer.js
- **特徴**: インタラクティブな波形レンダリングと音声再生ライブラリ
- **描画**: ブラウザ内でWeb Audio APIを使ってデコード・描画
- **制限**: 大きなファイルはメモリ制約でデコードに失敗する可能性あり。事前計算したpeaksデータの使用を推奨
- **プラグイン**: スペクトログラム、リージョン、タイムライン等が豊富
- **用途**: プレイヤー+波形可視化に特化

#### peaks.js (BBC)
- **特徴**: BBCが開発した波形表示・操作UIコンポーネント
- **描画**: HTML Canvasで異なるズームレベルでの波形表示
- **データ**: ブラウザ内Web Audio APIでの計算、またはaudiowaveformツールで事前計算（バイナリ .dat / JSON形式）
- **操作**: ズーム、スクロール、ポイント/セグメントマーカー（音楽と音声の区別等）
- **メンテナンス**: 2025年時点でアクティブ。開発がcodeberg.org/chrisn/peaks.jsに移行

**推奨**: ミックス分析アプリには**peaks.js**が適している。事前計算した波形データのサポート、セグメントマーカー機能がリファレンス/インプットの比較に有用。wavesurfer.jsはシンプルなプレイヤーとしては優秀。

### 1.4 Web Audio APIでできること・できないこと

#### できること
- **AnalyserNode**: FFTベースの周波数分析（時間ドメイン・周波数ドメイン）
- **基本エフェクト**: ゲイン、フィルター（BiquadFilter）、コンプレッサー（DynamicsCompressor）、ディレイ、コンボルバー（リバーブ）
- **空間オーディオ**: パンニング、3Dポジショニング
- **AudioWorklet**: カスタムDSP処理（別スレッドで動作）
- **デコード**: MP3, WAV, OGG等のブラウザ内デコード

#### できないこと / 制限事項
- **Web Worker非対応**: AudioContextはメインスレッドまたはAudioWorkletでのみ使用可能（8年以上未解決の課題）
- **SharedArrayBuffer非サポート**: データ交換に制限あり（7年以上の課題）
- **高度なDSP**: 複雑な音声処理の多くは実際にはWebAssemblyで実行されている
- **マルチトラック同期**: 精密な同期は困難
- **ファイルフォーマット**: ブラウザ依存（FLAC対応はブラウザによる）
- **大ファイル処理**: メモリ制約あり

### 1.5 ffmpeg.wasm の現状

- **概要**: FFmpegをEmscriptenでWebAssemblyにトランスパイルしたもの
- **サイズ**: フルビルド約20MB、**オーディオ専用ビルド（ffmpeg.audio.wasm）は約5MB**（gzip圧縮で3MB）
- **スレッド**: シングルスレッド（@ffmpeg/core）とマルチスレッド（@ffmpeg/core-mt）の2種類
- **セキュリティ**: ブラウザ内で完結、サーバーにデータ送信不要
- **用途**: フォーマット変換、トランスコード、オーディオ抽出等
- **制限**: SharedArrayBufferが必要（マルチスレッド版）、COOPとCOEPヘッダーの設定が必要

**ミックス分析での活用**: クライアントサイドでのフォーマット変換（FLAC→WAV等）、サンプルレート変換に有用。ffmpeg.audio.wasmの軽量版が推奨。

---

## 2. 音声ファイルのアップロード・処理フロー

### 2.1 大きな音声ファイルのアップロード処理

WAV/FLACファイルは数十MB〜数百MBになりうるため、以下の戦略が必要:

#### チャンクアップロード方式
1. クライアントがファイルを小さなチャンク（例: 5MB）に分割
2. 各チャンクに順序インデックスを付与してアップロード
3. サーバーがチャンクを一時保存
4. 全チャンク受信後にファイルを再構成
5. 永続ストレージに保存

#### 実装のポイント
- **レジューム対応**: ネットワーク断でも途中から再開可能
- **並列アップロード**: 複数チャンクの同時送信でスループット向上
- **プログレス表示**: ユーザーへのフィードバック
- **tus プロトコル**: レジューマブルアップロードの標準プロトコル

#### クライアントサイド前処理（オプション）
- ffmpeg.wasmでフォーマット変換（WAV→FLAC圧縮でサイズ削減）
- Web Audio APIでサンプルレート変換（48kHz→44.1kHz等）

### 2.2 サーバーサイドでの音声解析パイプライン

```
[アップロード] → [メッセージキュー] → [解析ワーカー] → [結果保存] → [通知]
```

#### 解析パイプラインの構成要素

1. **音声読み込み・前処理**（Python: librosa / pydub）
   - フォーマット正規化、サンプルレート統一、モノ/ステレオ変換

2. **特徴量抽出**（Python: librosa / essentia）
   - スペクトル特徴: スペクトル重心、スペクトルロールオフ、スペクトルコントラスト
   - MFCC（メル周波数ケプストラム係数）
   - RMS（実効値）エネルギー
   - クロマ特徴（音高分布）
   - テンポ・ビート検出
   - ラウドネス（LUFS）

3. **EQ・周波数分析**
   - バンドごとのエネルギー分布（sub, low, low-mid, mid, high-mid, high, air）
   - 1/3オクターブ分析

4. **ダイナミクス分析**
   - ピーク vs RMS比（クレストファクター）
   - ダイナミックレンジ
   - コンプレッション感の推定

5. **トランジェント分析**
   - オンセット検出
   - アタック/リリースの特性

#### ライブラリ比較

| ライブラリ | 言語 | 特徴 |
|-----------|------|------|
| librosa | Python | MIR標準。MFCC、スペクトル分析、テンポ検出等が充実 |
| essentia | C++/Python | MTG開発。高速、産業用途にも対応、ディープラーニング統合 |
| pydub | Python | シンプルな音声操作（分割・結合・変換） |

### 2.3 リアルタイム分析 vs バッチ分析

| 項目 | リアルタイム分析 | バッチ分析 |
|------|----------------|-----------|
| レイテンシ | 低（即座にフィードバック） | 高（処理完了まで待機） |
| 精度 | バッファサイズに依存 | ファイル全体を対象に高精度 |
| CPU負荷 | 持続的に高い | 一時的に高い |
| ユースケース | 再生中のリアルタイム表示 | ミックス比較レポート生成 |
| 実装複雑度 | 高（WebSocket/AudioWorklet） | 低（REST API + ジョブキュー） |

**推奨**: ミックス分析アプリでは**バッチ分析をメイン**にし、波形表示やスペクトログラムのみリアルタイムで行う。

---

## 3. SQLiteをローカルDBとして使う場合のベストプラクティス

### 3.1 音声特徴量の保存スキーマ設計

```sql
-- 音声ファイル管理
CREATE TABLE audio_files (
    id INTEGER PRIMARY KEY,
    filename TEXT NOT NULL,
    filepath TEXT NOT NULL,
    format TEXT NOT NULL,           -- 'wav', 'flac', 'mp3'
    sample_rate INTEGER NOT NULL,
    channels INTEGER NOT NULL,
    duration_sec REAL NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    file_hash TEXT NOT NULL UNIQUE, -- SHA-256 重複検出用
    role TEXT NOT NULL,             -- 'reference' or 'input'
    created_at TEXT DEFAULT (datetime('now'))
);

-- 分析セッション
CREATE TABLE analysis_sessions (
    id INTEGER PRIMARY KEY,
    reference_file_id INTEGER NOT NULL REFERENCES audio_files(id),
    input_file_id INTEGER NOT NULL REFERENCES audio_files(id),
    status TEXT DEFAULT 'pending',  -- 'pending', 'processing', 'completed', 'failed'
    created_at TEXT DEFAULT (datetime('now')),
    completed_at TEXT
);

-- スペクトル特徴量（バンドごと）
CREATE TABLE spectral_features (
    id INTEGER PRIMARY KEY,
    file_id INTEGER NOT NULL REFERENCES audio_files(id),
    band_name TEXT NOT NULL,        -- 'sub', 'low', 'low_mid', 'mid', 'high_mid', 'high', 'air'
    freq_low_hz REAL NOT NULL,
    freq_high_hz REAL NOT NULL,
    energy_db REAL NOT NULL,
    peak_db REAL NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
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
    lufs_short_term_max REAL,
    created_at TEXT DEFAULT (datetime('now'))
);

-- 全体特徴量（JSON格納）
CREATE TABLE audio_features_json (
    id INTEGER PRIMARY KEY,
    file_id INTEGER NOT NULL REFERENCES audio_files(id),
    feature_type TEXT NOT NULL,     -- 'mfcc', 'chroma', 'spectral_contrast', 'onset'
    features_json TEXT NOT NULL,    -- JSON形式で柔軟に格納
    created_at TEXT DEFAULT (datetime('now'))
);

-- AI分析結果
CREATE TABLE analysis_reports (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES analysis_sessions(id),
    report_text TEXT NOT NULL,      -- LLMが生成した自然言語レポート
    features_diff_json TEXT,        -- リファレンスとの差分データ（JSON）
    model_used TEXT,                -- 使用したLLMモデル名
    created_at TEXT DEFAULT (datetime('now'))
);

-- インデックス
CREATE INDEX idx_audio_files_hash ON audio_files(file_hash);
CREATE INDEX idx_spectral_features_file ON spectral_features(file_id);
CREATE INDEX idx_dynamics_features_file ON dynamics_features(file_id);
CREATE INDEX idx_analysis_sessions_status ON analysis_sessions(status);
```

### 3.2 設計のポイント

- **音声ファイル自体はディスクに保存**し、DBにはファイルパスとメタデータのみ格納（BLOBは使わない）
- **特徴量のJSONカラム**: 構造が変化しやすい特徴量はJSON形式で柔軟に格納
- **バンドごとの分離**: EQ分析用のスペクトル特徴量は正規化したテーブルで管理
- **file_hash**: 同一ファイルの重複アップロードを防止

### 3.3 Go からの利用

| ライブラリ | CGO必要 | 特徴 |
|-----------|---------|------|
| mattn/go-sqlite3 | はい | パフォーマンス優秀、最も利用されている |
| modernc.org/sqlite | いいえ | Pure Go実装、クロスコンパイル容易、CGO不要 |

```go
// modernc.org/sqlite の例（CGO不要）
import (
    "database/sql"
    _ "modernc.org/sqlite"
)

db, err := sql.Open("sqlite", "./mixteach.db?_pragma=journal_mode(wal)")
```

**推奨**: デプロイの容易さから**modernc.org/sqlite**。パフォーマンスが重要な場合はmattn/go-sqlite3。WALモードを有効にすること。

### 3.4 Python からの利用

```python
import sqlite3

# 標準ライブラリで十分
conn = sqlite3.connect("mixteach.db")
conn.execute("PRAGMA journal_mode=WAL")
conn.execute("PRAGMA foreign_keys=ON")
conn.row_factory = sqlite3.Row  # 辞書風アクセス
```

---

## 4. AI/LLMを使ったミックス分析

### 4.1 音声特徴量をLLMに渡して自然言語分析する手法

#### アーキテクチャ

```
[音声ファイル] → [特徴量抽出 (Python)] → [JSON特徴量] → [Claude API] → [自然言語レポート]
```

#### MCP Server の活用

2025-2026年の最新動向として、**MCP（Model Context Protocol）サーバー**を使った音声分析が登場:
- Audio Analysis MCP Server: Python製のローカルファーストな音声分析サーバー
- Claude DesktopやCursorなどのMCP対応AIエージェントから利用可能
- 会話型プロンプトで音声分析を実行

#### sense-claude プラグイン

Cochl.Senseの音声認識機能とClaude Codeを接続するプラグインが登場し、音声のモニタリングや分析をClaudeで行えるようになっている。

### 4.2 Claude APIの活用方法

#### Structured Outputs（構造化出力）

2025年11月にパブリックベータとして発表。Claude Opus 4.6, Sonnet 4.6等で利用可能。

```python
from anthropic import Anthropic

client = Anthropic()

# 特徴量JSONからミックス分析レポートを生成
features_json = {
    "reference": {
        "spectral": {"sub": -12.3, "low": -8.1, "low_mid": -6.5, ...},
        "dynamics": {"lufs": -14.0, "crest_factor": 8.2, ...},
        "transients": {"onset_count": 245, "avg_attack_ms": 12.3, ...}
    },
    "input": {
        "spectral": {"sub": -15.1, "low": -6.2, "low_mid": -7.8, ...},
        "dynamics": {"lufs": -11.5, "crest_factor": 5.1, ...},
        "transients": {"onset_count": 198, "avg_attack_ms": 18.7, ...}
    }
}

response = client.messages.create(
    model="claude-sonnet-4-5-20241022",
    max_tokens=4096,
    system="""あなたはプロのミキシング/マスタリングエンジニアです。
リファレンス音源とインプット音源の音声特徴量を比較分析し、
ミックスの改善提案を日本語で行ってください。

以下の観点で分析してください:
1. EQ（周波数バランス）: バンドごとのエネルギー差
2. ダイナミクス: コンプレッション感、ラウドネスの違い
3. トランジェント: アタック感、パンチの違い
4. 総合評価と具体的な改善アクション""",
    messages=[{
        "role": "user",
        "content": f"以下の特徴量データを分析してください:\n{json.dumps(features_json, indent=2)}"
    }]
)
```

#### Structured Outputsでの型安全な結果取得

```python
from pydantic import BaseModel

class EQAnalysis(BaseModel):
    band: str
    difference_db: float
    recommendation: str

class MixAnalysisReport(BaseModel):
    eq_analysis: list[EQAnalysis]
    dynamics_summary: str
    transient_summary: str
    overall_score: int  # 1-100
    action_items: list[str]

# Structured Outputsで型安全に取得
response = client.messages.create(
    model="claude-sonnet-4-5-20241022",
    max_tokens=4096,
    messages=[...],
    response_format={
        "type": "json_schema",
        "json_schema": MixAnalysisReport.model_json_schema()
    }
)
```

### 4.3 推奨するAI分析フロー

1. **特徴量抽出**: Python (librosa/essentia) で音声特徴量をJSON化
2. **差分計算**: リファレンスとインプットの特徴量差分をサーバーサイドで算出
3. **プロンプト構築**: 差分データ + コンテキスト（ジャンル、楽器構成等）をシステムプロンプトに埋め込み
4. **Claude API呼び出し**: Structured Outputsで型安全なレポートを取得
5. **結果保存**: SQLiteにレポートと差分データを保存
6. **フロントエンド表示**: JSON構造化データをグラフ + 自然言語で表示

---

## 5. 推奨技術スタック（まとめ）

| レイヤー | 技術 | 理由 |
|---------|------|------|
| フロントエンド | **Next.js (React)** or **SvelteKit** | エコシステム vs パフォーマンス |
| 波形表示 | **peaks.js** | セグメント機能、事前計算対応 |
| クライアント音声処理 | **Web Audio API** + **ffmpeg.audio.wasm** | フォーマット変換、基本分析 |
| APIサーバー | **Go** | 高パフォーマンス、並行処理 |
| 音声解析エンジン | **Python** (librosa + essentia) | 音声分析ライブラリの充実 |
| ローカルDB | **SQLite** (WALモード) | シンプル、依存なし |
| AI分析 | **Claude API** (Structured Outputs) | 日本語対応、構造化出力 |

---

## Sources

### フロントエンド・フレームワーク
- [SvelteKit vs Next.js in 2026 - DEV Community](https://dev.to/paulthedev/sveltekit-vs-nextjs-in-2026-why-the-underdog-is-winning-a-developers-deep-dive-155b)
- [Next.js vs Remix vs SvelteKit - The 2026 Framework Battle](https://www.nxcode.io/resources/news/nextjs-vs-remix-vs-sveltekit-2025-comparison)
- [Next.js vs SvelteKit in 2025 - Medium](https://medium.com/better-dev-nextjs-react/next-js-vs-sveltekit-in-2025-ecosystem-power-vs-pure-performance-5bec5c736df2)
- [Best Next.js Alternatives (2026)](https://naturaily.com/blog/best-nextjs-alternatives)

### バックエンド言語比較
- [Rust vs Go in 2025 - Evrone](https://evrone.com/blog/rustvsgo)
- [Rust vs Go vs Python Performance Comparison](https://xenoss.io/blog/rust-vs-go-vs-python-comparison)
- [Rust vs Go 2026 Backend Performance Benchmarks](https://byteiota.com/rust-vs-go-2026-backend-performance-benchmarks/)
- [Go vs Python vs Rust Complete Comparison](https://pullflow.com/blog/go-vs-python-vs-rust-complete-performance-comparison)
- [Python vs Rust vs Go AI Tooling 2026](https://dasroot.net/posts/2026/03/python-vs-rust-vs-go-ai-tooling/)

### Web Audio API
- [Web Audio API - MDN](https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API)
- [Web Audio API: A Cautionary Tale](https://rye.company/blog/web-audio-api-design-philosophy-and-reality/)
- [Web Audio API Performance Notes](https://padenot.github.io/web-audio-perf/)

### 波形ライブラリ
- [wavesurfer.js](https://wavesurfer.xyz/)
- [peaks.js - BBC (GitHub)](https://github.com/bbc/peaks.js)
- [waveform-data.js - BBC](https://github.com/bbc/waveform-data.js)

### ffmpeg.wasm
- [ffmpeg.wasm (GitHub)](https://github.com/ffmpegwasm/ffmpeg.wasm)
- [ffmpeg.audio.wasm - Audio focused build](https://github.com/JorenSix/ffmpeg.audio.wasm)
- [ffmpeg.wasm Documentation](https://ffmpegwasm.netlify.app/)

### 音声解析ライブラリ
- [Essentia - Audio Analysis Library](https://essentia.upf.edu/)
- [librosa - Audio and Music Signal Analysis in Python](https://www.researchgate.net/publication/328777063_librosa_Audio_and_Music_Signal_Analysis_in_Python)

### SQLite / Go
- [modernc.org/sqlite - Go Packages](https://pkg.go.dev/modernc.org/sqlite)
- [go-sqlite-bench - Benchmarks](https://github.com/cvilsmeier/go-sqlite-bench)
- [SQLite Best Practices - Medium](https://medium.com/@firmanbrilian/best-practices-for-managing-schema-indexes-and-storage-in-sqlite-for-data-engineering-c74f71056518)

### AI / Claude API
- [Claude Structured Outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)
- [Claude Skills: Audio AI Expert - Medium](https://medium.com/cochl/claude-skills-transform-claude-into-an-audio-ai-expert-ad738131edc8)
- [Audio Analysis MCP Server](https://skywork.ai/skypage/en/ai-engineer-audio-analysis/1981582128834473984)
- [Music Analysis MCP Server](https://playbooks.com/mcp/hugohow/mcp-music-analysis)
- [Large File Upload System Design - Medium](https://medium.com/@aditimishra_541/large-audio-video-upload-system-design-807af7f53f01)
- [Chunked Upload Guide - Medium](https://medium.com/@gokulofficial18602/key-considerations-a9a88eff81b1)
