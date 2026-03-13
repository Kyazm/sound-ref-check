"use client";

import { useState, useEffect, useCallback } from "react";
import AudioRecorder from "@/components/AudioRecorder";
import ReportView from "@/components/ReportView";
import AnalysisChart from "@/components/AnalysisChart";
import TextPanel from "@/components/TextPanel";
import ChatPanel from "@/components/ChatPanel";
import LoadingSpinner from "@/components/LoadingSpinner";
import { api } from "@/lib/api";
import type { AnalysisResult } from "@/types";

type Step = 1 | 2 | 3;

export default function RecordPage() {
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState<string | null>(null);
  const [refBlob, setRefBlob] = useState<Blob | null>(null);
  const [inputBlob, setInputBlob] = useState<Blob | null>(null);
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [normalizeLoudness, setNormalizeLoudness] = useState(false);

  const step: Step = !refBlob ? 1 : !inputBlob ? 2 : 3;

  useEffect(() => {
    async function loadDevices() {
      try {
        // Request permission first to get labeled devices
        await navigator.mediaDevices.getUserMedia({ audio: true });
        const all = await navigator.mediaDevices.enumerateDevices();
        const audioInputs = all.filter((d) => d.kind === "audioinput");
        setDevices(audioInputs);
        if (audioInputs.length > 0 && !selectedDeviceId) {
          setSelectedDeviceId(audioInputs[0].deviceId);
        }
      } catch {
        setError("マイクへのアクセスが許可されていません");
      }
    }
    loadDevices();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleRefRecorded = useCallback((blob: Blob) => {
    setRefBlob(blob);
  }, []);

  const handleInputRecorded = useCallback((blob: Blob) => {
    setInputBlob(blob);
  }, []);

  const startAnalysis = async () => {
    if (!refBlob || !inputBlob) return;

    setAnalyzing(true);
    setError(null);

    try {
      const refFile = new File([refBlob], "recording-ref.wav", { type: "audio/wav" });
      const inputFile = new File([inputBlob], "recording-input.wav", { type: "audio/wav" });

      const [refRes, inputRes] = await Promise.all([
        api.upload(refFile, "reference"),
        api.upload(inputFile, "input"),
      ]);

      if (refRes.error) {
        setError(`リファレンスのアップロードに失敗: ${refRes.error.message}`);
        setAnalyzing(false);
        return;
      }
      if (inputRes.error) {
        setError(`インプットのアップロードに失敗: ${inputRes.error.message}`);
        setAnalyzing(false);
        return;
      }

      const res = await api.analyzeById(refRes.data!.id, inputRes.data!.id, {
        normalizeLoudness,
        analysisMode: "tone",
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

  const handleReset = () => {
    setRefBlob(null);
    setInputBlob(null);
    setAnalysisResult(null);
    setError(null);
    setAnalyzing(false);
  };

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-bold">録音分析</h1>

      {/* Step indicator */}
      <div className="flex items-center gap-2 text-sm">
        {[
          { n: 1, label: "リファレンス録音" },
          { n: 2, label: "インプット録音" },
          { n: 3, label: "分析" },
        ].map(({ n, label }) => (
          <div key={n} className="flex items-center gap-2">
            {n > 1 && <div className="h-px w-6 bg-gray-700" />}
            <div
              className={`flex h-6 w-6 items-center justify-center rounded-full text-xs font-bold ${
                step === n
                  ? "bg-blue-500 text-white"
                  : step > n
                    ? "bg-green-600 text-white"
                    : "bg-gray-700 text-gray-400"
              }`}
            >
              {step > n ? "\u2713" : n}
            </div>
            <span
              className={step === n ? "text-white" : "text-gray-500"}
            >
              {label}
            </span>
          </div>
        ))}
      </div>

      {/* Device selector */}
      {devices.length > 0 && (
        <div className="flex items-center gap-3">
          <label className="text-sm text-gray-400">入力デバイス:</label>
          <select
            value={selectedDeviceId ?? ""}
            onChange={(e) => setSelectedDeviceId(e.target.value)}
            className="rounded-lg border border-gray-700 bg-gray-800 px-3 py-1.5 text-sm text-gray-200"
          >
            {devices.map((d) => (
              <option key={d.deviceId} value={d.deviceId}>
                {d.label || `デバイス ${d.deviceId.slice(0, 8)}`}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Recording section */}
      {!analysisResult && (
        <div className="grid gap-6 md:grid-cols-2">
          <AudioRecorder
            label="リファレンス録音"
            deviceId={selectedDeviceId}
            onRecorded={handleRefRecorded}
          />
          <AudioRecorder
            label="インプット録音"
            deviceId={selectedDeviceId}
            onRecorded={handleInputRecorded}
            disabled={!refBlob}
          />
        </div>
      )}

      {/* Analyze controls */}
      {refBlob && inputBlob && !analysisResult && !analyzing && (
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
            className="rounded-lg bg-blue-500 px-8 py-3 text-lg font-semibold text-white transition-colors hover:bg-blue-600"
          >
            分析開始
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
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold">分析結果</h2>
            <button
              onClick={handleReset}
              className="rounded-lg bg-gray-700 px-4 py-2 text-sm text-gray-300 transition-colors hover:bg-gray-600"
            >
              新しい録音
            </button>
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
