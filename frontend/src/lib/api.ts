import type {
  ApiResponse,
  UploadResponse,
  ReferenceListResponse,
  AnalysisResult,
  ReportListItem,
  SettingsResponse,
} from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function request<T>(
  path: string,
  options?: RequestInit,
): Promise<ApiResponse<T>> {
  const res = await fetch(`${API_BASE}${path}`, options);
  return res.json();
}

export const api = {
  upload: async (file: File, role: "reference" | "input") => {
    const form = new FormData();
    form.append("file", file);
    form.append("role", role);
    return request<UploadResponse>("/api/upload", {
      method: "POST",
      body: form,
    });
  },

  getReferences: (page = 1, perPage = 20) =>
    request<ReferenceListResponse>(
      `/api/references?page=${page}&per_page=${perPage}`,
    ),

  getReference: (id: number) => request<UploadResponse>(`/api/references/${id}`),

  deleteReference: (id: number) =>
    request<{ ok: boolean }>(`/api/references/${id}`, { method: "DELETE" }),

  analyze: async (referenceId: number, inputFile: File) => {
    const form = new FormData();
    form.append("reference_id", String(referenceId));
    form.append("input_file", inputFile);
    return request<{ session_id: number }>("/api/analyze", {
      method: "POST",
      body: form,
    });
  },

  analyzeById: async (
    referenceId: number,
    inputAudioId: number,
    options?: {
      refRegion?: { start: number; end: number } | null;
      inputRegion?: { start: number; end: number } | null;
      normalizeLoudness?: boolean;
      analysisMode?: "mix" | "tone";
    },
  ) => {
    const form = new FormData();
    form.append("reference_id", String(referenceId));
    form.append("input_audio_id", String(inputAudioId));
    if (options?.refRegion) {
      form.append("ref_start_time", String(options.refRegion.start));
      form.append("ref_end_time", String(options.refRegion.end));
    }
    if (options?.inputRegion) {
      form.append("input_start_time", String(options.inputRegion.start));
      form.append("input_end_time", String(options.inputRegion.end));
    }
    if (options?.normalizeLoudness) {
      form.append("normalize_loudness", "true");
    }
    if (options?.analysisMode) {
      form.append("analysis_mode", options.analysisMode);
    }
    return request<{ session_id: number }>("/api/analyze", {
      method: "POST",
      body: form,
    });
  },

  getAnalysis: (id: number) => request<AnalysisResult>(`/api/analyze/${id}`),

  getReports: (page = 1, perPage = 20) =>
    request<{ items: ReportListItem[]; total: number }>(
      `/api/reports?page=${page}&per_page=${perPage}`,
    ),

  getReport: (id: number) => request<AnalysisResult>(`/api/reports/${id}`),

  deleteReport: (id: number) =>
    request<{ ok: boolean }>(`/api/reports/${id}`, { method: "DELETE" }),

  sendChatMessage: (sessionId: number, message: string) =>
    request<{ role: string; content: string }>(`/api/chat/${sessionId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    }),

  getChatMessages: (sessionId: number) =>
    request<{ messages: Array<{ role: string; content: string; created_at: string }> }>(
      `/api/chat/${sessionId}`,
    ),

  getSettings: () => request<SettingsResponse>("/api/settings"),

  updateSettings: (settings: {
    llm_model?: string;
    system_prompt_mix?: string;
    system_prompt_tone?: string;
  }) =>
    request<SettingsResponse>("/api/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settings),
    }),
};
