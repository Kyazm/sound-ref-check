"use client";

import { useState, useCallback } from "react";
import AudioUploader from "@/components/AudioUploader";
import WaveformPlayer from "@/components/WaveformPlayer";
import AnalysisChart from "@/components/AnalysisChart";
import TextPanel from "@/components/TextPanel";
import ReportView from "@/components/ReportView";
import ChatPanel from "@/components/ChatPanel";
import SpectrumMeter from "@/components/SpectrumMeter";
import RMSMeter from "@/components/RMSMeter";
import LoadingSpinner from "@/components/LoadingSpinner";
import { useAudioAnalyser } from "@/hooks/useAudioAnalyser";
import { api } from "@/lib/api";
import type { UploadResponse, AnalysisResult } from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Home() {
  const [reference, setReference] = useState<UploadResponse | null>(null);
  const [input, setInput] = useState<UploadResponse | null>(null);
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [refRegion, setRefRegion] = useState<{ start: number; end: number } | null>(null);
  const [inputRegion, setInputRegion] = useState<{ start: number; end: number } | null>(null);
  const [normalizeLoudness, setNormalizeLoudness] = useState(false);

  const refAnalyser = useAudioAnalyser();
  const inputAnalyser = useAudioAnalyser();

  const handleReferenceUpload = useCallback((res: UploadResponse) => {
    setReference(res);
    setAnalysisResult(null);
  }, []);

  const handleInputUpload = useCallback((res: UploadResponse) => {
    setInput(res);
    setAnalysisResult(null);
  }, []);

  const startAnalysis = async () => {
    if (!reference || !input) return;

    setAnalyzing(true);
    setError(null);

    try {
      const trimmedRef =
        refRegion && (refRegion.start !== 0 || Math.abs(refRegion.end - reference.duration_sec) > 0.1)
          ? refRegion
          : undefined;
      const trimmedInput =
        inputRegion && (inputRegion.start !== 0 || Math.abs(inputRegion.end - input.duration_sec) > 0.1)
          ? inputRegion
          : undefined;
      const res = await api.analyzeById(reference.id, input.id, {
        refRegion: trimmedRef,
        inputRegion: trimmedInput,
        normalizeLoudness,
      });

      if (res.error) {
        setError(res.error.message);
        setAnalyzing(false);
        return;
      }

      const sessionId = res.data?.session_id;
      if (!sessionId) {
        setError("セッションIDが取得できませんでした");
        setAnalyzing(false);
        return;
      }

      // Poll for results
      let retries = 0;
      const poll = async () => {
        if (retries++ > 60) {
          setError("分析がタイムアウトしました");
          setAnalyzing(false);
          return;
        }
        const result = await api.getAnalysis(sessionId);
        if (result.data) {
          if (result.data.status === "completed" || result.data.report) {
            setAnalysisResult(result.data);
            setAnalyzing(false);
          } else if (result.data.status === "failed") {
            setError("分析に失敗しました");
            setAnalyzing(false);
          } else {
            setTimeout(poll, 2000);
          }
        } else if (result.error) {
          setError(result.error.message);
          setAnalyzing(false);
        } else {
          setTimeout(poll, 2000);
        }
      };
      await poll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "分析に失敗しました");
      setAnalyzing(false);
    }
  };

  const handleRefWaveformReady = useCallback(
    (audioElement: HTMLMediaElement) => {
      refAnalyser.connect(audioElement);
    },
    [refAnalyser],
  );

  const handleInputWaveformReady = useCallback(
    (audioElement: HTMLMediaElement) => {
      inputAnalyser.connect(audioElement);
    },
    [inputAnalyser],
  );

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-bold">ミックス分析</h1>

      {/* Upload Section */}
      <div className="grid gap-6 md:grid-cols-2">
        <div>
          <AudioUploader role="reference" onUpload={handleReferenceUpload} />
          {reference && (
            <div className="mt-3">
              <WaveformPlayer
                url={`${API_BASE}/api/audio/${reference.id}/stream`}
                onReady={handleRefWaveformReady}
                onRegionChange={(start, end) => setRefRegion({ start, end })}
              />
            </div>
          )}
          {refAnalyser.isConnected && (
            <div className="mt-3 flex flex-wrap gap-3">
              <SpectrumMeter frequencyData={refAnalyser.frequencyData} />
              <RMSMeter
                rmsLeft={refAnalyser.rmsLeft}
                rmsRight={refAnalyser.rmsRight}
                peakLeft={refAnalyser.peakLeft}
                peakRight={refAnalyser.peakRight}
              />
            </div>
          )}
        </div>

        <div>
          <AudioUploader role="input" onUpload={handleInputUpload} />
          {input && (
            <div className="mt-3">
              <WaveformPlayer
                url={`${API_BASE}/api/audio/${input.id}/stream`}
                onReady={handleInputWaveformReady}
                onRegionChange={(start, end) => setInputRegion({ start, end })}
              />
            </div>
          )}
          {inputAnalyser.isConnected && (
            <div className="mt-3 flex flex-wrap gap-3">
              <SpectrumMeter frequencyData={inputAnalyser.frequencyData} />
              <RMSMeter
                rmsLeft={inputAnalyser.rmsLeft}
                rmsRight={inputAnalyser.rmsRight}
                peakLeft={inputAnalyser.peakLeft}
                peakRight={inputAnalyser.peakRight}
              />
            </div>
          )}
        </div>
      </div>

      {/* Analyze Controls */}
      {reference && input && !analysisResult && (
        <div className="flex flex-col items-center gap-3">
          <label className="flex cursor-pointer items-center gap-2 rounded-lg bg-gray-800 px-4 py-2 text-sm text-gray-300 transition-colors hover:bg-gray-700">
            <input
              type="checkbox"
              checked={normalizeLoudness}
              onChange={(e) => setNormalizeLoudness(e.target.checked)}
              className="rounded border-gray-600 bg-gray-700 text-blue-500 focus:ring-blue-500"
            />
            <span>ラウドネスを揃える</span>
            <span className="text-xs text-gray-500">(マスタリング済み音源との比較用)</span>
          </label>
          <button
            onClick={startAnalysis}
            disabled={analyzing}
            className="rounded-lg bg-blue-500 px-8 py-3 text-lg font-semibold text-white transition-colors hover:bg-blue-600 disabled:opacity-50"
          >
            {analyzing ? "分析中..." : "分析開始"}
          </button>
        </div>
      )}

      {/* Loading */}
      {analyzing && <LoadingSpinner message="AIが音源を分析しています..." />}

      {/* Error */}
      {error && (
        <div className="rounded-lg bg-red-900/30 p-4 text-red-400">
          {error}
        </div>
      )}

      {/* Results */}
      {analysisResult?.report && (
        <div className="space-y-6">
          <h2 className="text-xl font-bold">分析結果</h2>

          <div className="grid gap-4 text-sm md:grid-cols-2">
            <div className="rounded-lg bg-gray-800 p-3">
              <p className="text-xs text-gray-400">リファレンス</p>
              <p className="font-medium text-white">
                {reference?.track_title || reference?.filename || "不明"}
              </p>
            </div>
            <div className="rounded-lg bg-gray-800 p-3">
              <p className="text-xs text-gray-400">インプット</p>
              <p className="font-medium text-white">
                {input?.track_title || input?.filename || "不明"}
              </p>
            </div>
          </div>

          <ReportView report={analysisResult.report} />

          <div className="rounded-lg bg-gray-800 p-4">
            <AnalysisChart eqAnalysis={analysisResult.report.eq_analysis} />
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <TextPanel
              title="ダイナミクス分析"
              content={analysisResult.report.dynamics_summary}
            />
            <TextPanel
              title="ステレオイメージ分析"
              content={analysisResult.report.stereo_summary}
            />
          </div>

          <ChatPanel sessionId={analysisResult.session_id} />
        </div>
      )}
    </div>
  );
}
