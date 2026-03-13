"use client";

import { useRef, useEffect } from "react";

interface RMSMeterProps {
  rmsLeft: number;
  rmsRight: number;
  peakLeft: number;
  peakRight: number;
}

export default function RMSMeter({
  rmsLeft,
  rmsRight,
  peakLeft,
  peakRight,
}: RMSMeterProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const peakHoldLeft = useRef(-Infinity);
  const peakHoldRight = useRef(-Infinity);

  useEffect(() => {
    if (peakLeft > peakHoldLeft.current) peakHoldLeft.current = peakLeft;
    if (peakRight > peakHoldRight.current) peakHoldRight.current = peakRight;

    // Decay peak hold
    const decay = () => {
      peakHoldLeft.current -= 0.5;
      peakHoldRight.current -= 0.5;
    };
    const timer = setTimeout(decay, 1000);
    return () => clearTimeout(timer);
  }, [peakLeft, peakRight]);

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

    const drawMeter = (
      x: number,
      rms: number,
      peak: number,
      label: string,
    ) => {
      const rmsDB = Math.max(minDB, Math.min(maxDB, rms));
      const peakDB = Math.max(minDB, Math.min(maxDB, peak));

      const barHeight = ((rmsDB - minDB) / (maxDB - minDB)) * (h - 30);
      const peakY = h - 20 - ((peakDB - minDB) / (maxDB - minDB)) * (h - 30);

      // Background
      ctx.fillStyle = "#1f2937";
      ctx.fillRect(x, 10, 24, h - 30);

      // RMS bar with gradient
      const grad = ctx.createLinearGradient(0, h - 20, 0, 10);
      grad.addColorStop(0, "#22c55e");
      grad.addColorStop(0.6, "#eab308");
      grad.addColorStop(1, "#ef4444");
      ctx.fillStyle = grad;
      ctx.fillRect(x, h - 20 - barHeight, 24, barHeight);

      // Peak hold line
      if (isFinite(peakDB)) {
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(x, peakY, 24, 2);
      }

      // Label
      ctx.fillStyle = "#9ca3af";
      ctx.font = "9px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(label, x + 12, h - 4);

      // dBFS value
      ctx.fillText(
        isFinite(rms) ? `${rms.toFixed(1)}` : "-inf",
        x + 12,
        8,
      );
    };

    drawMeter(15, rmsLeft, peakHoldLeft.current, "L");
    drawMeter(50, rmsRight, peakHoldRight.current, "R");

    // dB scale
    ctx.fillStyle = "#4b5563";
    ctx.font = "8px sans-serif";
    ctx.textAlign = "right";
    for (let db = 0; db >= minDB; db -= 12) {
      const y = h - 20 - ((db - minDB) / (maxDB - minDB)) * (h - 30);
      ctx.fillText(`${db}`, 12, y + 3);
    }
  }, [rmsLeft, rmsRight, peakLeft, peakRight]);

  return (
    <div>
      <h4 className="mb-1 text-xs font-semibold text-gray-400">
        RMS / dBFSメーター
      </h4>
      <canvas
        ref={canvasRef}
        width={90}
        height={120}
        className="rounded bg-gray-900"
      />
    </div>
  );
}
