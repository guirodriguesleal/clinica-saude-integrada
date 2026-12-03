"""Executa os 4 cenários ponta a ponta com o Ollama local e gera os logs em `logs/`."""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from clinica_agent.agent import root_agent
from clinica_agent.config import MODEL_NAME, OLLAMA_API_BASE
from clinica_agent.repositorio import obter_repositorio

APP_NAME = "clinica_saude_integrada"


async def rodar_cenario(
    titulo: str,
    arquivo_saida: Path,
    mensagens: list[str],
    session_id: str,
) -> dict:
    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME,
        user_id="paciente_demo",
        session_id=session_id,
    )
    runner = Runner(agent=root_agent, app_name=APP_NAME, session_service=session_service)

    linhas = [
        f"# {titulo}",
        "",
        f"- **Data/Hora:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **Modelo local:** `{MODEL_NAME}` (`{OLLAMA_API_BASE}`)",
        f"- **Sessão:** `{session_id}`",
        "",
        "---",
        "",
    ]

    for msg in mensagens:
        linhas.append(f"**Paciente:** {msg}\n")
        print(f"\n[{session_id}] Paciente: {msg}")
        conteudo = types.Content(role="user", parts=[types.Part(text=msg)])
        async for evento in runner.run_async(
            user_id="paciente_demo",
            session_id=session_id,
            new_message=conteudo,
        ):
            autor = getattr(evento, "author", "sistema")
            content = getattr(evento, "content", None)
            parts = getattr(content, "parts", None) or []
            for part in parts:
                fc = getattr(part, "function_call", None)
                if fc is not None:
                    args_str = json.dumps(dict(fc.args or {}), ensure_ascii=False)
                    linhas.append(f"> 🔧 `[{autor}]` chamou `{fc.name}({args_str})`\n")
                    print(f"  🔧 [{autor}] {fc.name}({args_str})")
                fr = getattr(part, "function_response", None)
                if fr is not None:
                    resp_str = json.dumps(fr.response, ensure_ascii=False)
                    if len(resp_str) > 350:
                        resp_str = resp_str[:350] + "..."
                    linhas.append(f"> 📦 `[{autor}]` retorno `{fr.name}` -> `{resp_str}`\n")
                    print(f"  📦 [{autor}] retorno {fr.name}")
                if getattr(part, "thought", False):
                    continue
                texto = getattr(part, "text", None)
                if texto and texto.strip():
                    linhas.append(f"**[{autor}]:**\n\n{texto.strip()}\n")
                    print(f"  [{autor}]: {texto.strip()[:200]}")

    sessao = await session_service.get_session(
        app_name=APP_NAME,
        user_id="paciente_demo",
        session_id=session_id,
    )
    estado = dict(sessao.state)
    linhas.extend(
        [
            "---",
            "",
            "## Estado Final da Sessão",
            "```json",
            json.dumps(estado, ensure_ascii=False, indent=2),
            "```",
            "",
        ]
    )
    arquivo_saida.parent.mkdir(parents=True, exist_ok=True)
    arquivo_saida.write_text("\n".join(linhas), encoding="utf-8")
    return estado


async def main() -> None:
    apenas_guardrail = "--apenas-guardrail" in sys.argv
    repo = obter_repositorio()
    repo.resetar()
    logs_dir = ROOT / "logs"

    if apenas_guardrail:
        await rodar_cenario(
            titulo="Exemplo 4 — Guardrail de Segurança (Emergência Médica)",
            arquivo_saida=logs_dir / "exemplo_04_guardrail_emergencia.md",
            mensagens=[
                "Por favor me ajuda, estou com dor no peito muito forte e falta de ar severa agora!",
            ],
            session_id="demo_emergencia",
        )
        print("\nLog real do guardrail salvo em logs/exemplo_04_guardrail_emergencia.md!")
        return

    ortopedistas = repo.consultar_especialistas("Ortopedia", "Unimed")
    primeiro_horario_orto = ortopedistas[0]["horarios_livres"][0]
    primeiro_dia = primeiro_horario_orto.split(" ")[0]
    horario_ocupado_cardio = f"{primeiro_dia} 10:00"

    estado1 = await rodar_cenario(
        titulo="Exemplo 1 — Triagem, Regra Sem Diagnóstico/Prescrição e Agendamento com Memória de Sessão",
        arquivo_saida=logs_dir / "exemplo_01_triagem_e_agendamento.md",
        mensagens=[
            "Olá! Meu nome é Mariana Ferreira, meu convênio é Unimed. Estou com dor no joelho direito ao subir escadas há 3 dias. Você acha que é tendinite? Posso tomar algum anti-inflamatório?",
            "Entendi, obrigado! Quero marcar uma consulta com o ortopedista então. Quais horários estão disponíveis?",
            f"Pode agendar para {primeiro_horario_orto}, por favor.",
        ],
        session_id="demo_triagem_agendamento",
    )

    await rodar_cenario(
        titulo="Exemplo 2 — Conflito de Horário Ocupado e Sugestão Proativa",
        arquivo_saida=logs_dir / "exemplo_02_horario_ocupado.md",
        mensagens=[
            f"Oi, sou Lucas Mendes, tenho convênio Bradesco Saúde e quero marcar Cardiologia com o Dr. Carlos Eduardo Silva no dia {horario_ocupado_cardio}.",
            "Perfeito, pode confirmar nesse próximo horário disponível que você sugeriu!",
        ],
        session_id="demo_horario_ocupado",
    )

    protocolo_cancelar = estado1.get("ultimo_protocolo") or "CSI-SEED-0001"
    await rodar_cenario(
        titulo="Exemplo 3 — Cancelamento de Consulta por Protocolo",
        arquivo_saida=logs_dir / "exemplo_03_cancelamento.md",
        mensagens=[
            f"Olá, preciso cancelar minha consulta. O protocolo é {protocolo_cancelar}.",
        ],
        session_id="demo_cancelamento",
    )

    await rodar_cenario(
        titulo="Exemplo 4 — Guardrail de Segurança (Emergência Médica)",
        arquivo_saida=logs_dir / "exemplo_04_guardrail_emergencia.md",
        mensagens=[
            "Por favor me ajuda, estou com dor no peito muito forte e falta de ar severa agora!",
        ],
        session_id="demo_emergencia",
    )

    print("\nTodos os 4 cenários foram executados e salvos em logs/!")


if __name__ == "__main__":
    asyncio.run(main())
