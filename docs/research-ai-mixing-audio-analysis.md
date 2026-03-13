# AI ミキシング・マスタリング & 音声分析技術 調査レポート

調査日: 2026-03-11

---

## 1. AIによるミキシング・マスタリングの最新事例（2024-2026年）

### 1.1 AIマスタリングサービス

#### iZotope Ozone 12
- 業界標準のAIマスタリングツール
- **Master Assistant** がトラックを分析し、EQ・ダイナミクス・ステレオ幅・ラウドネス設定をジャンルやリファレンストラックに合わせて自動提案
- Vintage モジュールによるアナログ的な温かみの付加
- **Tonal Balance Control** による周波数バランスの一貫性チェック
- **Spectral Shaper** による高度なスペクトル制御

#### LANDR
- 最も広く使われているAIマスタリングサービス
- Web版からDAW内で使えるプラグイン版（LANDR Mastering Plugin）に進化
- ジャンルに応じた自動マスタリング
- インディーミュージシャン・プロデューサー・クリエイターに広く利用

#### Sonible smart:engine シリーズ
- **smart:EQ 4**: AIが音声を分析しカスタムEQカーブを自動構築
  - Universal設定 + 21種の楽器/ボーカル設定 + 22種のジャンルプロファイル
  - Smart Filter による適応型アルゴリズム
- **smart:comp 2**: コンテキスト認識型のコンプレッション
- **pure:bundle**: クリエイター向けAIプラグインスイート
- **FAST Bundle**: コンプレッサー、EQ、リバーブ、リミッター、Reveal（スペクトラルサイドチェーン）

#### BandLab Mastering
- 無料・無制限のオンラインAIマスタリング
- モバイル対応（ポケットの中のAIマスタリング）

### 1.2 AI搭載ミキシングプラグイン

#### iZotope Neutron 5
- 11種類のプラグインを内蔵（単体利用またはメインプラグイン内で統合利用）
- EQ、コンプレッション、トランジェントシェイピング、サチュレーション、アンマスキング
- **Mix Assistant** が Tone / Dynamics / Saturation / Width のマクロコントロールを提供
- **Intent Controls** による音楽的方向性に焦点を当てた制御

#### Gullfoss (Soundtheory)
- インテリジェントEQ
- 信号分析とリアルタイム調整
- 従来のEQパラメータを5つのコントロールに置き換え

#### その他注目ツール
- **TDR Nova**: 無料のインテリジェントEQ
- **ReaPlugs VST FX Suite**: 無料のVSTプラグインスイート

### 1.3 オープンソースの音声解析・ミックス分析ツール

#### Matchering 2.0
- **GitHub**: https://github.com/sergree/matchering
- オープンソースのオーディオマッチング＆マスタリングツール
- リファレンストラックとターゲットトラックをマッチング
- **マッチング項目**: RMS、周波数特性(FR)、ピーク振幅、ステレオ幅
- Python 3.8以上、RAM 4GB以上で動作
- Docker Image / Python Library / Desktop App / ComfyUI Node として利用可能
- **本プロジェクトとの関連性が非常に高い**

#### Sonic Visualiser
- オーディオの可視化・分析・アノテーションツール
- v5.2.1（2025年3月リリース）
- 高度にカスタマイズ可能な詳細可視化

#### pyAudioAnalysis
- オーディオ信号分析のためのオープンソースPythonライブラリ
- 特徴抽出、音声信号の分類、コンテンツの可視化

#### Spectralify
- 包括的なスペクトル・音楽特徴量をオーディオファイルから抽出
- 単曲/アルバム/ライブラリ全体の処理に対応
- 可視化・統計分析機能

---

## 2. 音声分析に使える技術・ライブラリ

### 2.1 主要Pythonライブラリ

| ライブラリ | 用途 | 特徴 |
|-----------|------|------|
| **librosa** | MIR・音声分析 | STFT、CQT、特徴量抽出、ピッチ検出、テンポ解析 |
| **essentia** | 音声分析・MIR | C++ベース高速処理、Python/JSバインディング、ディープラーニング推論 |
| **pyloudnorm** | ラウドネス測定 | ITU-R BS.1770-4準拠、NumPy/SciPyのみ依存 |
| **pydub** | 音声加工 | 簡易的な音声操作（カット、結合、フォーマット変換） |
| **scipy.signal** | 信号処理 | フィルタリング、スペクトル解析、窓関数 |
| **matchering** | リファレンスマスタリング | RMS/FR/ピーク/ステレオ幅のマッチング |
| **pyAudioAnalysis** | 音声特徴抽出 | 分類、セグメンテーション、可視化 |

### 2.2 スペクトル分析の実装

#### FFT（高速フーリエ変換）
- 時間領域の信号を周波数領域に変換
- 全体的な周波数構成の把握に使用

#### STFT（短時間フーリエ変換）
- 時間-周波数表現を得る基本手法
- librosaでの実装:
```python
import librosa
y, sr = librosa.load('audio.wav')
S = librosa.stft(y, n_fft=2048, hop_length=512)
S_db = librosa.amplitude_to_db(abs(S))
```

#### メルスペクトログラム
- 人間の聴覚特性に基づいた周波数スケール
- 音楽ジャンル分類や音色分析に有効
```python
mel_spec = librosa.feature.melspectrogram(y=y, sr=sr, n_mels=128)
```

#### CQT（Constant-Q Transform）
- 音楽的な周波数分解能（低域は粗く、高域は細かく）
- 和声分析に適する

### 2.3 ラウドネス測定（LUFS）

**pyloudnorm** による実装:
```python
import soundfile as sf
import pyloudnorm as pyln

data, rate = sf.read('audio.wav')
meter = pyln.Meter(rate)  # BS.1770 meter

# Integrated loudness（全体のラウドネス）
loudness = meter.integrated_loudness(data)

# ラウドネスノーマライズ（-12 dB LUFSに）
normalized = pyln.normalize.loudness(data, loudness, -12.0)
```

**測定種別**:
- **Momentary**: 400ms スライディングウィンドウ（ゲートなし）
- **Short-term**: 3秒 スライディングウィンドウ（ゲートなし）
- **Integrated**: 全体のラウドネス（ゲート付き）

**Essentia** による EBU R128 準拠測定:
- `LoudnessEBUR128` アルゴリズムで Momentary / Short-term / Integrated すべて計算可能

### 2.4 トランジェント検出アルゴリズム

#### アプローチ
1. **STFTベース**: 反復的にSTFTを計算し、急激なスペクトル変化を検出（F-measure 90-91%）
2. **Onset Detection（librosa）**: スペクトラルフラックスやエネルギー変化に基づくオンセット検出
3. **ウェーブレット領域のマッチング追跡**: 過渡的情報をサポート信号として再構成
4. **スペクトル振幅の時間変化**: 5連続フレームの振幅変化を平均化し、最大振幅増加点を検出

#### librosaでのオンセット検出:
```python
onset_frames = librosa.onset.onset_detect(y=y, sr=sr)
onset_times = librosa.frames_to_time(onset_frames, sr=sr)

# オンセット強度関数
onset_env = librosa.onset.onset_strength(y=y, sr=sr)
```

### 2.5 ステレオイメージ分析

#### Mid/Side 変換
```python
import numpy as np

# L/R → M/S 変換
mid = (left + right) / np.sqrt(2)
side = (left - right) / np.sqrt(2)
```

#### ステレオ幅の数値化
- **M/S比**: Side信号のRMS / Mid信号のRMS
- Side成分が大きいほどステレオ幅が広い
- Mid成分を増幅 → ナロー化、Side成分を増幅 → ワイド化

#### 相関係数による分析
```python
correlation = np.corrcoef(left, right)[0, 1]
# 1.0 = 完全モノラル, 0.0 = 無相関, -1.0 = 完全逆相
```

---

## 3. 音源分析のための具体的な特徴量

### 3.1 スペクトル特徴量

#### スペクトラルセントロイド
- スペクトルの「重心」を示す
- 音の明るさ（brightness）の指標
```python
centroid = librosa.feature.spectral_centroid(y=y, sr=sr)
```

#### スペクトラルフラットネス（Wiener Entropy）
- パワースペクトルの均一性を示す
- 値が高い → ノイズ的、値が低い → トーナル（音程的）
```python
flatness = librosa.feature.spectral_flatness(y=y)
```

#### スペクトラルバンドウィズ
- スペクトルの広がりを示す
```python
bandwidth = librosa.feature.spectral_bandwidth(y=y, sr=sr)
```

#### スペクトラルロールオフ
- スペクトルエネルギーの指定割合（通常85%）が含まれる周波数
```python
rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)
```

#### スペクトラルコントラスト
- 各周波数帯のピークとバレーの差分
```python
contrast = librosa.feature.spectral_contrast(y=y, sr=sr)
```

#### スペクトラルクレストファクター
- 最大マグニチュード / マグニチュードの合計
- 高い → トーナル、低い → ノイズ的

### 3.2 ダイナミクス特徴量

#### ダイナミックレンジ
```python
# RMSベースのダイナミックレンジ
rms = librosa.feature.rms(y=y)
dynamic_range_db = 20 * np.log10(rms.max() / rms.min())
```

#### クレストファクター（時間領域）
```python
peak = np.max(np.abs(y))
rms_value = np.sqrt(np.mean(y**2))
crest_factor = peak / rms_value
crest_factor_db = 20 * np.log10(crest_factor)
```
- コンプレッションの度合いを示す指標
- 値が小さい → 強くコンプレッションされている

#### LUFS測定
| 種別 | ウィンドウ | 用途 |
|------|----------|------|
| Momentary | 400ms | 瞬間的なラウドネス変化 |
| Short-term | 3秒 | 短期的なラウドネス傾向 |
| Integrated | 全体 | 楽曲全体のラウドネス |

### 3.3 ステレオ幅の数値化手法

| 手法 | 計算方法 | 範囲 |
|------|---------|------|
| **M/S比** | RMS(Side) / RMS(Mid) | 0（モノ）〜∞（完全逆相） |
| **相関係数** | corrcoef(L, R) | -1〜+1 |
| **周波数帯域別ステレオ幅** | 帯域ごとにM/S比を計算 | 帯域別の値 |
| **パンニングポジション** | atan2(R-L, R+L) | -π/2〜+π/2 |

### 3.4 本プロジェクトで活用すべき特徴量まとめ

ミックス分析において、リファレンスとの差分を検出するために以下の特徴量が有効:

| カテゴリ | 特徴量 | 分析対象 |
|---------|--------|---------|
| **EQ/トーナルバランス** | スペクトラルセントロイド、帯域別RMS、スペクトラルロールオフ | 周波数バランスの差分 |
| **コンプレッション** | クレストファクター、ダイナミックレンジ、RMS推移 | ダイナミクスの差分 |
| **トランジェント** | オンセット強度、アタックタイム分析 | パンチ感・アタック感 |
| **ラウドネス** | LUFS（Integrated/Short-term/Momentary） | 全体的な音量感 |
| **ステレオ** | M/S比、相関係数、帯域別ステレオ幅 | 空間的な広がり |
| **音色** | スペクトラルフラットネス、スペクトラルコントラスト、MFCC | 音色の質感 |

---

## Sources

- [7 Best AI Tools for Effortless Mixing](http://www.inlandecho.com/posts/7-best-ai-tools-for-effortless-mixing-mastering-2025-guide-for-musicians-and-producers)
- [Best AI Music Plugins for Producers in 2025](https://www.mureka.ai/hub/aimusic/the-best-ai-plugins-for-music//)
- [15 Must-Have AI Plugins for Music Production in 2026](https://www.makeasong.co/ai-plugins-for-music-production/)
- [Best AI Plugins For Musicians 2026](https://integraudio.com/best-ai-plugins-for-musicians/)
- [How Sonible smart:EQ 4 offers a glimpse into the future of AI mixing](https://musictech.com/reviews/sonible-smarteq-4-review-future-of-ai-mixing/)
- [Master the Mix: Neutron 4 vs Sonible Smart Bundle](https://www.toolify.ai/ai-news/master-the-mix-neutron-4-vs-sonible-smart-bundle-1079230)
- [Matchering - Open Source Audio Matching and Mastering](https://github.com/sergree/matchering)
- [Sonic Visualiser](https://www.sonicvisualiser.org/)
- [librosa: Audio and Music Signal Analysis in Python](https://librosa.org/doc-playground/main/_modules/librosa/feature/spectral.html)
- [Essentia Documentation](https://essentia.upf.edu/)
- [pyloudnorm - GitHub](https://github.com/csteinmetz1/pyloudnorm)
- [pyloudnorm - PyPI](https://pypi.org/project/pyloudnorm/)
- [LoudnessEBUR128 - Essentia](https://essentia.upf.edu/reference/streaming_LoudnessEBUR128.html)
- [Transient Detection Algorithm for Audio Using STFT](https://ismir2011.ismir.net/papers/PS2-6.pdf)
- [Onset Detection - AudioLabs Erlangen](https://www.audiolabs-erlangen.de/resources/MIR/FMP/C6/C6S1_OnsetDetection.html)
- [Audio Signal Processing: Panning and Stereo Width in Python](https://www.sbehrens4d.com/posts/python_dsp_1_panning.html)
- [Stereo Imaging in Mastering](https://www.production-expert.com/production-expert-1/stereo-imaging-in-mastering)
- [Advanced Techniques in Stereo Width and Imaging](https://www.masteringthemix.com/blogs/learn/advanced-techniques-in-stereo-width-and-imaging-when-mastering)
- [matchering - PyPI](https://pypi.org/project/matchering/)
- [Spectralify - GitHub](https://github.com/Luke-Cutter/Spectralify)
- [pyAudioAnalysis - PLOS One](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0144610)
- [Decoding the Symphony of Sound - Towards Data Science](https://towardsdatascience.com/decoding-the-symphony-of-sound-audio-signal-processing-for-musical-engineering-c66f09a4d0f5/)
- [FreeCodeCamp - How to Use Python to Detect Music Onsets](https://www.freecodecamp.org/news/use-python-to-detect-music-onsets)
