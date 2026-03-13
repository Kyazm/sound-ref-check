"use client";

import { useEffect, useRef } from "react";
import { useMediaRecorder } from "@/hooks/useMediaRecorder";

interface AudioRecorderProps {
  label: string;
  deviceId: string | null;
  onRecorded: (blob: Blob) => void;
  disabled?: boolean;
}

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${String(s).padStart(2, "0")}`;
}

export default function AudioRecorder({
  label,
  deviceId,
  onRecorded,
  disabled = false,
}: AudioRecorderProps) {
  const { isRecording, audioBlob, audioUrl, duration, startRecording, stopRecording, reset } =
    useMediaRecorder();

  const notifiedBlobRef = useRef<Blob | null>(null);

  useEffect(() => {
    if (audioBlob && audioBlob !== notifiedBlobRef.current) {
      notifiedBlobRef.current = audioBlob;
      onRecorded(audioBlob);
    }
  }, [audioBlob, onRecorded]);

  const handleToggle = async () => {
    if (isRecording) {
      stopRecording();
    } else {
      await startRecording(deviceId ?? undefined);
    }
  };

  const handleReRecord = () => {
    notifiedBlobRef.current = null;
    reset();
  };

  return (
    <div className="rounded-lg border border-gray-700 bg-gray-800 p-4">
      <h3 className="mb-3 text-sm font-semibold text-gray-300">{label}</h3>

      {!audioBlob ? (
        <div className="flex items-center gap-4">
          <button
            onClick={handleToggle}
            disabled={disabled}
            className={`flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-colors disabled:opacity-50 ${
              isRecording
                ? "bg-red-600 text-white hover:bg-red-700"
                : "bg-blue-500 text-white hover:bg-blue-600"
            }`}
          >
            {isRecording ? (
              <>
                <span className="relative flex h-3 w-3">
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-red-300 opacity-75" />
                  <span className="relative inline-flex h-3 w-3 rounded-full bg-red-400" />
                </span>
                録音停止
              </>
            ) : (
              "録音開始"
            )}
          </button>
          {isRecording && (
            <span className="font-mono text-sm text-gray-300">
              {formatTime(duration)}
            </span>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          <div className="flex items-center gap-3">
            <span className="text-xs text-gray-400">
              録音時間: {formatTime(duration)}
            </span>
          </div>
          {audioUrl && (
            <audio controls src={audioUrl} className="w-full" />
          )}
          <button
            onClick={handleReRecord}
            className="rounded-lg bg-gray-700 px-3 py-1.5 text-xs text-gray-300 transition-colors hover:bg-gray-600"
          >
            再録音
          </button>
        </div>
      )}
    </div>
  );
}
