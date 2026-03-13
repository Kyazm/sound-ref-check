"use client";

import { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { api } from "@/lib/api";
import type { UploadResponse } from "@/types";

interface AudioUploaderProps {
  role: "reference" | "input";
  onUpload: (response: UploadResponse) => void;
}

const ACCEPT_TYPES: Record<string, string[]> = {
  "audio/wav": [".wav"],
  "audio/flac": [".flac"],
  "audio/mpeg": [".mp3"],
  "audio/aac": [".aac"],
  "audio/ogg": [".ogg"],
};

export default function AudioUploader({ role, onUpload }: AudioUploaderProps) {
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [result, setResult] = useState<UploadResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      const file = acceptedFiles[0];
      if (!file) return;

      setUploading(true);
      setProgress(0);
      setError(null);
      setResult(null);

      // Simulate progress since fetch doesn't support progress
      const progressInterval = setInterval(() => {
        setProgress((prev) => Math.min(prev + 10, 90));
      }, 200);

      try {
        const res = await api.upload(file, role);
        clearInterval(progressInterval);
        setProgress(100);

        if (res.error) {
          setError(res.error.message);
        } else if (res.data) {
          setResult(res.data);
          onUpload(res.data);
        }
      } catch (err) {
        clearInterval(progressInterval);
        setError(err instanceof Error ? err.message : "アップロードに失敗しました");
      } finally {
        setUploading(false);
      }
    },
    [role, onUpload],
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPT_TYPES,
    maxFiles: 1,
    disabled: uploading,
  });

  const label = role === "reference" ? "リファレンス" : "インプット";

  return (
    <div className="w-full">
      <h3 className="mb-2 text-sm font-semibold text-gray-300">
        {label}音源をアップロード
      </h3>

      <div
        {...getRootProps()}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed p-8 transition-colors ${
          isDragActive
            ? "border-blue-500 bg-blue-500/10"
            : "border-gray-600 hover:border-gray-400"
        } ${uploading ? "pointer-events-none opacity-50" : ""}`}
      >
        <input {...getInputProps()} />
        {isDragActive ? (
          <p className="text-blue-400">ここにドロップしてください</p>
        ) : (
          <p className="text-gray-400">
            ドラッグ&ドロップ または クリックしてファイルを選択
          </p>
        )}
        <p className="mt-1 text-xs text-gray-500">
          WAV, FLAC, MP3, AAC, OGG対応
        </p>
      </div>

      {uploading && (
        <div className="mt-3">
          <div className="h-2 overflow-hidden rounded-full bg-gray-700">
            <div
              className="h-full rounded-full bg-blue-500 transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
          <p className="mt-1 text-xs text-gray-400">
            アップロード中... {progress}%
          </p>
        </div>
      )}

      {error && (
        <p className="mt-2 text-sm text-red-400">{error}</p>
      )}

      {result && (
        <div className="mt-3 rounded-lg bg-gray-800 p-3 text-sm">
          <p className="text-white">{result.filename}</p>
          {result.fingerprint_status === "matched" && (
            <p className="text-green-400">
              {result.track_title}
              {result.artist_name && ` - ${result.artist_name}`}
              {result.acoustid_score != null && (
                <span className="ml-2 text-xs opacity-75">
                  (一致度: {Math.round(result.acoustid_score * 100)}%)
                </span>
              )}
            </p>
          )}
          {result.fingerprint_status === "no_match" && (
            <p className="text-yellow-400">
              楽曲情報: データベースに一致する楽曲が見つかりませんでした
            </p>
          )}
          {result.fingerprint_status === "error" && (
            <p className="text-red-400">楽曲情報: 取得に失敗しました</p>
          )}
          <p className="text-xs text-gray-500">
            {result.format} | {result.sample_rate}Hz | {result.channels}ch |{" "}
            {result.duration_sec.toFixed(1)}秒
          </p>
        </div>
      )}
    </div>
  );
}
