# 録音分析機能

## 概要
マイクや外部オーディオインターフェースからリアルタイムで録音し、2つの録音の差分を分析する機能。
音源分析（ファイルベース）と同じ分析パイプラインを使用する。

## フロー
1. `/record` ページを開く
2. 入力デバイスを選択（マイク、オーディオインターフェース等）
3. ステップ1: リファレンス録音（開始→停止）
4. ステップ2: インプット録音（開始→停止）
5. ステップ3: 分析開始 → 結果表示

## 技術仕様

### 録音
- Web Audio API (ScriptProcessorNode) で生PCMをキャプチャ
- モノラル、AudioContext.sampleRate (通常44100Hz/48000Hz)
- クライアント側でWAVエンコード（16bit PCM）
- `navigator.mediaDevices.getUserMedia()` でデバイス選択対応

### 分析
- 録音データをWAVファイルとしてバックエンドにアップロード（既存の `/api/upload`）
- 既存の `/api/analyze` で差分分析
- ラウドネスノーマライズ対応

### ファイル構成
- `frontend/src/app/record/page.tsx` — 録音分析ページ
- `frontend/src/components/AudioRecorder.tsx` — 録音UIコンポーネント
- `frontend/src/hooks/useMediaRecorder.ts` — MediaRecorder hook (WAVエンコード含む)

## ナビゲーション
- 「音源分析」(`/`) — ファイルベースの分析
- 「録音分析」(`/record`) — 録音ベースの分析
- 「履歴」(`/history`) — 両方の分析結果を共通で表示
