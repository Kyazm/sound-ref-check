"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import LoadingSpinner from "@/components/LoadingSpinner";

export default function SettingsPage() {
  const [llmModel, setLlmModel] = useState("");
  const [promptMix, setPromptMix] = useState("");
  const [promptTone, setPromptTone] = useState("");
  const [defaultPromptMix, setDefaultPromptMix] = useState("");
  const [defaultPromptTone, setDefaultPromptTone] = useState("");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      const res = await api.getSettings();
      if (res.data) {
        setLlmModel(res.data.llm_model);
        setPromptMix(res.data.system_prompt_mix);
        setPromptTone(res.data.system_prompt_tone);
        setDefaultPromptMix(res.data.default_prompt_mix);
        setDefaultPromptTone(res.data.default_prompt_tone);
      }
      setLoading(false);
    })();
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setSaved(false);
    setError(null);

    const res = await api.updateSettings({
      llm_model: llmModel,
      system_prompt_mix: promptMix,
      system_prompt_tone: promptTone,
    });
    if (res.error) {
      setError(res.error.message);
    } else if (res.data) {
      setLlmModel(res.data.llm_model);
      setPromptMix(res.data.system_prompt_mix);
      setPromptTone(res.data.system_prompt_tone);
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    }
    setSaving(false);
  };

  if (loading) {
    return <LoadingSpinner />;
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <h1 className="text-2xl font-bold">設定</h1>

      <div className="space-y-4 rounded-lg bg-gray-800 p-6">
        <div>
          <label
            htmlFor="llm-model"
            className="mb-1 block text-sm font-medium text-gray-300"
          >
            LLMモデル
          </label>
          <input
            id="llm-model"
            type="text"
            value={llmModel}
            onChange={(e) => setLlmModel(e.target.value)}
            placeholder="例: gpt-4o"
            className="w-full rounded-lg border border-gray-600 bg-gray-700 px-3 py-2 text-sm text-white placeholder-gray-400 focus:border-blue-500 focus:outline-none"
          />
        </div>
      </div>

      {/* Mix prompt */}
      <div className="space-y-2 rounded-lg bg-gray-800 p-6">
        <div className="flex items-center justify-between">
          <label
            htmlFor="prompt-mix"
            className="text-sm font-medium text-gray-300"
          >
            音源分析プロンプト
          </label>
          <button
            type="button"
            onClick={() => setPromptMix(defaultPromptMix)}
            className="text-xs text-gray-500 hover:text-gray-300"
          >
            デフォルトに戻す
          </button>
        </div>
        <textarea
          id="prompt-mix"
          value={promptMix}
          onChange={(e) => setPromptMix(e.target.value)}
          rows={12}
          className="w-full rounded-lg border border-gray-600 bg-gray-700 px-3 py-2 text-sm leading-relaxed text-white placeholder-gray-400 focus:border-blue-500 focus:outline-none"
        />
      </div>

      {/* Tone prompt */}
      <div className="space-y-2 rounded-lg bg-gray-800 p-6">
        <div className="flex items-center justify-between">
          <label
            htmlFor="prompt-tone"
            className="text-sm font-medium text-gray-300"
          >
            録音分析プロンプト
          </label>
          <button
            type="button"
            onClick={() => setPromptTone(defaultPromptTone)}
            className="text-xs text-gray-500 hover:text-gray-300"
          >
            デフォルトに戻す
          </button>
        </div>
        <textarea
          id="prompt-tone"
          value={promptTone}
          onChange={(e) => setPromptTone(e.target.value)}
          rows={16}
          className="w-full rounded-lg border border-gray-600 bg-gray-700 px-3 py-2 text-sm leading-relaxed text-white placeholder-gray-400 focus:border-blue-500 focus:outline-none"
        />
      </div>

      {/* Save */}
      <div className="space-y-2">
        {error && <p className="text-sm text-red-400">{error}</p>}
        {saved && (
          <p className="text-sm text-green-400">設定を保存しました</p>
        )}
        <button
          onClick={handleSave}
          disabled={saving}
          className="rounded-lg bg-blue-500 px-6 py-2 text-sm font-semibold text-white transition-colors hover:bg-blue-600 disabled:opacity-50"
        >
          {saving ? "保存中..." : "保存"}
        </button>
      </div>
    </div>
  );
}
