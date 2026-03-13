"""MixTeach チャット機能 - 分析結果についてAIに質問"""

import json
import litellm
from fastapi import APIRouter, Depends
from pydantic import BaseModel

import config
from deps import get_db
from db.database import Database
from utils.responses import success, error

router = APIRouter()

CHAT_SYSTEM_PROMPT = """あなたはプロのミキシングエンジニアです。
以下の分析レポートの内容に基づいて、ユーザーの質問に日本語で答えてください。
具体的で実践的なアドバイスを心がけてください。

## 分析レポート
{report_text}

## EQ分析
{eq_summary}

## ダイナミクス
{dynamics_summary}

## ステレオ
{stereo_summary}

## 特徴量差分データ
{features_diff}
"""


class ChatRequest(BaseModel):
    message: str


def _build_system_prompt(report: dict) -> str:
    """Build the system prompt from a report dict."""
    dyn_rec = report.get("dynamics_recommendations") or {}
    eq_rec = report.get("eq_recommendations") or []

    return CHAT_SYSTEM_PROMPT.format(
        report_text=report.get("report_text", ""),
        eq_summary=json.dumps(eq_rec, ensure_ascii=False) if eq_rec else "なし",
        dynamics_summary=dyn_rec.get("summary", "なし"),
        stereo_summary=dyn_rec.get("stereo_summary", "なし"),
        features_diff=json.dumps(report.get("features_diff"), ensure_ascii=False) if report.get("features_diff") else "なし",
    )


@router.post("/chat/{session_id}")
def send_chat_message(
    session_id: int,
    body: ChatRequest,
    db: Database = Depends(get_db),
):
    # Validate session
    session = db.get_session(session_id)
    if not session:
        return error("NOT_FOUND", "Session not found", status_code=404)

    # Get report
    report = db.get_report_by_session(session_id)
    if not report:
        return error("NOT_FOUND", "Report not found", status_code=404)

    # Build context
    system_prompt = _build_system_prompt(report)

    # Get chat history
    history = db.get_chat_messages(session_id)

    # Save user message
    db.save_chat_message(session_id, "user", body.message)

    # Build messages for LLM
    messages = [{"role": "system", "content": system_prompt}]
    for msg in history:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": body.message})

    # Call LLM
    try:
        response = litellm.completion(model=config.LLM_MODEL, messages=messages)
        assistant_content = response.choices[0].message.content
    except Exception as e:
        return error("LLM_ERROR", str(e), status_code=500)

    # Save assistant response
    db.save_chat_message(session_id, "assistant", assistant_content)

    return success({"role": "assistant", "content": assistant_content})


@router.get("/chat/{session_id}")
def get_chat_messages(
    session_id: int,
    db: Database = Depends(get_db),
):
    session = db.get_session(session_id)
    if not session:
        return error("NOT_FOUND", "Session not found", status_code=404)

    messages = db.get_chat_messages(session_id)
    return success({"messages": messages})
