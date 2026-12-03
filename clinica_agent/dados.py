"""Dados iniciais (seed) da Clínica Saúde Integrada."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

CONVENIOS_ACEITOS: list[str] = [
    "Unimed",
    "Amil",
    "Bradesco Saúde",
    "SulAmérica",
    "Particular",
]

SINONIMOS_ESPECIALIDADE: dict[str, str] = {
    "clinica geral": "Clínica Geral",
    "clinico geral": "Clínica Geral",
    "clinico": "Clínica Geral",
    "medico geral": "Clínica Geral",
    "cardiologia": "Cardiologia",
    "cardiologista": "Cardiologia",
    "coracao": "Cardiologia",
    "dermatologia": "Dermatologia",
    "dermatologista": "Dermatologia",
    "pele": "Dermatologia",
    "ortopedia": "Ortopedia",
    "ortopedista": "Ortopedia",
    "traumatologia": "Ortopedia",
    "pediatria": "Pediatria",
    "pediatra": "Pediatria",
    "ginecologia": "Ginecologia",
    "ginecologista": "Ginecologia",
}

MEDICOS_BASE: list[dict[str, Any]] = [
    {
        "id": "med-ana",
        "nome": "Dra. Ana Paula Mendes",
        "crm": "CRM-SP 112340",
        "especialidade": "Clínica Geral",
        "convenios": ["Unimed", "Amil", "Bradesco Saúde", "SulAmérica", "Particular"],
        "horarios_padrao": ["09:00", "10:30", "14:00", "16:00"],
    },
    {
        "id": "med-carlos",
        "nome": "Dr. Carlos Eduardo Silva",
        "crm": "CRM-SP 128901",
        "especialidade": "Cardiologia",
        "convenios": ["Unimed", "Bradesco Saúde", "SulAmérica", "Particular"],
        "horarios_padrao": ["08:30", "10:00", "14:30", "16:30"],
    },
    {
        "id": "med-beatriz",
        "nome": "Dra. Beatriz Rocha",
        "crm": "CRM-SP 134512",
        "especialidade": "Dermatologia",
        "convenios": ["Amil", "SulAmérica", "Particular"],
        "horarios_padrao": ["09:30", "11:00", "15:00", "17:00"],
    },
    {
        "id": "med-rafael",
        "nome": "Dr. Rafael Oliveira",
        "crm": "CRM-SP 145678",
        "especialidade": "Ortopedia",
        "convenios": ["Unimed", "Amil", "Bradesco Saúde", "Particular"],
        "horarios_padrao": ["08:00", "10:00", "13:30", "15:30"],
    },
    {
        "id": "med-mariana",
        "nome": "Dra. Mariana Costa",
        "crm": "CRM-SP 156789",
        "especialidade": "Pediatria",
        "convenios": ["Unimed", "Amil", "Bradesco Saúde", "SulAmérica", "Particular"],
        "horarios_padrao": ["09:00", "11:00", "14:00", "16:00"],
    },
    {
        "id": "med-fernanda",
        "nome": "Dra. Fernanda Lima",
        "crm": "CRM-SP 167890",
        "especialidade": "Ginecologia",
        "convenios": ["Unimed", "SulAmérica", "Particular"],
        "horarios_padrao": ["08:30", "10:30", "14:30", "16:30"],
    },
]


def proximos_dias_uteis(quantidade: int = 5, referencia: date | None = None) -> list[date]:
    """Retorna os próximos `quantidade` dias úteis a partir do dia seguinte."""
    atual = (referencia or date.today()) + timedelta(days=1)
    dias: list[date] = []
    while len(dias) < quantidade:
        if atual.weekday() < 5:  # 0=segunda .. 4=sexta
            dias.append(atual)
        atual += timedelta(days=1)
    return dias


def gerar_dados_iniciais(referencia: date | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    """Gera a estrutura inicial da agenda e consultas pré-agendadas para simulação."""
    dias = proximos_dias_uteis(5, referencia=referencia)
    medicos_agenda: list[dict[str, Any]] = []

    for med in MEDICOS_BASE:
        slots: dict[str, str] = {}
        for dia in dias:
            for hora in med["horarios_padrao"]:
                chave = f"{dia.isoformat()} {hora}"
                slots[chave] = "disponivel"

        medicos_agenda.append(
            {
                "id": med["id"],
                "nome": med["nome"],
                "crm": med["crm"],
                "especialidade": med["especialidade"],
                "convenios": list(med["convenios"]),
                "horarios": slots,
            }
        )

    # Pré-ocupa 1 horário do ortopedista e 1 do cardiologista para facilitar testes de conflito
    primeiro_dia = dias[0].isoformat()
    consultas: dict[str, Any] = {}

    pre_agendamentos = [
        ("med-rafael", f"{primeiro_dia} 10:00", "João Pedro Santos", "Unimed", "CSI-SEED-0001"),
        ("med-carlos", f"{primeiro_dia} 10:00", "Maria Clara Souza", "Bradesco Saúde", "CSI-SEED-0002"),
    ]
    for med_id, slot, paciente, convenio, protocolo in pre_agendamentos:
        for med in medicos_agenda:
            if med["id"] == med_id and slot in med["horarios"]:
                med["horarios"][slot] = "ocupado"
                consultas[protocolo] = {
                    "protocolo": protocolo,
                    "paciente": paciente,
                    "medico": med["nome"],
                    "medico_id": med["id"],
                    "especialidade": med["especialidade"],
                    "data_hora": slot,
                    "convenio": convenio,
                    "status": "confirmada",
                }

    agenda = {
        "convenios_aceitos": list(CONVENIOS_ACEITOS),
        "medicos": medicos_agenda,
    }
    return agenda, {"consultas": consultas}
