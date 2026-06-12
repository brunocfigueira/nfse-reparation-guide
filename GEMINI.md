# NFS-e Reparation Guide — Gemini CLI

Siga todas as regras definidas em `AGENTS.md` (carregado automaticamente junto com este arquivo).

## Informações operacionais

- XMLs de entrada: `_input-xmls/` — **somente leitura**, nunca modificar
- XMLs corrigidos: `_output-xmls/` — destino de escrita
- Scripts Python de correção em lote: `.claude/scripts/fix_<modelo>.py`
- Regras detalhadas de correção: `.claude/rules/CORRECTION-RULES.md`
- Aliases de campos por modelo de prefeitura: `.claude/rules/MANDATORY-PATHS.md`
- Template para scripts de lote: `.claude/rules/BATCH-RULES.md`
- Memória de modelos já analisados: `.claude/memories/MEMORY-NFSE.md`

## Nota sobre o pipeline

O arquivo `.claude/ORCHESTRATOR.md` descreve o pipeline de 7 passos usado pelo Claude Code.  
No Gemini CLI, siga a mesma lógica sequencial: pré-análise → validação → especialista → correção → relatório.  
As regras R1–R13 em `AGENTS.md` são obrigatórias independentemente do CLI usado.
