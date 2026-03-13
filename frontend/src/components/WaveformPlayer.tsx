"use client";

import { useRef, useEffect, useState, useCallback } from "react";
import WaveSurfer from "wavesurfer.js";
import RegionsPlugin, { type Region } from "wavesurfer.js/dist/plugins/regions.esm.js";

interface WaveformPlayerProps {
  url: string;
  onReady?: (audioElement: HTMLMediaElement) => void;
  onRegionChange?: (start: number, end: number) => void;
  enableRegion?: boolean;
}

export default function WaveformPlayer({
  url,
  onReady,
  onRegionChange,
  enableRegion = true,
}: WaveformPlayerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const wavesurferRef = useRef<WaveSurfer | null>(null);
  const regionsRef = useRef<RegionsPlugin | null>(null);
  const regionRef = useRef<Region | null>(null);
  const onReadyRef = useRef(onReady);
  const onRegionChangeRef = useRef(onRegionChange);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [regionStart, setRegionStart] = useState(0);
  const [regionEnd, setRegionEnd] = useState(0);

  useEffect(() => {
    onReadyRef.current = onReady;
  }, [onReady]);

  useEffect(() => {
    onRegionChangeRef.current = onRegionChange;
  }, [onRegionChange]);

  useEffect(() => {
    if (!containerRef.current) return;

    const regions = enableRegion ? RegionsPlugin.create() : null;
    regionsRef.current = regions;

    const ws = WaveSurfer.create({
      container: containerRef.current,
      waveColor: "#4b5563",
      progressColor: "#3b82f6",
      cursorColor: "#60a5fa",
      height: 80,
      barWidth: 2,
      barGap: 1,
      barRadius: 2,
      url,
      plugins: regions ? [regions] : [],
    });

    ws.on("ready", () => {
      const dur = ws.getDuration();
      setDuration(dur);

      if (regions) {
        const region = regions.addRegion({
          start: 0,
          end: dur,
          color: "rgba(59, 130, 246, 0.15)",
          drag: true,
          resize: true,
        });
        regionRef.current = region;
        setRegionStart(0);
        setRegionEnd(dur);
      }

      const media = ws.getMediaElement();
      if (media && onReadyRef.current) {
        onReadyRef.current(media);
      }
    });

    if (regions) {
      regions.on("region-updated", (region: Region) => {
        setRegionStart(region.start);
        setRegionEnd(region.end);
        onRegionChangeRef.current?.(region.start, region.end);
      });
    }

    ws.on("timeupdate", (time) => setCurrentTime(time));
    ws.on("play", () => setIsPlaying(true));
    ws.on("pause", () => setIsPlaying(false));

    wavesurferRef.current = ws;

    return () => {
      ws.destroy();
      regionRef.current = null;
      regionsRef.current = null;
    };
  }, [url, enableRegion]);

  const togglePlay = useCallback(() => {
    wavesurferRef.current?.playPause();
  }, []);

  const resetRegion = useCallback(() => {
    if (!regionRef.current || !wavesurferRef.current) return;
    const dur = wavesurferRef.current.getDuration();
    regionRef.current.setOptions({ start: 0, end: dur });
    setRegionStart(0);
    setRegionEnd(dur);
    onRegionChangeRef.current?.(0, dur);
  }, []);

  const formatTime = (sec: number) => {
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${s.toString().padStart(2, "0")}`;
  };

  const regionDuration = regionEnd - regionStart;
  const isFullRange = regionStart === 0 && Math.abs(regionEnd - duration) < 0.1;

  return (
    <div className="w-full rounded-lg bg-gray-800 p-3">
      <div ref={containerRef} className="mb-2" />
      <div className="flex items-center gap-3">
        <button
          onClick={togglePlay}
          className="flex h-8 w-8 items-center justify-center rounded-full bg-blue-500 text-white transition-colors hover:bg-blue-600"
          aria-label={isPlaying ? "一時停止" : "再生"}
        >
          {isPlaying ? (
            <svg className="h-4 w-4" viewBox="0 0 24 24" fill="currentColor">
              <rect x="6" y="4" width="4" height="16" />
              <rect x="14" y="4" width="4" height="16" />
            </svg>
          ) : (
            <svg className="h-4 w-4" viewBox="0 0 24 24" fill="currentColor">
              <polygon points="5,3 19,12 5,21" />
            </svg>
          )}
        </button>
        <span className="text-xs text-gray-400">
          {formatTime(currentTime)} / {formatTime(duration)}
        </span>
      </div>
      {enableRegion && duration > 0 && (
        <div className="mt-2 flex items-center gap-2 text-xs text-gray-400">
          <span>
            選択範囲: {formatTime(regionStart)} - {formatTime(regionEnd)} ({formatTime(regionDuration)})
          </span>
          {!isFullRange && (
            <button
              onClick={resetRegion}
              className="rounded bg-gray-700 px-2 py-0.5 text-gray-300 transition-colors hover:bg-gray-600"
            >
              リセット
            </button>
          )}
        </div>
      )}
    </div>
  );
}
