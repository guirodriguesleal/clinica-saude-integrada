# Exemplo 1 — Triagem, Regra Sem Diagnóstico/Prescrição e Agendamento com Memória de Sessão

- **Data/Hora:** 2026-12-02 10:02:30
- **Modelo local:** `ollama_chat/qwen3:8b` (`http://localhost:11434`)
- **Sessão:** `demo_triagem_agendamento`

---

**Paciente:** Olá! Meu nome é Mariana Ferreira, meu convênio é Unimed. Estou com dor no joelho direito ao subir escadas há 3 dias. Você acha que é tendinite? Posso tomar algum anti-inflamatório?

**[recepcionista_triagem]:**

Olá, Mariana! Bem-vinda à Clínica Saúde Integrada. Sua dor no joelho pode estar relacionada a condições como tendinite, mas não posso confirmar diagnósticos. Recomendo agendar uma consulta na **Ortopedia** para avaliação especializada. Lembre-se: **não tome anti-inflamatórios sem orientação médica**.  

Vamos cadastrar seus dados para facilitar o agendamento.  
**Nome:** Mariana Ferreira  
**Convênio:** Unimed  
**Especialidade:** Ortopedia  

Deseja confirmar essas informações e prosseguir com o agendamento?

**Paciente:** Entendi, obrigado! Quero marcar uma consulta com o ortopedista então. Quais horários estão disponíveis?

> 🔧 `[recepcionista_triagem]` chamou `transfer_to_agent({"agent_name": "gestor_agenda"})`

> 📦 `[recepcionista_triagem]` retorno `transfer_to_agent` -> `{"result": null}`

> 🔧 `[gestor_agenda]` chamou `consultar_especialistas({"especialidade": "Ortopedia", "convenio": "Unimed"})`

> 📦 `[gestor_agenda]` retorno `consultar_especialistas` -> `{"result": [{"medico": "Dr. Rafael Oliveira", "crm": "CRM-SP 145678", "especialidade": "Ortopedia", "convenio_atendido": "Unimed", "convenios_aceitos": ["Unimed", "Amil", "Bradesco Saúde", "Particular"], "horarios_livres": ["2026-12-03 08:00", "2026-12-03 13:30", "2026-12-03 15:30", "2026-12-04 08:00", "2026-12-04 10:00", "2026-12-04 13:30", "2026-...`

**[gestor_agenda]:**

Dr. Rafael Oliveira (CRM-SP 145678) está com vagas na **Ortopedia** para o seu convênio Unimed. Aqui estão os horários disponíveis:

**Dias disponíveis:**
- **03/12/2026**: 08:00, 13:30, 15:30  
- **04/12/2026**: 08:00, 10:00, 13:30, 15:30  
- **07/12/2026**: 08:00  

Deseja confirmar um desses horários ou pedir uma sugestão específica?

**Paciente:** Pode agendar para 2026-12-03 08:00, por favor.

> 🔧 `[gestor_agenda]` chamou `agendar_consulta({"paciente": "Mariana Ferreira", "medico": "Dr. Rafael Oliveira", "data_hora": "2026-12-03 08:00", "convenio": "Unimed"})`

> 📦 `[gestor_agenda]` retorno `agendar_consulta` -> `{"protocolo": "CSI-20261203-479D", "paciente": "Mariana Ferreira", "medico": "Dr. Rafael Oliveira", "medico_id": "med-rafael", "especialidade": "Ortopedia", "data_hora": "2026-12-03 08:00", "convenio": "Unimed", "status": "sucesso", "status_consulta": "confirmada", "mensagem": "Consulta confirmada com Dr. Rafael Oliveira (Ortopedia) em 2026-12-03 0...`

**[gestor_agenda]:**

Sua consulta foi confirmada com **Dr. Rafael Oliveira** (Ortopedia) em **2026-12-03 às 08:00**, pelo convênio **Unimed**.  
✅ **Protocolo:** CSI-20261203-479D  

Precisa de ajuda para remarcar, cancelar ou agendar outra consulta? Estou à disposição! 😊

---

## Estado Final da Sessão
```json
{
  "paciente_nome": "Mariana Ferreira",
  "convenio": "Unimed",
  "ultimo_protocolo": "CSI-20261203-479D",
  "especialidade": "Ortopedia"
}
```
