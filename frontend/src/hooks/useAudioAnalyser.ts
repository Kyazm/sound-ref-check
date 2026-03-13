"use client";

import { useRef, useCallback, useState, useEffect } from "react";

interface AudioAnalyserState {
  frequencyData: Uint8Array | null;
  timeDomainData: Uint8Array | null;
  rmsLeft: number;
  rmsRight: number;
  peakLeft: number;
  peakRight: number;
}

export function useAudioAnalyser(fftSize = 2048) {
  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const sourceRef = useRef<MediaElementAudioSourceNode | null>(null);
  const splitterRef = useRef<ChannelSplitterNode | null>(null);
  const analyserLeftRef = useRef<AnalyserNode | null>(null);
  const analyserRightRef = useRef<AnalyserNode | null>(null);
  const rafRef = useRef<number>(0);
  const [state, setState] = useState<AudioAnalyserState>({
    frequencyData: null,
    timeDomainData: null,
    rmsLeft: 0,
    rmsRight: 0,
    peakLeft: -Infinity,
    peakRight: -Infinity,
  });
  const [isConnected, setIsConnected] = useState(false);

  const connect = useCallback(
    (audioElement: HTMLMediaElement) => {
      // Clean up previous connection if exists
      if (sourceRef.current) {
        cancelAnimationFrame(rafRef.current);
        sourceRef.current.disconnect();
        analyserRef.current?.disconnect();
        splitterRef.current?.disconnect();
        analyserLeftRef.current?.disconnect();
        analyserRightRef.current?.disconnect();
        audioContextRef.current?.close();
        sourceRef.current = null;
        analyserRef.current = null;
        splitterRef.current = null;
        analyserLeftRef.current = null;
        analyserRightRef.current = null;
        audioContextRef.current = null;
      }

      const ctx = new AudioContext();
      const source = ctx.createMediaElementSource(audioElement);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = fftSize;

      const splitter = ctx.createChannelSplitter(2);
      const analyserL = ctx.createAnalyser();
      const analyserR = ctx.createAnalyser();
      analyserL.fftSize = fftSize;
      analyserR.fftSize = fftSize;

      source.connect(analyser);
      source.connect(splitter);
      splitter.connect(analyserL, 0);
      splitter.connect(analyserR, 1);
      analyser.connect(ctx.destination);

      audioContextRef.current = ctx;
      analyserRef.current = analyser;
      sourceRef.current = source;
      splitterRef.current = splitter;
      analyserLeftRef.current = analyserL;
      analyserRightRef.current = analyserR;
      setIsConnected(true);

      // Auto-start metering
      cancelAnimationFrame(rafRef.current);
      const autoTick = () => {
        const a = analyser;
        const aL = analyserL;
        const aR = analyserR;
        if (!a || !aL || !aR) return;

        const freqData = new Uint8Array(a.frequencyBinCount);
        const timeData = new Uint8Array(a.frequencyBinCount);
        a.getByteFrequencyData(freqData);
        a.getByteTimeDomainData(timeData);

        const leftTime = new Float32Array(aL.fftSize);
        const rightTime = new Float32Array(aR.fftSize);
        aL.getFloatTimeDomainData(leftTime);
        aR.getFloatTimeDomainData(rightTime);

        let sumL = 0, sumR = 0, peakL = 0, peakR = 0;
        for (let i = 0; i < leftTime.length; i++) {
          sumL += leftTime[i] * leftTime[i];
          sumR += rightTime[i] * rightTime[i];
          peakL = Math.max(peakL, Math.abs(leftTime[i]));
          peakR = Math.max(peakR, Math.abs(rightTime[i]));
        }

        const rmsL = Math.sqrt(sumL / leftTime.length);
        const rmsR = Math.sqrt(sumR / rightTime.length);

        setState({
          frequencyData: freqData,
          timeDomainData: timeData,
          rmsLeft: rmsL > 0 ? 20 * Math.log10(rmsL) : -Infinity,
          rmsRight: rmsR > 0 ? 20 * Math.log10(rmsR) : -Infinity,
          peakLeft: peakL > 0 ? 20 * Math.log10(peakL) : -Infinity,
          peakRight: peakR > 0 ? 20 * Math.log10(peakR) : -Infinity,
        });

        rafRef.current = requestAnimationFrame(autoTick);
      };
      autoTick();
    },
    [fftSize],
  );


  const disconnect = useCallback(() => {
    cancelAnimationFrame(rafRef.current);
    sourceRef.current?.disconnect();
    analyserRef.current?.disconnect();
    splitterRef.current?.disconnect();
    analyserLeftRef.current?.disconnect();
    analyserRightRef.current?.disconnect();
    audioContextRef.current?.close();
    sourceRef.current = null;
    analyserRef.current = null;
    splitterRef.current = null;
    analyserLeftRef.current = null;
    analyserRightRef.current = null;
    audioContextRef.current = null;
    setIsConnected(false);
  }, []);

  useEffect(() => {
    return () => {
      cancelAnimationFrame(rafRef.current);
    };
  }, []);

  return {
    ...state,
    isConnected,
    connect,
    disconnect,
    analyser: analyserRef,
    audioContext: audioContextRef,
  };
}
