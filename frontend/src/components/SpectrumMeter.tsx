"use client";

import { useRef, useEffect } from "react";

interface SpectrumMeterProps {
  frequencyData: Uint8Array | null;
  sampleRate?: number;
}

const FREQ_LABELS = ["60", "125", "250", "500", "1k", "2k", "4k", "8k", "16k"];

export default function SpectrumMeter({
  frequencyData,
  sampleRate = 44100,
}: SpectrumMeterProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !frequencyData) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    const binCount = frequencyData.length;
    const barCount = 64;
    const barWidth = (w - 20) / barCount;
    const nyquist = sampleRate / 2;

    // Draw bars with log-scale frequency mapping
    for (let i = 0; i < barCount; i++) {
      const freqRatio = Math.pow(i / barCount, 2);
      const binIndex = Math.floor(freqRatio * binCount);
      const value = frequencyData[Math.min(binIndex, binCount - 1)];
      const barHeight = (value / 255) * (h - 20);

      const hue = 200 + (value / 255) * 60;
      ctx.fillStyle = `hsl(${hue}, 70%, ${40 + (value / 255) * 30}%)`;
      ctx.fillRect(10 + i * barWidth, h - 20 - barHeight, barWidth - 1, barHeight);
    }

    // Frequency labels
    ctx.fillStyle = "#6b7280";
    ctx.font = "9px sans-serif";
    ctx.textAlign = "center";
    FREQ_LABELS.forEach((label, i) => {
      const freq =
        [60, 125, 250, 500, 1000, 2000, 4000, 8000, 16000][i];
      const ratio = Math.sqrt(freq / nyquist);
      const x = 10 + ratio * (w - 20);
      if (x < w - 10) {
        ctx.fillText(label, x, h - 4);
      }
    });
  }, [frequencyData, sampleRate]);

  return (
    <div>
      <h4 className="mb-1 text-xs font-semibold text-gray-400">スペクトラム</h4>
      <canvas
        ref={canvasRef}
        width={320}
        height={120}
        className="rounded bg-gray-900"
      />
    </div>
  );
}
