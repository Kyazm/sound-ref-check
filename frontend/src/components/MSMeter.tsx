"use client";

import { useRef, useEffect } from "react";

interface MSMeterProps {
  midDB: number;
  sideDB: number;
}

export default function MSMeter({ midDB, sideDB }: MSMeterProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    const minDB = -60;
    const maxDB = 0;

    const drawBar = (x: number, db: number, color: string, label: string) => {
      const clampedDB = Math.max(minDB, Math.min(maxDB, db));
      const barHeight = ((clampedDB - minDB) / (maxDB - minDB)) * (h - 30);

      ctx.fillStyle = "#1f2937";
      ctx.fillRect(x, 10, 30, h - 30);

      ctx.fillStyle = color;
      ctx.fillRect(x, h - 20 - barHeight, 30, barHeight);

      ctx.fillStyle = "#9ca3af";
      ctx.font = "10px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(label, x + 15, h - 4);
      ctx.fillText(
        isFinite(db) ? `${db.toFixed(1)}` : "-inf",
        x + 15,
        8,
      );
    };

    drawBar(15, midDB, "#3b82f6", "Mid");
    drawBar(65, sideDB, "#a855f7", "Side");

    // dB scale
    ctx.fillStyle = "#4b5563";
    ctx.font = "8px sans-serif";
    ctx.textAlign = "right";
    for (let db = 0; db >= minDB; db -= 12) {
      const y = h - 20 - ((db - minDB) / (maxDB - minDB)) * (h - 30);
      ctx.fillText(`${db}`, 12, y + 3);
    }
  }, [midDB, sideDB]);

  return (
    <div>
      <h4 className="mb-1 text-xs font-semibold text-gray-400">M/Sメーター</h4>
      <canvas
        ref={canvasRef}
        width={110}
        height={120}
        className="rounded bg-gray-900"
      />
    </div>
  );
}
