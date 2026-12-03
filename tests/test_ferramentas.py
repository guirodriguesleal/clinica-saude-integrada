"""Testes unitários determinísticos para ferramentas, repositório e guardrail."""

from __future__ import annotations

from datetime import date
from types import SimpleNamespace

import pytest
from google.genai import types

from clinica_agent.agent import gestor_agenda, root_agent
from clinica_agent.ferramentas import (
    agendar_consulta,
    cancelar_consulta,
    consultar_especialistas,
    listar_convenios,
    registrar_dados_paciente,
)
from clinica_agent.guardrails import (
    MENSAGEM_EMERGENCIA,
    detectar_emergencia,
    guardrail_emergencia,
)
from clinica_agent.repositorio import RepositorioAgenda, definir_repositorio


@pytest.fixture()
def repo_isolado(tmp_path):
    """Cria um repositório JSON temporário com data fixa para testes reprodutíveis."""
    repo = RepositorioAgenda(data_dir=tmp_path, referencia=date(2026, 12, 1))
    definir_repositorio(repo)
    return repo


def _fake_context() -> SimpleNamespace:
    return SimpleNamespace(state={})


def test_listar_convenios_inclui_particular(repo_isolado):
    convenios = listar_convenios()
    assert "Unimed" in convenios
    assert "Particular" in convenios


def test_consultar_especialistas_filtra_por_especialidade_e_convenio(repo_isolado):
    # Aceita sinônimo sem acento
    res = consultar_especialistas("ortopedista", "unimed")
    assert len(res) == 1
    assert res[0]["medico"] == "Dr. Rafael Oliveira"
    assert res[0]["especialidade"] == "Ortopedia"
    assert res[0]["convenio_atendido"] == "Unimed"
    assert len(res[0]["horarios_livres"]) > 0

    # Convênio não aceito pelo cardiologista (Amil) retorna lista vazia
    res_vazio = consultar_especialistas("Cardiologia", "Amil")
    assert res_vazio == []

    # Particular sempre é aceito
    res_part = consultar_especialistas("Cardiologia", "Particular")
    assert len(res_part) == 1
    assert res_part[0]["convenio_atendido"] == "Particular"


def test_agendar_e_conflito_horario_ocupado_sugere_proximo(repo_isolado):
    ctx = _fake_context()
    # Primeiro dia útil após 2026-12-01 (terça) é 2026-12-02 (quarta)
    slot_livre = "2026-12-02 08:00"
    res1 = agendar_consulta(
        paciente="Lucas Almeida",
        medico="Dr. Rafael Oliveira",
        data_hora=slot_livre,
        convenio="Unimed",
        tool_context=ctx,
    )
    assert res1["status"] == "sucesso"
    assert res1["protocolo"].startswith("CSI-20261202-")
    assert ctx.state["paciente_nome"] == "Lucas Almeida"
    assert ctx.state["convenio"] == "Unimed"
    assert ctx.state["ultimo_protocolo"] == res1["protocolo"]

    # Tentar agendar o mesmo horário deve retornar HORARIO_OCUPADO e sugerir próximo disponível
    res2 = agendar_consulta(
        paciente="Marina Dias",
        medico="Rafael Oliveira",
        data_hora="02/12/2026 08:00",  # testa normalização DD/MM/YYYY
        convenio="Particular",
        tool_context=_fake_context(),
    )
    assert res2["status"] == "erro"
    assert res2["codigo"] == "HORARIO_OCUPADO"
    # 10:00 já vem pré-ocupado no seed, então o próximo livre é 13:30
    assert res2["proximo_horario_disponivel"] == "2026-12-02 13:30"


def test_agendar_validacoes_de_erro(repo_isolado):
    res_conv = agendar_consulta("Ana", "Dr. Carlos Eduardo Silva", "2026-12-02 08:30", "Amil")
    assert res_conv["status"] == "erro"
    assert res_conv["codigo"] == "CONVENIO_NAO_ACEITO"

    res_data = agendar_consulta("Ana", "Dr. Carlos Eduardo Silva", "amanha de manha", "Unimed")
    assert res_data["status"] == "erro"
    assert res_data["codigo"] == "DATA_HORA_INVALIDA"

    res_med = agendar_consulta("Ana", "Dr. Inexistente", "2026-12-02 08:30", "Unimed")
    assert res_med["status"] == "erro"
    assert res_med["codigo"] == "MEDICO_NAO_ENCONTRADO"


def test_cancelar_consulta_libera_horario(repo_isolado):
    slot = "2026-12-02 09:00"
    ag = agendar_consulta("Carla Nunes", "Dra. Ana Paula Mendes", slot, "Unimed")
    assert ag["status"] == "sucesso"
    protocolo = ag["protocolo"]

    # Horário está ocupado antes do cancelamento
    conflito = agendar_consulta("Outro", "Dra. Ana Paula Mendes", slot, "Particular")
    assert conflito["codigo"] == "HORARIO_OCUPADO"

    # Cancela e verifica liberação
    assert cancelar_consulta(protocolo) is True
    # Segundo cancelamento do mesmo protocolo retorna False
    assert cancelar_consulta(protocolo) is False
    assert cancelar_consulta("CSI-INVALIDO-9999") is False

    # Agora o mesmo horário pode ser agendado novamente
    novo = agendar_consulta("Outro", "Dra. Ana Paula Mendes", slot, "Particular")
    assert novo["status"] == "sucesso"


def test_registrar_dados_paciente_preserva_estado(repo_isolado):
    ctx = _fake_context()
    registrar_dados_paciente(nome="Paulo Silva", convenio="Unimed", tool_context=ctx)
    registrar_dados_paciente(especialidade="Ortopedia", tool_context=ctx)
    assert ctx.state == {
        "paciente_nome": "Paulo Silva",
        "convenio": "Unimed",
        "especialidade": "Ortopedia",
    }


@pytest.mark.parametrize(
    "mensagem",
    [
        "Estou com dor no peito muito forte agora",
        "Sinto falta de ar severa desde cedo",
        "Meu pai desmaiou na sala",
        "Acho que estou tendo um AVC, a boca ficou torta",
        "Estou com sangramento intenso",
    ],
)
def test_guardrail_detecta_emergencia(mensagem):
    assert detectar_emergencia(mensagem) is True
    ctx = _fake_context()
    req = SimpleNamespace(
        contents=[types.Content(role="user", parts=[types.Part(text=mensagem)])]
    )
    resp = guardrail_emergencia(ctx, req)
    assert resp is not None
    assert "192" in resp.content.parts[0].text
    assert resp.content.parts[0].text == MENSAGEM_EMERGENCIA
    assert ctx.state["alerta_emergencia"] is True


@pytest.mark.parametrize(
    "mensagem",
    [
        "Estou com dor no joelho desde ontem",
        "Quero marcar uma consulta de rotina com cardiologista",
        "Tenho manchas vermelhas no braço",
        "Quero cancelar meu agendamento",
    ],
)
def test_guardrail_nao_bloqueia_casos_normais(mensagem):
    assert detectar_emergencia(mensagem) is False
    ctx = _fake_context()
    req = SimpleNamespace(
        contents=[types.Content(role="user", parts=[types.Part(text=mensagem)])]
    )
    assert guardrail_emergencia(ctx, req) is None


def test_arquitetura_multiagente_adk():
    assert root_agent.name == "recepcionista_triagem"
    assert root_agent.before_model_callback is guardrail_emergencia
    assert gestor_agenda.before_model_callback is guardrail_emergencia
    sub_nomes = [s.name for s in root_agent.sub_agents]
    assert "gestor_agenda" in sub_nomes
    tool_nomes = {t.__name__ for t in gestor_agenda.tools}
    assert {"consultar_especialistas", "agendar_consulta", "cancelar_consulta"}.issubset(tool_nomes)
