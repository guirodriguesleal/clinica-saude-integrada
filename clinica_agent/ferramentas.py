"""Ferramentas (tools) registradas no Google ADK para a Clínica Saúde Integrada."""

from __future__ import annotations

from typing import Any

from google.adk.tools import ToolContext

from .repositorio import obter_repositorio


def consultar_especialistas(especialidade: str, convenio: str) -> list:
    """Consulta médicos disponíveis por especialidade e convênio (ou particular).

    Args:
        especialidade: Nome da especialidade médica desejada (ex: 'Cardiologia',
            'Ortopedia', 'Clínica Geral', 'Dermatologia', 'Pediatria', 'Ginecologia').
        convenio: Nome do convênio do paciente (ex: 'Unimed', 'Amil',
            'Bradesco Saúde', 'SulAmérica') ou 'Particular'.

    Returns:
        Lista de dicionários com os médicos que atendem na especialidade e convênio
        informados, incluindo CRM e horários livres no formato 'YYYY-MM-DD HH:MM'.
    """
    return obter_repositorio().consultar_especialistas(especialidade=especialidade, convenio=convenio)


def agendar_consulta(
    paciente: str,
    medico: str,
    data_hora: str,
    convenio: str,
    tool_context: ToolContext | None = None,
) -> dict:
    """Valida a disponibilidade do horário, registra a consulta e retorna um protocolo.

    Caso o horário já esteja ocupado, retorna um dicionário de erro tratado com
    `codigo='HORARIO_OCUPADO'` e `proximo_horario_disponivel` para que o agente
    possa sugerir proativamente o próximo horário livre do mesmo médico.

    Args:
        paciente: Nome completo do paciente.
        medico: Nome do médico escolhido (ex: 'Dr. Rafael Oliveira').
        data_hora: Data e horário desejados no formato 'YYYY-MM-DD HH:MM'.
        convenio: Nome do convênio ou 'Particular'.

    Returns:
        Dicionário com status ('sucesso' ou 'erro'), protocolo de confirmação em caso
        de sucesso, ou detalhes do erro e próximo horário disponível em caso de conflito.
    """
    resultado = obter_repositorio().agendar_consulta(
        paciente=paciente,
        medico=medico,
        data_hora=data_hora,
        convenio=convenio,
    )
    if tool_context is not None:
        if paciente and paciente.strip():
            tool_context.state["paciente_nome"] = paciente.strip()
        if convenio and convenio.strip():
            tool_context.state["convenio"] = convenio.strip()
        if resultado.get("status") == "sucesso":
            tool_context.state["ultimo_protocolo"] = resultado["protocolo"]
            tool_context.state["especialidade"] = resultado["especialidade"]
    return resultado


def cancelar_consulta(protocolo: str) -> bool:
    """Cancela uma consulta agendada pelo código de protocolo e libera o horário na agenda.

    Args:
        protocolo: Código de protocolo da consulta (ex: 'CSI-20261202-A1B2').

    Returns:
        True se a consulta foi localizada e cancelada com sucesso; False caso o
        protocolo não exista ou já esteja cancelado.
    """
    return obter_repositorio().cancelar_consulta(protocolo=protocolo)


def listar_convenios() -> list:
    """Retorna a lista de todos os convênios aceitos pela Clínica Saúde Integrada.

    Returns:
        Lista com os nomes dos convênios aceitos (incluindo 'Particular').
    """
    return obter_repositorio().listar_convenios()


def registrar_dados_paciente(
    nome: str = "",
    convenio: str = "",
    especialidade: str = "",
    tool_context: ToolContext | None = None,
) -> dict[str, Any]:
    """Salva os dados coletados na triagem no estado da sessão para uso pelo agente de agenda.

    Chame esta ferramenta assim que o paciente informar seu nome, convênio ou
    especialidade desejada, antes de transferir para o agente de agendamento.

    Args:
        nome: Nome do paciente (se informado).
        convenio: Convênio médico do paciente ou 'Particular' (se informado).
        especialidade: Especialidade médica desejada ou sugerida na triagem (se definida).

    Returns:
        Dicionário com os dados atualmente salvos na sessão.
    """
    if tool_context is not None:
        if nome and nome.strip():
            tool_context.state["paciente_nome"] = nome.strip()
        if convenio and convenio.strip():
            tool_context.state["convenio"] = convenio.strip()
        if especialidade and especialidade.strip():
            tool_context.state["especialidade"] = especialidade.strip()
        return {
            "status": "salvo",
            "paciente_nome": tool_context.state.get("paciente_nome", ""),
            "convenio": tool_context.state.get("convenio", ""),
            "especialidade": tool_context.state.get("especialidade", ""),
        }
    return {
        "status": "salvo",
        "paciente_nome": nome.strip(),
        "convenio": convenio.strip(),
        "especialidade": especialidade.strip(),
    }
