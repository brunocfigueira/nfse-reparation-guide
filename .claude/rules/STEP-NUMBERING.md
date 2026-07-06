# STEP-NUMBERING — Convenção de Numeração de Passos

## Regra Geral

Use apenas números para identificar passos e hierarquias. **Nunca use letras sufixadas** (`0a`, `1b`, `3c`, etc.).

## Hierarquia

| Nível | Formato | Exemplo | Uso |
|---|---|---|---|
| Sessão (pré-loop) | Passo 0 | Passo 0 | Operações de sessão — executadas uma vez por sessão, fora do loop por arquivo (ex: git sync) |
| Principal | Passo N | Passo 1, Passo 2 | Etapas principais do pipeline, executadas por arquivo |
| Sub-passo | Passo N.M | Passo 3.1, Passo 5.2 | Etapas condicionais ou de suporte de um passo principal |
| Sub-sub-passo | Passo N.M.K | Passo 5.1.1 | Raramente necessário — usar com moderação |

## Regra de Inserção — OBRIGATÓRIA

Ao inserir um passo novo **em qualquer posição**:

1. Determinar onde o passo se encaixa logicamente na sequência
2. **Renumerar TODOS os passos subsequentes afetados** em TODOS os arquivos do escopo (ver seção abaixo)
3. Atualizar TODAS as referências inline (ex: "Continue para o Passo X", "Passo X concluído", "após o Passo X")
4. Atualizar contagem total em `CLAUDE.md` e `GEMINI.md` se houver ("Pipeline de N passos")
5. **Nunca deixar gaps** — sequência deve ser contínua (não pode haver Passo 3 → Passo 5 sem Passo 4)
6. Nunca usar letras para "encaixar" um passo entre dois existentes — renumerar é obrigatório

## Escopo de Arquivos a Verificar Sempre

Ao renumerar, verificar **todos** estes arquivos:

- `.claude/ORCHESTRATOR.md`
- `.claude/rules/BATCH-RULES.md`
- `.claude/rules/STEP-NUMBERING.md` ← este arquivo (atualizar tabela de Passos Atuais se necessário)
- `CLAUDE.md`
- `GEMINI.md`
- `AGENTS.md`
- `README.md`
- `.claude/hooks/HOOK-PRE-ANALYSIS.md`
- `.claude/memories/MEMORY-NFSE.md`

## Fases vs. Passos

| Contexto | Prefixo | Onde definido |
|---|---|---|
| Pipeline principal por arquivo | `Passo N` | `ORCHESTRATOR.md` |
| Pipeline de lote de arquivos | `Fase N` | `BATCH-RULES.md` |
| Checks internos do hook | `H1`–`H5` | `HOOK-PRE-ANALYSIS.md` |
| Regras de correção | `R1`–`R13` | `CORRECTION-RULES.md` |

Os checks (`H1`–`H5`) e regras (`R1`–`R13`) têm nomenclatura própria — **não usar Passo/Fase para eles**.

## Passos Atuais do Pipeline (ORCHESTRATOR)

| Passo | Título | Tipo |
|---|---|---|
| Passo 0 | Sincronização Git | Sessão (uma vez) |
| Passo 1 | Classificação Obrigatória | Por arquivo — NUNCA pular |
| Passo 2 | Carregar Memória de Modelos | Por arquivo — NUNCA pular |
| Passo 3 | Pré-análise | Por arquivo — NUNCA pular |
| Passo 3.1 | Reconfirmação de Layout (fallback H4) | Sub-passo condicional de Passo 3 |
| Passo 4 | Validação | Por arquivo |
| Passo 5 | Consulta ao Especialista | Por arquivo |
| Passo 5.1 | Pesquisa Web | Sub-passo de Passo 5 |
| Passo 5.2 | Interação com Usuário para Campos Irresolvíveis | Sub-passo de Passo 5 |
| Passo 6 | Correção | Por arquivo |
| Passo 7 | Gravação do Output | Por arquivo |
| Passo 8 | Relatório Final | Por arquivo |
| Passo 9 | Atualizar Memória de Modelos | Por arquivo |
| Passo 10 | Commit e Push da Memória | Por arquivo |

## Fases Atuais do Lote (BATCH-RULES)

| Fase | Título |
|---|---|
| Fase 1 | Classificação Universal |
| Fase 2 | Análise Amostral |
| Fase 3 | Geração do Script Python |
| Fase 4 | Aprovação do Plano |
| Fase 5 | Execução em Lote |
| Fase 6 | Relatório Consolidado |
