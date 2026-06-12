# NFS-e Reparation Guide — GitHub Copilot

Este projeto corrige XMLs de NFS-e (Nota Fiscal de Serviço Eletrônica) brasileira.
Contexto completo e arquitetura em `AGENTS.md` (raiz do projeto).

---

## DIRETÓRIOS

- `_input-xmls/` — XMLs originais. SOMENTE LEITURA. Nunca modificar.
- `_output-xmls/` — XMLs corrigidos. Destino de escrita.
- `.claude/scripts/` — Scripts Python de correção em lote (gerados automaticamente).

---

## REGRAS DE CORREÇÃO (R1–R13)

### Integridade de Dados

**R1 — Nenhum valor inventado.**
Toda correção cita a fonte inline após a tag de fechamento:
- API/web: `<!-- CORRIGIDO: valor obtido de {url} -->`
- Usuário: `<!-- CORRIGIDO: valor fornecido pelo usuário -->`
- Próprio XML: `<!-- CORRIGIDO: valor obtido de {xpath} -->`
Se fonte não existe → campo vai para `unresolved`.

**R2 — Tags existentes são imutáveis.**
Nunca altere tag que já existe com valor. Só adicione o que está ausente.
Exceção: remoção de UTF-8 BOM.

**R3 — Valores numéricos intocáveis.**
Não modifique valores monetários, alíquotas, códigos, datas existentes.
Se suspeito → `review_needed`.

**R4 — Estrutura original preservada.**
Mantenha ordem, indentação, casing e estilo de aspas. Não reformate seções não modificadas.

### Posicionamento

**R5 — Inserção na posição lógica.**
Campo novo vai dentro da seção correta.
Posição: após a última tag irmã existente. Se seção pai ausente → criar seção pai mínima.

**R6 — Nunca criar seção duplicada.**
Se `<prestador>` existe → inserir dentro dela. Nunca criar duplicata.

### Confiança

**R7 — Confiança mínima para aplicação automática.**

| Confiança | Ação |
|---|---|
| `high` | Aplicar + anotar fonte |
| `medium` | Aplicar + `<!-- REVIEW: inferido de [path] -->` + `review_needed` |
| `low` | NÃO aplicar + `unresolved` |

**R8 — Campos condicionais requerem confirmação.**
`id_estrangeiro`: somente se tomador estrangeiro confirmado com confiança `high`.

### Erros Técnicos

**R9 — Tags não fechadas: heurística innermost-open.**
Feche a tag mais interna primeiro. Re-valide após cada fechamento.

**R10 — UTF-8 BOM.**
Strip bytes `EF BB BF`. Registre `{ "tipo": "BOM_REMOVED" }`. Não é erro de negócio.

**R11 — Uma correção técnica por vez.**
Aplique, re-valide, aplique a próxima.

### Dados Incompletos

**R12 — Nunca completar dados parciais.**
CNPJ 10 dígitos → não complete. CEP 6 dígitos → não complete. → `unresolved` com `INCOMPLETE`.

**R13 — Nunca gerar dados sintéticos.**
Proibido: `00000000000000`, `99999999`, `XXXXXXXXX`. → `unresolved`.

---

## CAMPOS OBRIGATÓRIOS

Aliases detalhados em `.claude/rules/MANDATORY-PATHS.md`.

### Dados Gerais
- `numero` — inteiro positivo
- `data_emissao` — ISO 8601 ou DD/MM/YYYY

### Prestador (seção `prestador` / `emitente`)
- `razao_social`, `cpfcnpj` (14 ou 11 dígitos), `inscricao_municipal`
- `logradouro`, `codigo_cidade` (7 dígitos IBGE), `uf` (2 letras), `cep` (8 dígitos)

### Tomador (seção `tomador` / `destinatario`)
- `razao_social`, `cpfcnpj` (exceto se `id_estrangeiro` presente)
- `id_estrangeiro` — condicional (só se tomador estrangeiro)
- `logradouro`, `codigo_cidade`, `uf`, `cep`

### Serviço (seção `servico` / `itens`)
- `valor` (decimal 2 casas), `cnae` (7 dígitos)
- `item_lista_servico` (formato NN.NN, LC 116/2003)
- `codigo_tributacao_municipio` (alfanumérico por município)

---

## MODO LOTE

Ativar quando `_input-xmls/` tiver 2+ arquivos `.xml`.

1. Analisar menor arquivo pelo pipeline completo
2. Resolver todos os irresolvíveis com o usuário
3. Gerar `.claude/scripts/fix_<modelo_snake_case>.py` com `inject_comments()`
4. Apresentar plano ao usuário e aguardar confirmação
5. Executar: `python .claude/scripts/fix_<modelo>.py --input _input-xmls/ --output _output-xmls/ --report _output-xmls/relatorio-lote.json --skip-existing`

Template do script em `.claude/rules/BATCH-RULES.md`.
