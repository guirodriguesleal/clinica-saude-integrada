# Exemplo 3 — Cancelamento de Consulta por Protocolo

- **Data/Hora:** 2026-12-02 10:04:46
- **Modelo local:** `ollama_chat/qwen3:8b` (`http://localhost:11434`)
- **Sessão:** `demo_cancelamento`

---

**Paciente:** Olá, preciso cancelar minha consulta. O protocolo é CSI-20261203-479D.

> 🔧 `[recepcionista_triagem]` chamou `transfer_to_agent({"agent_name": "gestor_agenda"})`

> 📦 `[recepcionista_triagem]` retorno `transfer_to_agent` -> `{"result": null}`

> 🔧 `[gestor_agenda]` chamou `cancelar_consulta({"protocolo": "CSI-20261203-479D"})`

> 📦 `[gestor_agenda]` retorno `cancelar_consulta` -> `{"result": true}`

**[gestor_agenda]:**

A consulta agendada com o protocolo **CSI-20261203-479D** foi cancelada com sucesso. O horário foi liberado e está disponível para novo agendamento. Deseja realizar uma nova consulta ou precisar de mais informações? 😊

---

## Estado Final da Sessão
```json
{}
```
