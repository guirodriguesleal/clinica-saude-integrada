"""Configuração do modelo LLM (Ollama local via LiteLLM) e variáveis de ambiente."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.models.lite_llm import LiteLlm

_BASE_DIR = Path(__file__).resolve().parent
_ROOT_DIR = _BASE_DIR.parent

# Carrega .env da pasta do agente e da raiz do projeto (se existirem)
load_dotenv(_BASE_DIR / ".env")
load_dotenv(_ROOT_DIR / ".env")

OLLAMA_API_BASE = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
os.environ.setdefault("OLLAMA_API_BASE", OLLAMA_API_BASE)

MODEL_NAME = os.getenv("MODEL", "ollama_chat/qwen3:8b")

DATA_DIR = Path(os.getenv("CLINICA_DATA_DIR", str(_ROOT_DIR / "data")))


def criar_modelo() -> LiteLlm:
    """Retorna a instância do modelo configurado para os agentes ADK."""
    return LiteLlm(model=MODEL_NAME)
