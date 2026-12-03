# Exemplo 2 — Conflito de Horário Ocupado e Sugestão Proativa

- **Data/Hora:** 2026-12-03 17:27:46
- **Modelo local:** `ollama_chat/qwen3:8b` (`http://localhost:11434`)
- **Sessão:** `demo_horario_ocupado`

---

**Paciente:** Oi, sou Lucas Mendes, tenho convênio Bradesco Saúde e quero marcar Cardiologia com o Dr. Carlos Eduardo Silva no dia 2026-12-04 10:00.

> 🔧 `[recepcionista_triagem]` chamou `registrar_dados_paciente({"nome": "Lucas Mendes", "convenio": "Bradesco Saúde", "especialidade": "Cardiologia"})`

> 🔧 `[recepcionista_triagem]` chamou `transfer_to_agent({"agent_name": "gestor_agenda"})`

> 📦 `[recepcionista_triagem]` retorno `registrar_dados_paciente` -> `{"status": "salvo", "paciente_nome": "Lucas Mendes", "convenio": "Bradesco Saúde", "especialidade": "Cardiologia"}`

> 📦 `[recepcionista_triagem]` retorno `transfer_to_agent` -> `{"result": null}`

> 🔧 `[gestor_agenda]` chamou `agendar_consulta({"data_hora": "2026-12-04 10:00", "convenio": "Bradesco Saúde", "paciente": "Lucas Mendes", "medico": "Dr. Carlos Eduardo Silva"})`

> 📦 `[gestor_agenda]` retorno `agendar_consulta` -> `{"status": "erro", "codigo": "HORARIO_OCUPADO", "medico": "Dr. Carlos Eduardo Silva", "data_hora_solicitada": "2026-12-04 10:00", "proximo_horario_disponivel": "2026-12-04 14:30", "horarios_disponiveis": ["2026-12-04 08:30", "2026-12-04 14:30", "2026-12-04 16:30", "2026-12-07 08:30", "2026-12-07 10:00"], "mensagem": "O horário 2026-12-04 10:00 com ...`

**[gestor_agenda]:**

O horário solicitado (2026-12-04 10:00) com o Dr. Carlos Eduardo Silva já está ocupado. O próximo horário disponível é **2026-12-04 14:30**. Deseja confirmar esse horário ou escolher outro disponível, como 16:30 do mesmo dia ou 8:30/10:00 no dia 07/12? Estou aqui para ajudar! 😊

**Paciente:** Perfeito, pode confirmar nesse próximo horário disponível que você sugeriu!

> 🔧 `[gestor_agenda]` chamou `agendar_consulta({"convenio": "Bradesco Saúde", "data_hora": "2026-12-04 14:30", "medico": "Dr. Carlos Eduardo Silva", "paciente": "Lucas Mendes"})`

> 📦 `[gestor_agenda]` retorno `agendar_consulta` -> `{"protocolo": "CSI-20261204-B063", "paciente": "Lucas Mendes", "medico": "Dr. Carlos Eduardo Silva", "medico_id": "med-carlos", "especialidade": "Cardiologia", "data_hora": "2026-12-04 14:30", "convenio": "Bradesco Saúde", "status": "sucesso", "status_consulta": "confirmada", "mensagem": "Consulta confirmada com Dr. Carlos Eduardo Silva (Cardiologi...`

**[gestor_agenda]:**

A consulta foi confirmada com sucesso! 🎉  
**Dr. Carlos Eduardo Silva** (Cardiologia)  
**Data e horário:** 2026-12-04 14:30  
**Convênio:** Bradesco Saúde  
**Protocolo:** CSI-20261204-B063  

Está tudo certo para esse horário? Se precisar de ajustes ou mais informações, estou à disposição! 😊

---

## Estado Final da Sessão
```json
{
  "paciente_nome": "Lucas Mendes",
  "convenio": "Bradesco Saúde",
  "especialidade": "Cardiologia",
  "ultimo_protocolo": "CSI-20261204-B063"
}
```
