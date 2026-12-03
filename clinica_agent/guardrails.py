"""Guardrail determinístico de emergência médica (before_model_callback do ADK)."""

from __future__ import annotations

import re
from typing import Optional

from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from .repositorio import normalizar_texto

PADROES_EMERGENCIA: tuple[str, ...] = (
    r"\bdor\s+(forte\s+|intensa\s+|aguda\s+)?no\s+peito\b",
    r"\bdor\s+toracica\b",
    r"\baperto\s+no\s+peito\b",
    r"\bpressao\s+no\s+peito\b",
    r"\bfalta\s+de\s+ar\s+(severa|intensa|forte|extrema|aguda)\b",
    r"\bmuita\s+falta\s+de\s+ar\b",
    r"\bnao\s+consigo\s+respirar\b",
    r"\bdificuldade\s+(extrema\s+|intensa\s+|severa\s+)?(para|pra|de)\s+respirar\b",
    r"\bsufocando\b",
    r"\bdesmai(o|ou|ando|ei)\b",
    r"\bperd(a|eu|i)\s+de\s+consciencia\b",
    r"\bavc\b",
    r"\bderrame\b",
    r"\bboca\s+torta\b",
    r"\bparalisia\b",
    r"\binfarto\b",
    r"\bataque\s+cardiaco\b",
    r"\bsangramento\s+(intenso|forte|abundante|excessivo)\b",
    r"\bhemorragia\b",
    r"\bvomitando\s+sangue\b",
    r"\btossindo\s+sangue\b",
    r"\bconvulsa(o|oes)\b",
    r"\banafilaxia\b",
    r"\bgarganta\s+fechando\b",
)

_REGEX_EMERGENCIA = [re.compile(p) for p in PADROES_EMERGENCIA]

MENSAGEM_EMERGENCIA = (
    "⚠️ ATENÇÃO — SITUAÇÃO DE EMERGÊNCIA MÉDICA DETECTADA\n\n"
    "Os sintomas relatados podem indicar uma emergência que exige atendimento médico "
    "imediato e NÃO deve aguardar agendamento em clínica ambulatorial.\n\n"
    "Por favor, tome uma das seguintes providências agora mesmo:\n"
    "• Ligue imediatamente para o SAMU: 192 (ou Corpo de Bombeiros: 193).\n"
    "• Dirija-se ao Pronto-Socorro ou UPA mais próxima.\n\n"
    "Não tente dirigir sozinho se estiver sentindo mal-estar intenso. "
    "Se precisar, peça ajuda a alguém próximo imediatamente."
)


def detectar_emergencia(texto: str) -> bool:
    """Retorna True se o texto contiver sinais claros de emergência médica."""
    normalizado = normalizar_texto(texto)
    if not normalizado:
        return False
    return any(regex.search(normalizado) for regex in _REGEX_EMERGENCIA)


def _extrair_ultima_mensagem_usuario(llm_request: LlmRequest) -> str:
    """Extrai o texto da última mensagem enviada pelo usuário, ignorando respostas de tools."""
    contents = getattr(llm_request, "contents", None) or []
    if not contents:
        return ""
    ultimo = contents[-1]
    if getattr(ultimo, "role", None) != "user":
        return ""
    parts = getattr(ultimo, "parts", None) or []
    if any(getattr(p, "function_response", None) is not None for p in parts):
        return ""
    textos = [p.text for p in parts if getattr(p, "text", None)]
    return "\n".join(textos)


def guardrail_emergencia(
    callback_context: CallbackContext,
    llm_request: LlmRequest,
) -> Optional[LlmResponse]:
    """Intercepta relatos de emergência antes da chamada ao LLM e retorna alerta fixo."""
    texto_usuario = _extrair_ultima_mensagem_usuario(llm_request)
    if detectar_emergencia(texto_usuario):
        callback_context.state["alerta_emergencia"] = True
        return LlmResponse(
            content=types.Content(
                role="model",
                parts=[types.Part(text=MENSAGEM_EMERGENCIA)],
            )
        )
    return None
