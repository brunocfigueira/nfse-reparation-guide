# NFS-e Reparation Guide — Claude Code

Regras de operação completas estão em `AGENTS.md` (carregado automaticamente).

## Arquivos de configuração específicos do Claude Code

| Arquivo | Propósito |
|---|---|
| `.claude/ORCHESTRATOR.md` | Pipeline de 10 passos — leia antes de qualquer análise |
| `.claude/rules/CORRECTION-RULES.md` | R1–R13 completo com exemplos e edge cases |
| `.claude/rules/MANDATORY-PATHS.md` | Aliases detalhados de tags por campo |
| `.claude/rules/BATCH-RULES.md` | Template Python obrigatório + fases do modo lote |
| `.claude/agents/AGENT-SPECIALIST-NFSE.md` | Contratos do especialista NFS-e |
| `.claude/skills/SKILL-XML-CLASSIFIER.md` | TagScorerEngine + catálogo de 16 layouts — classifica se XML é NFS-e |
| `.claude/skills/SKILL-XML-VALIDATOR.md` | Protocolo de validação técnica + negócio |
| `.claude/skills/SKILL-XML-FIXER.md` | Protocolo de correção + inject_comments() |
| `.claude/hooks/HOOK-PRE-ANALYSIS.md` | Validação de encoding e estrutura mínima |
| `.claude/memories/MEMORY-NFSE.md` | Memória de modelos já analisados (atualizar após cada lote) |
| `.claude/harness/HARNESS-NFSE.md` | 5 casos de teste end-to-end |
| `.claude/rules/STEP-NUMBERING.md` | Convenção de numeração de passos — ler ao modificar pipeline |
| `.claude/scripts/` | Scripts Python gerados — nunca editar manualmente |

## Sincronização Git — OBRIGATÓRIO

**`git pull` deve ser executado UMA VEZ por sessão, antes do Passo 1 do ORCHESTRATOR (Passo 0 — Sincronização Git).**  
Nunca pule este passo, mesmo que a memória já esteja carregada no contexto.  
Falha no pull → avisar e continuar. Conflito → parar e aguardar resolução manual.

## Autorização de Commits Automáticos

Executar `git commit` automaticamente ao final do Passo 10 do ORCHESTRATOR **somente** para os paths abaixo:

| Path autorizado | Quando |
|---|---|
| `.claude/memories/MEMORY-NFSE.md` | Após cada análise (Passo 9 concluído) |
| `.claude/scripts/*.py` | Após geração de script em lote (Fase 3 do BATCH-RULES) |

**Proibido commitar automaticamente:** `_input-xmls/`, `_output-xmls/`, qualquer outro path.  
**`git push`:** requer confirmação explícita do usuário — nunca automático.
