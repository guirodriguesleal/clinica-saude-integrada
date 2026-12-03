"""Repositório com persistência em JSON para agenda médica e consultas."""

from __future__ import annotations

import json
import re
import threading
import unicodedata
import uuid
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .config import DATA_DIR
from .dados import SINONIMOS_ESPECIALIDADE, gerar_dados_iniciais


def normalizar_texto(texto: str) -> str:
    """Remove acentos, converte para minúsculas e compacta espaços."""
    if not texto:
        return ""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", sem_acento).strip().lower()


def normalizar_data_hora(valor: str) -> str | None:
    """Aceita formatos comuns de data/hora e normaliza para 'YYYY-MM-DD HH:MM'."""
    if not valor:
        return None
    limpo = valor.strip().replace("T", " ")
    limpo = re.sub(r"\s+as\s+|\s+às\s+", " ", limpo, flags=re.IGNORECASE)
    limpo = re.sub(r"h(\d{2})?$", lambda m: f":{m.group(1) or '00'}", limpo, flags=re.IGNORECASE)
    limpo = re.sub(r"\s+", " ", limpo)

    formatos = (
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d/%m/%Y %H:%M:%S",
        "%d-%m-%Y %H:%M",
    )
    for fmt in formatos:
        try:
            dt = datetime.strptime(limpo, fmt)
            return dt.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            continue
    return None


class RepositorioAgenda:
    """Gerencia os arquivos JSON `agenda.json` e `consultas.json`."""

    def __init__(self, data_dir: Path | None = None, referencia: date | None = None) -> None:
        self._data_dir = Path(data_dir) if data_dir is not None else DATA_DIR
        self._agenda_path = self._data_dir / "agenda.json"
        self._consultas_path = self._data_dir / "consultas.json"
        self._referencia = referencia
        self._lock = threading.RLock()
        self._garantir_arquivos()

    def _garantir_arquivos(self) -> None:
        with self._lock:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            if not self._agenda_path.exists() or not self._consultas_path.exists():
                agenda, consultas = gerar_dados_iniciais(referencia=self._referencia)
                self._salvar_json(self._agenda_path, agenda)
                self._salvar_json(self._consultas_path, consultas)

    @staticmethod
    def _ler_json(caminho: Path) -> dict[str, Any]:
        with caminho.open("r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def _salvar_json(caminho: Path, conteudo: dict[str, Any]) -> None:
        temporario = caminho.with_suffix(".tmp")
        with temporario.open("w", encoding="utf-8") as f:
            json.dump(conteudo, f, ensure_ascii=False, indent=2)
        temporario.replace(caminho)

    def _carregar(self) -> tuple[dict[str, Any], dict[str, Any]]:
        self._garantir_arquivos()
        return self._ler_json(self._agenda_path), self._ler_json(self._consultas_path)

    def _salvar(self, agenda: dict[str, Any], consultas: dict[str, Any]) -> None:
        self._salvar_json(self._agenda_path, agenda)
        self._salvar_json(self._consultas_path, consultas)

    def resetar(self) -> None:
        """Recria a agenda inicial limpa (útil para testes e demonstrações)."""
        with self._lock:
            self._data_dir.mkdir(parents=True, exist_ok=True)
            agenda, consultas = gerar_dados_iniciais(referencia=self._referencia)
            self._salvar(agenda, consultas)

    def listar_convenios(self) -> list[str]:
        with self._lock:
            agenda, _ = self._carregar()
            return list(agenda["convenios_aceitos"])

    def _resolver_especialidade(self, especialidade: str) -> str:
        norm = normalizar_texto(especialidade)
        if norm in SINONIMOS_ESPECIALIDADE:
            return SINONIMOS_ESPECIALIDADE[norm]
        for chave, canonica in SINONIMOS_ESPECIALIDADE.items():
            if chave in norm or norm in chave:
                return canonica
        return especialidade.strip()

    @staticmethod
    def _convenio_aceito(convenio_informado: str, convenios_medico: list[str]) -> str | None:
        norm_inf = normalizar_texto(convenio_informado)
        if not norm_inf or norm_inf in ("particular", "sem convenio", "nenhum", "privado"):
            return "Particular"
        for conv in convenios_medico:
            norm_conv = normalizar_texto(conv)
            if norm_inf == norm_conv or norm_inf in norm_conv or norm_conv in norm_inf:
                return conv
        return None

    @staticmethod
    def _buscar_medico(medicos: list[dict[str, Any]], nome_informado: str) -> dict[str, Any] | None:
        alvo = normalizar_texto(nome_informado)
        # Remove prefixos Dr./Dra. para facilitar correspondência parcial
        alvo_sem_titulo = re.sub(r"^(dr\.?|dra\.?)\s+", "", alvo).strip()
        for med in medicos:
            nome_med = normalizar_texto(med["nome"])
            nome_sem_titulo = re.sub(r"^(dr\.?|dra\.?)\s+", "", nome_med).strip()
            if (
                alvo == nome_med
                or alvo_sem_titulo == nome_sem_titulo
                or (alvo_sem_titulo and alvo_sem_titulo in nome_sem_titulo)
                or nome_sem_titulo in alvo_sem_titulo
            ):
                return med
        return None

    @staticmethod
    def _horarios_livres(medico: dict[str, Any]) -> list[str]:
        return sorted(h for h, status in medico["horarios"].items() if status == "disponivel")

    @staticmethod
    def _proximo_livre(medico: dict[str, Any], apos: str | None = None) -> str | None:
        livres = sorted(h for h, status in medico["horarios"].items() if status == "disponivel")
        if not livres:
            return None
        if apos:
            posteriores = [h for h in livres if h > apos]
            if posteriores:
                return posteriores[0]
        return livres[0]

    def consultar_especialistas(self, especialidade: str, convenio: str) -> list[dict[str, Any]]:
        with self._lock:
            agenda, _ = self._carregar()
            esp_resolvida = normalizar_texto(self._resolver_especialidade(especialidade))
            resultados: list[dict[str, Any]] = []

            for med in agenda["medicos"]:
                esp_med = normalizar_texto(med["especialidade"])
                if esp_resolvida and esp_resolvida not in esp_med and esp_med not in esp_resolvida:
                    continue

                conv_valido = self._convenio_aceito(convenio, med["convenios"])
                if not conv_valido:
                    continue

                livres = self._horarios_livres(med)
                resultados.append(
                    {
                        "medico": med["nome"],
                        "crm": med["crm"],
                        "especialidade": med["especialidade"],
                        "convenio_atendido": conv_valido,
                        "convenios_aceitos": med["convenios"],
                        "horarios_livres": livres[:8],
                        "total_horarios_livres": len(livres),
                    }
                )
            return resultados

    def agendar_consulta(
        self,
        paciente: str,
        medico: str,
        data_hora: str,
        convenio: str,
    ) -> dict[str, Any]:
        with self._lock:
            if not paciente or not paciente.strip():
                return {
                    "status": "erro",
                    "codigo": "PACIENTE_INVALIDO",
                    "mensagem": "O nome completo do paciente é obrigatório para o agendamento.",
                }

            slot = normalizar_data_hora(data_hora)
            if not slot:
                return {
                    "status": "erro",
                    "codigo": "DATA_HORA_INVALIDA",
                    "mensagem": (
                        f"Formato de data/hora inválido: '{data_hora}'. "
                        "Use o formato 'YYYY-MM-DD HH:MM' (ex: '2026-12-02 10:00')."
                    ),
                }

            agenda, consultas_doc = self._carregar()
            med = self._buscar_medico(agenda["medicos"], medico)
            if not med:
                nomes = [m["nome"] for m in agenda["medicos"]]
                return {
                    "status": "erro",
                    "codigo": "MEDICO_NAO_ENCONTRADO",
                    "mensagem": f"Médico '{medico}' não encontrado. Médicos disponíveis: {', '.join(nomes)}.",
                }

            conv_valido = self._convenio_aceito(convenio, med["convenios"])
            if not conv_valido:
                return {
                    "status": "erro",
                    "codigo": "CONVENIO_NAO_ACEITO",
                    "medico": med["nome"],
                    "convenios_aceitos": med["convenios"],
                    "mensagem": (
                        f"{med['nome']} não atende pelo convênio '{convenio}'. "
                        f"Convênios aceitos: {', '.join(med['convenios'])}."
                    ),
                }

            status_slot = med["horarios"].get(slot)
            if status_slot is None:
                proximo = self._proximo_livre(med, apos=slot)
                livres = self._horarios_livres(med)[:5]
                return {
                    "status": "erro",
                    "codigo": "HORARIO_INDISPONIVEL",
                    "medico": med["nome"],
                    "data_hora_solicitada": slot,
                    "proximo_horario_disponivel": proximo,
                    "horarios_disponiveis": livres,
                    "mensagem": (
                        f"O horário {slot} não faz parte da agenda de {med['nome']}. "
                        + (
                            f"O próximo horário disponível é {proximo}."
                            if proximo
                            else "Não há horários disponíveis no momento."
                        )
                    ),
                }

            if status_slot != "disponivel":
                proximo = self._proximo_livre(med, apos=slot)
                livres = self._horarios_livres(med)[:5]
                return {
                    "status": "erro",
                    "codigo": "HORARIO_OCUPADO",
                    "medico": med["nome"],
                    "data_hora_solicitada": slot,
                    "proximo_horario_disponivel": proximo,
                    "horarios_disponiveis": livres,
                    "mensagem": (
                        f"O horário {slot} com {med['nome']} já está ocupado. "
                        + (
                            f"Próximo horário disponível: {proximo}."
                            if proximo
                            else "Não há outros horários disponíveis para este médico."
                        )
                    ),
                }

            protocolo = f"CSI-{slot[:10].replace('-', '')}-{uuid.uuid4().hex[:4].upper()}"
            med["horarios"][slot] = "ocupado"
            registro = {
                "protocolo": protocolo,
                "paciente": paciente.strip(),
                "medico": med["nome"],
                "medico_id": med["id"],
                "especialidade": med["especialidade"],
                "data_hora": slot,
                "convenio": conv_valido,
                "status": "confirmada",
            }
            consultas_doc["consultas"][protocolo] = registro
            self._salvar(agenda, consultas_doc)

            return {
                **registro,
                "status": "sucesso",
                "status_consulta": registro["status"],
                "mensagem": (
                    f"Consulta confirmada com {med['nome']} ({med['especialidade']}) "
                    f"em {slot} pelo convênio {conv_valido}. Protocolo: {protocolo}."
                ),
            }

    def cancelar_consulta(self, protocolo: str) -> bool:
        with self._lock:
            if not protocolo or not protocolo.strip():
                return False
            chave_alvo = protocolo.strip().upper()
            agenda, consultas_doc = self._carregar()
            consultas = consultas_doc.get("consultas", {})

            encontrada = None
            chave_real = None
            for k, v in consultas.items():
                if k.upper() == chave_alvo:
                    encontrada = v
                    chave_real = k
                    break

            if not encontrada or encontrada.get("status") != "confirmada":
                return False

            encontrada["status"] = "cancelada"
            consultas[chave_real] = encontrada

            for med in agenda["medicos"]:
                if med["id"] == encontrada.get("medico_id") or med["nome"] == encontrada.get("medico"):
                    slot = encontrada["data_hora"]
                    if slot in med["horarios"]:
                        med["horarios"][slot] = "disponivel"
                    break

            self._salvar(agenda, consultas_doc)
            return True

    def buscar_consulta(self, protocolo: str) -> dict[str, Any] | None:
        with self._lock:
            if not protocolo:
                return None
            _, consultas_doc = self._carregar()
            chave_alvo = protocolo.strip().upper()
            for k, v in consultas_doc.get("consultas", {}).items():
                if k.upper() == chave_alvo:
                    return dict(v)
            return None


_repositorio_padrao: RepositorioAgenda | None = None


def obter_repositorio() -> RepositorioAgenda:
    global _repositorio_padrao
    if _repositorio_padrao is None:
        _repositorio_padrao = RepositorioAgenda()
    return _repositorio_padrao


def definir_repositorio(repo: RepositorioAgenda) -> None:
    """Permite injetar um repositório isolado (ex: em testes com tmp_path)."""
    global _repositorio_padrao
    _repositorio_padrao = repo
