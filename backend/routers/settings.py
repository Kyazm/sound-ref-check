from fastapi import APIRouter
from pydantic import BaseModel

import config
from services.ai_report import DEFAULT_PROMPT_MIX, DEFAULT_PROMPT_TONE
from utils.responses import success

router = APIRouter()


class SettingsUpdate(BaseModel):
    llm_model: str | None = None
    system_prompt_mix: str | None = None
    system_prompt_tone: str | None = None


@router.get("/settings")
def get_settings():
    return success({
        "llm_model": config.LLM_MODEL,
        "system_prompt_mix": config.SYSTEM_PROMPT_MIX or DEFAULT_PROMPT_MIX,
        "system_prompt_tone": config.SYSTEM_PROMPT_TONE or DEFAULT_PROMPT_TONE,
        "default_prompt_mix": DEFAULT_PROMPT_MIX,
        "default_prompt_tone": DEFAULT_PROMPT_TONE,
    })


@router.put("/settings")
def update_settings(body: SettingsUpdate):
    if body.llm_model is not None:
        config.LLM_MODEL = body.llm_model
    if body.system_prompt_mix is not None:
        # Empty string or matching default = reset to default
        config.SYSTEM_PROMPT_MIX = (
            "" if body.system_prompt_mix.strip() == DEFAULT_PROMPT_MIX.strip()
            else body.system_prompt_mix
        )
    if body.system_prompt_tone is not None:
        config.SYSTEM_PROMPT_TONE = (
            "" if body.system_prompt_tone.strip() == DEFAULT_PROMPT_TONE.strip()
            else body.system_prompt_tone
        )
    return success({
        "llm_model": config.LLM_MODEL,
        "system_prompt_mix": config.SYSTEM_PROMPT_MIX or DEFAULT_PROMPT_MIX,
        "system_prompt_tone": config.SYSTEM_PROMPT_TONE or DEFAULT_PROMPT_TONE,
        "default_prompt_mix": DEFAULT_PROMPT_MIX,
        "default_prompt_tone": DEFAULT_PROMPT_TONE,
    })
