"use client";

import type { AnalysisReport } from "@/types";
import { scoreColor } from "@/lib/scoring";

interface ReportViewProps {
  report: AnalysisReport;
}

export default function ReportView({ report }: ReportViewProps) {
  return (
    <div className="space-y-6">
      {/* Overall Score */}
      <div className="flex items-center gap-4 rounded-lg bg-gray-800 p-6">
        <div className="text-center">
          <p className="text-xs text-gray-400">総合スコア</p>
          <p className={`text-5xl font-bold ${scoreColor(report.overall_score)}`}>
            {report.overall_score}
          </p>
          <p className="text-xs text-gray-500">/ 100</p>
        </div>
        <div className="flex-1 border-l border-gray-700 pl-4">
          <p className="whitespace-pre-wrap text-sm leading-relaxed text-gray-300">
            {report.report_text}
          </p>
        </div>
      </div>

      {/* Transient Summary */}
      {report.transient_summary && (
        <div className="rounded-lg bg-gray-800 p-4">
          <h3 className="mb-2 text-sm font-semibold text-gray-300">
            トランジェント分析
          </h3>
          <p className="whitespace-pre-wrap text-sm leading-relaxed text-gray-400">
            {report.transient_summary}
          </p>
        </div>
      )}

      {/* Action Items */}
      {report.action_items?.length > 0 && (
        <div className="rounded-lg bg-gray-800 p-4">
          <h3 className="mb-3 text-sm font-semibold text-gray-300">
            アクションアイテム
          </h3>
          <ul className="space-y-2">
            {report.action_items.map((item, i) => (
              <li key={i} className="flex items-start gap-2 text-sm">
                <input
                  type="checkbox"
                  className="mt-0.5 rounded border-gray-600 bg-gray-700"
                />
                <span className="text-gray-300">{item}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
