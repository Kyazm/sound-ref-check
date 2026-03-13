"use client";

import { useState, useEffect, useCallback, useMemo } from "react";
import { api } from "@/lib/api";
import { scoreColor } from "@/lib/scoring";
import type { ReportListItem, AnalysisResult } from "@/types";
import AnalysisChart from "@/components/AnalysisChart";
import TextPanel from "@/components/TextPanel";
import ReportView from "@/components/ReportView";
import ChatPanel from "@/components/ChatPanel";
import LoadingSpinner from "@/components/LoadingSpinner";

function displayTitle(title: string | null, filename: string | null): string {
  return title || filename || "不明";
}

type TabFilter = "all" | "mix" | "tone";

export default function HistoryPage() {
  const [reports, setReports] = useState<ReportListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [selectedReport, setSelectedReport] = useState<AnalysisResult | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [confirmDeleteId, setConfirmDeleteId] = useState<number | null>(null);
  const [tab, setTab] = useState<TabFilter>("all");

  const fetchReports = useCallback(async (p: number) => {
    setLoading(true);
    const res = await api.getReports(p);
    if (res.data) {
      setReports(res.data.items);
      setTotal(res.data.total);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    fetchReports(page);
  }, [page, fetchReports]);

  const filteredReports = useMemo(() => {
    if (tab === "all") return reports;
    return reports.filter((r) => (r.analysis_mode || "mix") === tab);
  }, [reports, tab]);

  const viewDetail = async (report: ReportListItem) => {
    setDetailLoading(true);
    const res = await api.getReport(report.id);
    if (res.data) {
      setSelectedReport(res.data);
    }
    setDetailLoading(false);
  };

  const deleteReport = async (reportId: number) => {
    setDeletingId(reportId);
    try {
      const res = await api.deleteReport(reportId);
      if (res.data) {
        setReports((prev) => prev.filter((r) => r.id !== reportId));
        setTotal((prev) => prev - 1);
      }
    } catch {
      // ignore
    }
    setDeletingId(null);
    setConfirmDeleteId(null);
  };

  if (selectedReport) {
    return (
      <div className="space-y-6">
        <button
          onClick={() => setSelectedReport(null)}
          className="text-sm text-blue-400 hover:text-blue-300"
        >
          &larr; 一覧に戻る
        </button>

        <h1 className="text-2xl font-bold">分析詳細</h1>

        <div className="grid gap-4 text-sm md:grid-cols-2">
          <div className="rounded-lg bg-gray-800 p-3">
            <p className="text-xs text-gray-400">リファレンス</p>
            <p className="font-medium text-white">
              {selectedReport.reference?.track_title || selectedReport.reference?.filename || "不明"}
            </p>
          </div>
          <div className="rounded-lg bg-gray-800 p-3">
            <p className="text-xs text-gray-400">インプット</p>
            <p className="font-medium text-white">
              {selectedReport.input?.track_title || selectedReport.input?.filename || "不明"}
            </p>
          </div>
        </div>

        {selectedReport.report && (
          <>
            <ReportView report={selectedReport.report} />
            <div className="rounded-lg bg-gray-800 p-4">
              <AnalysisChart eqAnalysis={selectedReport.report.eq_analysis} />
            </div>
            <div className="grid gap-4 md:grid-cols-2">
              <TextPanel
                title="ダイナミクス分析"
                content={selectedReport.report.dynamics_summary}
              />
              <TextPanel
                title="ステレオイメージ分析"
                content={selectedReport.report.stereo_summary}
              />
            </div>

            <ChatPanel sessionId={selectedReport.session_id} />
          </>
        )}
      </div>
    );
  }

  const tabs: { key: TabFilter; label: string }[] = [
    { key: "all", label: "すべて" },
    { key: "mix", label: "音源分析" },
    { key: "tone", label: "録音分析" },
  ];

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">分析履歴</h1>

      {/* Tab filter */}
      <div className="flex gap-1 rounded-lg bg-gray-800 p-1">
        {tabs.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`rounded-md px-4 py-1.5 text-sm transition-colors ${
              tab === t.key
                ? "bg-blue-500 font-medium text-white"
                : "text-gray-400 hover:text-gray-200"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : filteredReports.length === 0 ? (
        <p className="py-8 text-center text-gray-500">
          {tab === "all" ? "まだ分析履歴がありません" : "該当する履歴がありません"}
        </p>
      ) : (
        <div className="space-y-2">
          {filteredReports.map((report) => (
            <div
              key={report.id}
              className="flex items-center gap-2 rounded-lg bg-gray-800 p-4 transition-colors hover:bg-gray-700"
            >
              <div
                role="button"
                tabIndex={0}
                onClick={() => !detailLoading && viewDetail(report)}
                onKeyDown={(e) => e.key === "Enter" && !detailLoading && viewDetail(report)}
                className="flex min-w-0 flex-1 cursor-pointer items-center justify-between"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <span
                      className={`shrink-0 rounded px-1.5 py-0.5 text-[10px] font-medium ${
                        (report.analysis_mode || "mix") === "tone"
                          ? "bg-purple-900/50 text-purple-300"
                          : "bg-blue-900/50 text-blue-300"
                      }`}
                    >
                      {(report.analysis_mode || "mix") === "tone" ? "録音" : "音源"}
                    </span>
                    <p className="truncate text-sm font-medium text-white">
                      {displayTitle(report.reference_title, report.reference_filename)}
                      <span className="mx-2 text-gray-500">vs</span>
                      {displayTitle(report.input_title, report.input_filename)}
                    </p>
                  </div>
                  <p className="mt-1 text-xs text-gray-500">
                    {new Date(report.created_at).toLocaleDateString("ja-JP")}
                    {report.model_used && ` | ${report.model_used}`}
                  </p>
                </div>
                <div className="ml-4 shrink-0 text-right">
                  <p
                    className={`text-2xl font-bold ${scoreColor(report.overall_score)}`}
                  >
                    {report.overall_score ?? "-"}
                  </p>
                  <p className="text-xs text-gray-500">スコア</p>
                </div>
              </div>
              {confirmDeleteId === report.id ? (
                <div className="flex shrink-0 items-center gap-1">
                  <button
                    type="button"
                    onClick={() => deleteReport(report.id)}
                    disabled={deletingId === report.id}
                    className="rounded bg-red-600 px-2 py-1 text-xs text-white hover:bg-red-700 disabled:opacity-50"
                  >
                    {deletingId === report.id ? "..." : "確定"}
                  </button>
                  <button
                    type="button"
                    onClick={() => setConfirmDeleteId(null)}
                    className="rounded bg-gray-600 px-2 py-1 text-xs text-gray-300 hover:bg-gray-500"
                  >
                    戻る
                  </button>
                </div>
              ) : (
                <button
                  type="button"
                  onClick={() => setConfirmDeleteId(report.id)}
                  className="shrink-0 rounded border border-gray-600 px-3 py-1 text-xs text-gray-400 transition-colors hover:border-red-500 hover:bg-red-900/30 hover:text-red-400"
                >
                  削除
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Pagination */}
      {total > 20 && (
        <div className="flex justify-center gap-2">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="rounded bg-gray-800 px-3 py-1 text-sm text-gray-300 disabled:opacity-50"
          >
            前へ
          </button>
          <span className="px-3 py-1 text-sm text-gray-400">
            {page} / {Math.ceil(total / 20)}
          </span>
          <button
            onClick={() => setPage((p) => p + 1)}
            disabled={page * 20 >= total}
            className="rounded bg-gray-800 px-3 py-1 text-sm text-gray-300 disabled:opacity-50"
          >
            次へ
          </button>
        </div>
      )}
    </div>
  );
}
