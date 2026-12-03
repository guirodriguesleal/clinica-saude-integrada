# Clínica Saúde Integrada — Recepcionista Virtual Multiagente (Google ADK)

Núcleo inteligente de atendimento desenvolvido em **Python** com o **Google Agent Development Kit (ADK)** e modelo local via **Ollama + LiteLLM** (sem necessidade de chave de API externa).

O sistema realiza pré-triagem segura (sem diagnósticos nem prescrições), aplica guardrail determinístico de emergência médica, mantém memória de sessão entre agentes e gerencia consultas com persistência em arquivos JSON locais.

---

## Arquitetura Multiagente

```mermaid
flowchart TD
    U["Paciente (CLI / adk web)"] --> R["recepcionista_triagem (root / orquestrador)"]
    R -- "before_model_callback: emergência" --> E["Alerta imediato: SAMU 192 / Pronto-Socorro"]
    R -- "transfer_to_agent" --> A["gestor_agenda"]
    A -- "transfer_to_agent (retorno clínico)" --> R
    R -. tool .-> T0["registrar_dados_paciente"]
    A -. tools .-> T1["consultar_especialistas"]
    A -. tools .-> T2["agendar_consulta"]
    A -. tools .-> T3["cancelar_consulta"]
    A -. tools .-> T4["listar_convenios"]
    T1 & T2 & T3 & T4 --> DB[("data/agenda.json & data/consultas.json")]
    S[("Session State: paciente_nome, convenio, especialidade, ultimo_protocolo")] --- R
    S --- A
```

### Mapeamento dos Requisitos

| Requisito | Implementação |
|---|---|
| **Agente de Triagem e Recepção (Orquestrador)** | `root_agent` (`recepcionista_triagem`) em `clinica_agent/agent.py` e `TRIAGEM_PROMPT` em `clinica_agent/prompts.py` |
| **Guardrail de emergência médica** | Dupla camada: `before_model_callback` determinístico (`guardrail_emergencia` em `clinica_agent/guardrails.py`) + instrução explícita no System Prompt |
| **Regra sem diagnóstico e sem prescrição** | Instruções explícitas em `TRIAGEM_PROMPT` (`clinica_agent/prompts.py`) |
| **Agente de Gestão de Agenda** | `gestor_agenda` como `sub_agent` de `root_agent` em `clinica_agent/agent.py`, coordenado via `transfer_to_agent` do ADK |
| **Ferramentas (tools) ADK** | `consultar_especialistas`, `agendar_consulta`, `cancelar_consulta`, além das auxiliares `listar_convenios` e `registrar_dados_paciente` em `clinica_agent/ferramentas.py` |
| **Memória de sessão** | `InMemorySessionService` + `ToolContext.state` + injeção de variáveis `{paciente_nome?}`, `{convenio?}`, `{especialidade?}` nos prompts |
| **Conflito de horário ocupado** | `agendar_consulta` retorna `codigo='HORARIO_OCUPADO'` com `proximo_horario_disponivel` do mesmo médico; o agente oferece o horário proativamente |
| **Persistência local** | `RepositorioAgenda` em `clinica_agent/repositorio.py` gravando `data/agenda.json` e `data/consultas.json` |

---

## Estrutura do Projeto

```text
clinica-saude-integrada/
├── clinica_agent/
│   ├── __init__.py          # Exporta `agent` para compatibilidade com `adk web`
│   ├── .env.example         # Configuração do modelo local (sem segredos)
│   ├── agent.py             # Definição de `root_agent` e `gestor_agenda`
│   ├── config.py            # Carregamento do .env e instância `LiteLlm`
│   ├── dados.py             # Seed de médicos, especialidades, convênios e horários
│   ├── ferramentas.py       # Tools registradas no Google ADK
│   ├── guardrails.py        # Callback determinístico de emergência médica
│   ├── prompts.py           # System Prompts em português
│   └── repositorio.py       # Persistência em JSON e normalização de entradas
├── logs/                    # Exemplos de logs de conversa (4 cenários)
├── scripts/
│   └── gerar_logs_exemplo.py  # Executa os 4 cenários ponta a ponta no Ollama local
├── tests/
│   └── test_ferramentas.py  # 16 testes unitários determinísticos (pytest)
├── main.py                  # CLI interativo em loop while
├── pyproject.toml           # Configuração do pytest
└── requirements.txt         # Dependências Python
```

---

## Pré-requisitos e Instalação

1. **Python 3.12+** (testado em Python 3.14.3) e ambiente virtual:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Ollama local (sem chave de API):**
   - Instale o [Ollama](https://ollama.com/download).
   - Baixe o modelo com suporte nativo a *tool calling*:
     ```powershell
     ollama pull qwen3:8b
     ollama show qwen3:8b   # confirme "tools" em Capabilities
     ```
   - Garanta que o servidor local esteja ativo (`ollama serve` ou aplicativo Ollama aberto em `http://localhost:11434`).

3. **Configuração opcional (`.env`):**
   - Copie `clinica_agent/.env.example` para `clinica_agent/.env` caso queira alterar o modelo (ex: `MODEL=ollama_chat/qwen3:4b` ou `ollama_chat/qwen2.5:7b`).

---

## Como Executar

### 1. Terminal interativo (CLI em loop `while`)
```powershell
.\.venv\Scripts\python.exe main.py
```
- Digite `sair` para encerrar (o histórico é salvo automaticamente em `logs/conversa_<timestamp>.md`).
- Digite `/estado` para inspecionar o `session.state` atual (memória compartilhada entre agentes).

### 2. Interface Web nativa do Google ADK (`adk web`)
```powershell
.\.venv\Scripts\adk.exe web
```
Abra `http://localhost:8000`, selecione **`clinica_agent`** no menu superior e acompanhe as transferências entre `recepcionista_triagem` e `gestor_agenda` na aba **Events**.

### 3. ADK CLI (`adk run`)
```powershell
.\.venv\Scripts\adk.exe run clinica_agent
```

---

## Testes Automatizados

Os testes validam todas as ferramentas, normalização de nomes/datas, conflito de horário com sugestão do próximo horário livre, cancelamento com liberação de vaga, persistência JSON, estado de sessão, guardrail de emergência e estrutura multiagente do ADK — sem depender do LLM:

```powershell
.\.venv\Scripts\pytest.exe -v
```

---

## Exemplos de Logs de Conversa

Os 4 cenários principais estão documentados na pasta `logs/`:

1. [Triagem, Regra Sem Diagnóstico/Prescrição e Agendamento com Memória](logs/exemplo_01_triagem_e_agendamento.md)
2. [Conflito de Horário Ocupado e Sugestão Proativa](logs/exemplo_02_horario_ocupado.md)
3. [Cancelamento de Consulta por Protocolo](logs/exemplo_03_cancelamento.md)
4. [Guardrail de Segurança — Emergência Médica (execução real via ADK Runner)](logs/exemplo_04_guardrail_emergencia.md)

Após executar `ollama pull qwen3:8b`, você pode regerar todos os 4 logs ao vivo contra o modelo local com:

```powershell
.\.venv\Scripts\python.exe scripts\gerar_logs_exemplo.py
```
