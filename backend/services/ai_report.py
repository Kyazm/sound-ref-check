import json
import logging
import time

import litellm
from pydantic import BaseModel

import config

litellm.drop_params = True
logger = logging.getLogger(__name__)


class EQBandDiff(BaseModel):
    band: str
    reference_db: float
    input_db: float
    diff_db: float
    recommendation: str


class AnalysisReport(BaseModel):
    report_text: str
    overall_score: int
    eq_analysis: list[EQBandDiff]
    dynamics_summary: str
    transient_summary: str
    stereo_summary: str
    action_items: list[str]


DEFAULT_PROMPT_MIX = """あなたはプロのミキシングエンジニアです。
リファレンス音源とインプット音源の音響特徴量の差分データを分析し、
具体的な改善提案を含むミキシングレポートを生成してください。

以下のJSON形式で回答してください：
{
    "report_text": "全体的な分析レポート（日本語）",
    "overall_score": 1-100の整数,
    "eq_analysis": [{"band": "帯域名", "reference_db": 数値, "input_db": 数値, "diff_db": 数値, "recommendation": "推奨アクション"}],
    "dynamics_summary": "ダイナミクス分析サマリー",
    "transient_summary": "トランジェント分析サマリー",
    "stereo_summary": "ステレオイメージ分析サマリー",
    "action_items": ["具体的アクション1", "具体的アクション2"]
}"""

DEFAULT_PROMPT_TONE = """あなたはプロのサウンドエンジニア/ギターテックです。
楽器の音作りに特化した分析を行います。
リファレンス音源（目指したい音）とインプット音源（現在の音）の音響特徴量の差分データを分析し、
アンプシミュレーター・マルチエフェクター・プラグインのパラメータ調整に直結する具体的な提案を生成してください。

分析のポイント：
- EQ差分から、アンプのBass/Mid/Treble/Presenceノブの調整方向を提案
- ダイナミクス差分から、コンプレッサー/リミッターの設定やゲインステージングの改善を提案
- トランジェント差分から、アタック感の調整（ピッキングニュアンス、ゲート、トランジェントシェイパー）を提案
- ステレオ差分から、コーラス/ディレイ/リバーブの空間系エフェクトの調整を提案
- 帯域ごとの差分が小さい（±2dB以内）場合は「ほぼ一致」と判断し、大きな差分に集中して提案
- アクションアイテムは「Trebleを1〜2目盛り上げる」「Gainを少し下げてクリーンなアタックを出す」のように機材操作に直結する表現で

以下のJSON形式で回答してください：
{
    "report_text": "全体的な音色分析レポート（日本語）",
    "overall_score": 1-100の整数（リファレンスとの音色一致度）,
    "eq_analysis": [{"band": "帯域名", "reference_db": 数値, "input_db": 数値, "diff_db": 数値, "recommendation": "アンプ/EQの推奨調整"}],
    "dynamics_summary": "ダイナミクス・ゲイン分析（コンプ/ドライブの調整提案）",
    "transient_summary": "アタック・トランジェント分析（ピッキング/ゲートの調整提案）",
    "stereo_summary": "空間・エフェクト分析（コーラス/ディレイ/リバーブの調整提案）",
    "action_items": ["具体的な機材操作1", "具体的な機材操作2"]
}"""

MAX_RETRIES = 3
RETRY_DELAYS = [1, 3, 9]


def _get_prompt(mode: str) -> str:
    """Get system prompt for the given mode, falling back to defaults."""
    if mode == "tone":
        return config.SYSTEM_PROMPT_TONE or DEFAULT_PROMPT_TONE
    return config.SYSTEM_PROMPT_MIX or DEFAULT_PROMPT_MIX


def generate_report(features_diff: dict, context: dict, mode: str = "mix") -> AnalysisReport | None:
    """Generate AI analysis report.

    Args:
        mode: "mix" for mixing analysis, "tone" for instrument tone analysis.
    """
    system_prompt = _get_prompt(mode)

    if mode == "tone":
        user_content = f"""## 差分データ
{json.dumps(features_diff, ensure_ascii=False, indent=2)}

## コンテキスト
分析タイプ: 楽器音色比較（録音分析）
リファレンス: {context.get('track_title') or '録音A（目標音色）'}
インプット: {context.get('input_title') or '録音B（現在の音色）'}
"""
    else:
        user_content = f"""## 差分データ
{json.dumps(features_diff, ensure_ascii=False, indent=2)}

## コンテキスト
リファレンス: {context.get('track_title', '不明')} - {context.get('artist_name', '不明')}
"""

    for attempt in range(MAX_RETRIES):
        try:
            response = litellm.completion(
                model=config.LLM_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.3,
            )
            content = response.choices[0].message.content.strip()
            # Strip markdown code fences if present
            if content.startswith("```"):
                content = content.split("\n", 1)[1]  # remove ```json line
                content = content.rsplit("```", 1)[0]  # remove trailing ```
            data = json.loads(content)
            return AnalysisReport(**data)
        except Exception as e:
            logger.warning("AI report attempt %d failed: %s", attempt + 1, e)
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAYS[attempt])
            continue

    return None
