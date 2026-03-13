"use client";

import { useRef, useEffect } from "react";
import * as d3 from "d3";
import type { EQBandDiff } from "@/types";

interface AnalysisChartProps {
  eqAnalysis: EQBandDiff[];
}

function diffColor(diff: number): string {
  const abs = Math.abs(diff);
  if (abs <= 2) return "#22c55e";
  if (abs <= 5) return "#eab308";
  return "#ef4444";
}

export default function AnalysisChart({ eqAnalysis }: AnalysisChartProps) {
  const svgRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    if (!svgRef.current || !eqAnalysis || eqAnalysis.length === 0) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const margin = { top: 20, right: 60, bottom: 40, left: 140 };
    const width = 700 - margin.left - margin.right;
    const height = eqAnalysis.length * 50;

    svg.attr("width", width + margin.left + margin.right);
    svg.attr("height", height + margin.top + margin.bottom);

    const g = svg
      .append("g")
      .attr("transform", `translate(${margin.left},${margin.top})`);

    const maxVal = d3.max(eqAnalysis, (d) =>
      Math.max(Math.abs(d.reference_db), Math.abs(d.input_db)),
    ) ?? 10;

    const x = d3.scaleLinear().domain([-maxVal, maxVal]).range([0, width]);

    const y = d3
      .scaleBand<string>()
      .domain(eqAnalysis.map((d) => d.band))
      .range([0, height])
      .padding(0.3);

    // Reference bars
    g.selectAll(".bar-ref")
      .data(eqAnalysis)
      .join("rect")
      .attr("class", "bar-ref")
      .attr("x", (d) => x(Math.min(0, d.reference_db)))
      .attr("y", (d) => y(d.band)!)
      .attr("width", (d) => Math.abs(x(d.reference_db) - x(0)))
      .attr("height", y.bandwidth() / 2)
      .attr("fill", "#60a5fa")
      .attr("opacity", 0.7);

    // Input bars
    g.selectAll(".bar-input")
      .data(eqAnalysis)
      .join("rect")
      .attr("class", "bar-input")
      .attr("x", (d) => x(Math.min(0, d.input_db)))
      .attr("y", (d) => y(d.band)! + y.bandwidth() / 2)
      .attr("width", (d) => Math.abs(x(d.input_db) - x(0)))
      .attr("height", y.bandwidth() / 2)
      .attr("fill", "#a78bfa")
      .attr("opacity", 0.7);

    // Diff labels
    g.selectAll(".diff-label")
      .data(eqAnalysis)
      .join("text")
      .attr("class", "diff-label")
      .attr("x", width + 5)
      .attr("y", (d) => y(d.band)! + y.bandwidth() / 2 + 4)
      .attr("fill", (d) => diffColor(d.diff_db))
      .attr("font-size", "11px")
      .text((d) => `${d.diff_db > 0 ? "+" : ""}${d.diff_db.toFixed(1)}dB`);

    // Y axis
    g.append("g")
      .call(d3.axisLeft(y))
      .selectAll("text")
      .attr("fill", "#9ca3af")
      .attr("font-size", "12px");

    g.selectAll(".domain, .tick line").attr("stroke", "#4b5563");

    // X axis
    g.append("g")
      .attr("transform", `translate(0,${height})`)
      .call(d3.axisBottom(x).ticks(5))
      .selectAll("text")
      .attr("fill", "#9ca3af");

    g.selectAll(".domain, .tick line").attr("stroke", "#4b5563");

    // Zero line
    g.append("line")
      .attr("x1", x(0))
      .attr("x2", x(0))
      .attr("y1", 0)
      .attr("y2", height)
      .attr("stroke", "#6b7280")
      .attr("stroke-dasharray", "4");
  }, [eqAnalysis]);

  return (
    <div className="w-full overflow-x-auto">
      <h3 className="mb-2 text-sm font-semibold text-gray-300">
        EQバンド比較
      </h3>
      <div className="mb-2 flex gap-4 text-xs text-gray-400">
        <span className="flex items-center gap-1">
          <span className="inline-block h-3 w-3 rounded bg-blue-400" />
          リファレンス
        </span>
        <span className="flex items-center gap-1">
          <span className="inline-block h-3 w-3 rounded bg-purple-400" />
          インプット
        </span>
      </div>
      <svg ref={svgRef} />
      {eqAnalysis?.length > 0 && (
        <div className="mt-3 space-y-1">
          {eqAnalysis.map((eq) => (
            <p key={eq.band} className="text-xs text-gray-400">
              <span className="font-medium text-gray-300">{eq.band}:</span>{" "}
              {eq.recommendation}
            </p>
          ))}
        </div>
      )}
    </div>
  );
}
