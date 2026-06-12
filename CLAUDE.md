# NFS-e Reparation Guide — Claude Code

Regras de operação completas estão em `AGENTS.md` (carregado automaticamente).

## Arquivos de configuração específicos do Claude Code

| Arquivo | Propósito |
|---|---|
| `.claude/ORCHESTRATOR.md` | Pipeline de 7 passos — leia antes de qualquer análise |
| `.claude/rules/CORRECTION-RULES.md` | R1–R13 completo com exemplos e edge cases |
| `.claude/rules/MANDATORY-PATHS.md` | Aliases detalhados de tags por campo |
| `.claude/rules/BATCH-RULES.md` | Template Python obrigatório + fases do modo lote |
| `.claude/agents/AGENT-SPECIALIST-NFSE.md` | Contratos do especialista NFS-e |
| `.claude/skills/SKILL-XML-VALIDATOR.md` | Protocolo de validação técnica + negócio |
| `.claude/skills/SKILL-XML-FIXER.md` | Protocolo de correção + inject_comments() |
| `.claude/hooks/HOOK-PRE-ANALYSIS.md` | Validação de encoding e estrutura mínima |
| `.claude/memories/MEMORY-NFSE.md` | Memória de modelos já analisados (atualizar após cada lote) |
| `.claude/harness/HARNESS-NFSE.md` | 5 casos de teste end-to-end |
| `.claude/scripts/` | Scripts Python gerados — nunca editar manualmente |
