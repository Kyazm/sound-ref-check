export interface UploadResponse {
  id: number;
  filename: string;
  format: string;
  sample_rate: number;
  channels: number;
  duration_sec: number;
  file_hash: string;
  role: string;
  track_title: string | null;
  artist_name: string | null;
  acoustid_score: number | null;
  fingerprint_status?: "matched" | "no_match" | "error" | "skipped";
}

export interface ReferenceItem {
  id: number;
  filename: string;
  track_title: string | null;
  artist_name: string | null;
  duration_sec: number;
  created_at: string;
}

export interface ReferenceListResponse {
  items: ReferenceItem[];
  total: number;
  page: number;
  per_page: number;
}

export interface EQBandDiff {
  band: string;
  reference_db: number;
  input_db: number;
  diff_db: number;
  recommendation: string;
}

export interface AnalysisReport {
  report_text: string;
  overall_score: number;
  eq_analysis: EQBandDiff[];
  dynamics_summary: string;
  transient_summary: string;
  stereo_summary: string;
  action_items: string[];
}

export interface AnalysisResult {
  session_id: number;
  status: string;
  reference: UploadResponse;
  input: UploadResponse;
  report: AnalysisReport | null;
}

export interface ApiResponse<T> {
  data: T | null;
  error: { code: string; message: string } | null;
}

export interface SettingsResponse {
  llm_model: string;
  llm_api_key_masked?: string;
  system_prompt_mix: string;
  system_prompt_tone: string;
  default_prompt_mix: string;
  default_prompt_tone: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  created_at?: string;
}

export interface ReportListItem {
  id: number;
  session_id: number;
  reference_title: string | null;
  reference_filename: string | null;
  input_title: string | null;
  input_filename: string | null;
  overall_score: number | null;
  model_used: string | null;
  analysis_mode: "mix" | "tone" | null;
  created_at: string;
}
