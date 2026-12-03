"""Definição dos agentes especializados da Clínica Saúde Integrada no Google ADK."""

from __future__ import annotations

from google.adk.agents import Agent

from .config import criar_modelo
from .ferramentas import (
    agendar_consulta,
    cancelar_consulta,
    consultar_especialistas,
    listar_convenios,
    registrar_dados_paciente,
)
from .guardrails import guardrail_emergencia
from .prompts import AGENDA_PROMPT, TRIAGEM_PROMPT

_modelo = criar_modelo()

gestor_agenda = Agent(
    name="gestor_agenda",
    model=_modelo,
    description=(
        "Agente especialista em gestão de agenda da Clínica Saúde Integrada. "
        "Responsável por consultar especialistas e horários livres, verificar convênios aceitos, "
        "agendar, remarcar e cancelar consultas."
    ),
    instruction=AGENDA_PROMPT,
    tools=[
        consultar_especialistas,
        listar_convenios,
        agendar_consulta,
        cancelar_consulta,
    ],
    before_model_callback=guardrail_emergencia,
)

root_agent = Agent(
    name="recepcionista_triagem",
    model=_modelo,
    description=(
        "Agente orquestrador de recepção e pré-triagem da Clínica Saúde Integrada. "
        "Recebe o paciente, coleta dados iniciais, aplica guardrail de emergência e "
        "encaminha para o agente de agenda quando necessário."
    ),
    instruction=TRIAGEM_PROMPT,
    tools=[registrar_dados_paciente],
    before_model_callback=guardrail_emergencia,
    sub_agents=[gestor_agenda],
)
