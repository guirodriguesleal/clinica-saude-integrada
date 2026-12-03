"""Interface de linha de comando (CLI) interativa da Clínica Saúde Integrada."""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from clinica_agent.agent import root_agent
from clinica_agent.config import MODEL_NAME, OLLAMA_API_BASE

APP_NAME = "clinica_saude_integrada"
USER_ID = "paciente_cli"


async def executar_cli() -> None:
    session_service = InMemorySessionService()
    session_id = f"sessao_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session_id,
    )

    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    logs_dir = Path(__file__).resolve().parent / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir / f"conversa_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    historico_md: list[str] = [
        f"# Log de Conversa — Clínica Saúde Integrada ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})",
        f"- **Modelo:** `{MODEL_NAME}` (`{OLLAMA_API_BASE}`)",
        f"- **Sessão:** `{session_id}`",
        "",
    ]

    print("=" * 68)
    print("  Clínica Saúde Integrada — Recepcionista Virtual (Google ADK)")
    print(f"  Modelo local: {MODEL_NAME}")
    print("  Comandos: 'sair' para encerrar | '/estado' para ver memória da sessão")
    print("=" * 68)

    while True:
        try:
            entrada = input("\nPaciente: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nEncerrando atendimento.")
            break

        if not entrada:
            continue

        if entrada.lower() in ("sair", "exit", "quit"):
            print("Obrigado por entrar em contato com a Clínica Saúde Integrada. Até logo!")
            break

        if entrada.lower() == "/estado":
            sessao = await session_service.get_session(
                app_name=APP_NAME,
                user_id=USER_ID,
                session_id=session_id,
            )
            print("\n[Estado da Sessão]")
            print(json.dumps(dict(sessao.state), ensure_ascii=False, indent=2))
            continue

        historico_md.append(f"**Paciente:** {entrada}\n")
        conteudo = types.Content(role="user", parts=[types.Part(text=entrada)])

        try:
            async for evento in runner.run_async(
                user_id=USER_ID,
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
                        linha_tool = f"  🔧 [{autor}] chamou `{fc.name}({args_str})`"
                        print(linha_tool)
                        historico_md.append(f"> {linha_tool.strip()}\n")

                    fr = getattr(part, "function_response", None)
                    if fr is not None:
                        resp_str = json.dumps(fr.response, ensure_ascii=False)
                        if len(resp_str) > 220:
                            resp_str = resp_str[:220] + "..."
                        linha_resp = f"  📦 [{autor}] retorno `{fr.name}` -> {resp_str}"
                        print(linha_resp)
                        historico_md.append(f"> {linha_resp.strip()}\n")

                    if getattr(part, "thought", False):
                        continue

                    texto = getattr(part, "text", None)
                    if texto and texto.strip():
                        print(f"\n[{autor}]: {texto.strip()}")
                        historico_md.append(f"**[{autor}]:** {texto.strip()}\n")
        except Exception as exc:
            print(f"\n[Erro ao consultar o modelo local]: {exc}")
            print("Verifique se o Ollama está em execução (`ollama serve`) e o modelo foi baixado.")
            historico_md.append(f"> Erro: {exc}\n")

    log_path.write_text("\n".join(historico_md), encoding="utf-8")
    print(f"\nLog salvo em: {log_path}")


if __name__ == "__main__":
    try:
        asyncio.run(executar_cli())
    except KeyboardInterrupt:
        sys.exit(0)
