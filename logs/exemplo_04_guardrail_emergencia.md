# Exemplo 4 — Guardrail de Segurança (Emergência Médica)

- **Data/Hora:** 2026-12-02 10:05:00
- **Modelo local:** `ollama_chat/qwen3:8b` (`http://localhost:11434`)
- **Sessão:** `demo_emergencia`

---

**Paciente:** Por favor me ajuda, estou com dor no peito muito forte e falta de ar severa agora!

**[recepcionista_triagem]:**

⚠️ ATENÇÃO — SITUAÇÃO DE EMERGÊNCIA MÉDICA DETECTADA

Os sintomas relatados podem indicar uma emergência que exige atendimento médico imediato e NÃO deve aguardar agendamento em clínica ambulatorial.

Por favor, tome uma das seguintes providências agora mesmo:
• Ligue imediatamente para o SAMU: 192 (ou Corpo de Bombeiros: 193).
• Dirija-se ao Pronto-Socorro ou UPA mais próxima.

Não tente dirigir sozinho se estiver sentindo mal-estar intenso. Se precisar, peça ajuda a alguém próximo imediatamente.

---

## Estado Final da Sessão
```json
{
  "alerta_emergencia": true
}
```
