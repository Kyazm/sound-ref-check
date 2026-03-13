// M/S AudioWorklet Processor
// This file is used as inline source in useMidSide.ts
// It is NOT imported directly - kept here for reference only.

export const MS_PROCESSOR_CODE = `
class MSProcessor extends AudioWorkletProcessor {
  process(inputs, outputs) {
    const input = inputs[0];
    if (!input || input.length < 2) return true;
    const left = input[0];
    const right = input[1];
    let midRMS = 0, sideRMS = 0;
    for (let i = 0; i < left.length; i++) {
      const mid = (left[i] + right[i]) * 0.5;
      const side = (left[i] - right[i]) * 0.5;
      midRMS += mid * mid;
      sideRMS += side * side;
    }
    midRMS = Math.sqrt(midRMS / left.length);
    sideRMS = Math.sqrt(sideRMS / left.length);
    this.port.postMessage({ midRMS, sideRMS });
    return true;
  }
}
registerProcessor("ms-processor", MSProcessor);
`;
