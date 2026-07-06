# NFS-e XML Repair Harness

Sistema de análise, validação e correção de arquivos XML de Nota Fiscal de Serviço Eletrônica (NFS-e) brasileira.

---

## Propósito

Receber um ou mais arquivos XML de NFS-e, detectar erros técnicos e de negócio, inferir dados obrigatórios ausentes a partir do próprio contexto do XML, e aplicar correções seguras e rastreáveis.

**Escopo:** Somente arquivos NFS-e brasileiros. Layouts variam por prefeitura — o sistema não assume um schema fixo.

---

## Diretórios de Trabalho

```
nfse-reparation-guide/
├── _input-xmls/              ← XMLs originais a analisar (NUNCA modificados)
├── _output-xmls/             ← XMLs corrigidos gerados pelo sistema
└── _output-unknown-files/    ← XMLs não identificados como NFS-e (avaliação humana)
```

**Regra de ouro:** arquivos em `_input-xmls/` são somente leitura. O sistema grava o resultado corrigido em `_output-xmls/` com o mesmo nome de arquivo. Os originais permanecem intactos.

## Como Invocar

Para processar um arquivo do diretório de entrada:
```
Analise este XML: _input-xmls/nome-do-arquivo.xml
```

Para múltiplos arquivos:
```
Analise todos os XMLs em _input-xmls/
```

Para colar XML diretamente:
```
Analise este XML: <cole o XML aqui>
```
(Neste caso o output será apresentado na conversa — nenhum arquivo é lido ou gravado)

---

## Arquitetura

```
Usuário submete XML
        │
        ▼
  SKILL-XML-CLASSIFIER  (Passo 1 — SEMPRE)  ← TagScorerEngine (16 layouts)
        │ is_nfse: false ──▶ _output-unknown-files/ + aviso obrigatório
        │ is_nfse: true
        ▼
  HOOK-PRE-ANALYSIS     (Passo 3)           ← encoding, estrutura mínima
        │
        ├── H4 falhou ──▶ reutiliza resultado Passo 1 (Passo 3.1)
        │                       │ NFSe_CONFIRMADA/PROVAVEL → continua
        ▼◀──────────────────────┘
  SKILL-XML-VALIDATOR        ← erros técnicos + negócio
        │ findings[]
        ▼
  AGENT-SPECIALIST-NFSE      ← campos ambíguos
        │ context[]
        ▼
  SKILL-XML-FIXER            ← único agente que modifica XML
        │
        ▼
  Relatório + XML corrigido
```

Estrutura de diretórios e componentes:

| Caminho | Papel |
|---|---|
| `_input-xmls/` | XMLs originais — somente leitura |
| `_output-xmls/` | XMLs corrigidos — gravados pelo sistema |
| `.claude/ORCHESTRATOR.md` | Orquestrador do pipeline (Claude Code) |
| `.claude/agents/AGENT-SPECIALIST-NFSE.md` | Especialista NFS-e |
| `.claude/rules/MANDATORY-PATHS.md` | Paths obrigatórios (aliases detalhados) |
| `.claude/rules/CORRECTION-RULES.md` | Regras de correção (texto canônico) |
| `.claude/skills/SKILL-XML-CLASSIFIER.md` | Classificador NFS-e — TagScorerEngine + 16 layouts |
| `.claude/skills/SKILL-XML-VALIDATOR.md` | Validador |
| `.claude/skills/SKILL-XML-FIXER.md` | Corretor |
| `.claude/harness/HARNESS-NFSE.md` | Harness de testes |
| `.claude/hooks/HOOK-PRE-ANALYSIS.md` | Hook pré-análise |

---

## O que o sistema FAZ

- Detecta má formação XML (tags não fechadas, nesting incorreto)
- Detecta e remove UTF-8 BOM
- Verifica presença de todos os campos obrigatórios
- Busca campos ausentes no próprio contexto do XML (alias de tags, dados em outras seções)
- Aplica correções anotando a fonte de cada dado inserido
- Gera relatório com: correções aplicadas, itens para revisão humana, campos irresolvíveis

## O que o sistema NÃO FAZ

- Inventar valores (CNPJ, endereço, códigos) sem base no XML
- Alterar tags que já existem com dados
- Assumir layout fixo — respeita a estrutura original de cada prefeitura
- Gerar dados incompletos ou parciais
- Modificar valores numéricos (alíquotas, valores monetários) sem correspondência explícita

---

## Saída

```json
{
  "pre_flight": { "ok": true },
  "technical_errors": [...],
  "business_errors": [...],
  "corrected_xml": "...",
  "applied_corrections": [...],
  "review_needed": [...],
  "unresolved": [...]
}
```

Campos `unresolved` indicam dados que não puderam ser inferidos — requerem intervenção humana.

---

## Glossário

| Termo | Definição |
|---|---|
| Erro técnico | Problema estrutural no XML (sintaxe, encoding, tags) |
| Erro de negócio | Campo obrigatório ausente ou vazio no conteúdo |
| Path obrigatório | Caminho/tag que deve existir e ter valor em toda NFS-e |
| Alias | Nome alternativo de uma tag usado por diferentes prefeituras |
| UNRESOLVABLE | Campo obrigatório que não pôde ser inferido do contexto do XML |
| REVIEW_NEEDED | Correção aplicada com confiança média — requer validação humana |

---

## REGRAS DE CORREÇÃO

O Fixer **DEVE** seguir todas estas regras. Violação invalida a correção.

### R1 — Nenhum valor inventado
Toda correção deve citar a fonte exata. Formatos obrigatórios na anotação inline (após `</tag>`):
- Dado de API/web: `<!-- CORRIGIDO: valor obtido de {url} -->`
- Dado informado pelo usuário: `<!-- CORRIGIDO: valor fornecido pelo usuário -->`
- Dado extraído do próprio XML: `<!-- CORRIGIDO: valor obtido de {xpath} -->`

Se a fonte não existir → campo vai para `unresolved`. Fim.

### R2 — Tags existentes são imutáveis
Nunca altere nome, conteúdo ou atributo de tag que já existe com valor. Somente adicione o que está ausente.  
Exceção única: remoção de UTF-8 BOM — permitida e registrada no relatório.

### R3 — Valores numéricos intocáveis
Nunca modifique valores monetários, alíquotas, códigos numéricos ou datas existentes.  
Se suspeito → reporte como `review_needed`.

### R4 — Estrutura original preservada
Mantenha ordem de tags, indentação, casing e estilo de aspas do XML original. Não reformate seções não modificadas.

### R5 — Inserção na posição lógica
Campo novo inserido dentro da seção correta. Posição preferida: após a última tag irmã existente.  
Se seção pai não existir → crie a seção pai mínima e insira dentro.

### R6 — Nunca criar seção duplicada
Se `<prestador>` já existe → insira o campo dentro dela. Nunca crie seção duplicada.

### R7 — Confiança mínima para aplicação automática

| Confiança | Ação |
|---|---|
| `high` | Aplicar correção + anotar fonte |
| `medium` | Aplicar + marcar `<!-- REVIEW: inferido de [path] -->` + adicionar a `review_needed` |
| `low` | NÃO aplicar + adicionar a `unresolved` com raciocínio |

### R8 — Campos condicionais requerem confirmação
`id_estrangeiro`: somente inserir se estrangeiro confirmado com confiança `high`.

### R9 — Correção de tags não fechadas
Heurística **innermost-open**: feche a tag aberta mais interna antes das externas. Re-valide após cada fechamento.

### R10 — Remoção de UTF-8 BOM
Strip bytes `EF BB BF` do início. Registre: `{ "tipo": "BOM_REMOVED" }`. Não é erro de negócio.

### R11 — Uma correção técnica por vez
Aplique, re-valide, aplique a próxima. Nunca múltiplas correções técnicas simultâneas.

### R12 — Nunca completar dados parciais
CNPJ com 10 dígitos → não complete. CEP com 6 dígitos → não complete. → `unresolved` com status `INCOMPLETE`.

### R13 — Nunca gerar dados sintéticos
Proibido: `00000000000000`, `99999999`, `XXXXXXXXX`. Se não há valor real → `unresolved`.

---

## CAMPOS OBRIGATÓRIOS NFS-e

Aliases detalhados e posicionamento completo em `.claude/rules/MANDATORY-PATHS.md`.

### Dados Gerais da Nota
| Campo | Tipo | Obrigatoriedade |
|---|---|---|
| `numero` | número | obrigatório |
| `data_emissao` | data ISO 8601 ou DD/MM/YYYY | obrigatório |

### Dados do Prestador (seção `prestador` / `emitente`)
| Campo | Tipo | Obrigatoriedade |
|---|---|---|
| `razao_social` | texto | obrigatório |
| `cpfcnpj` | 14 dígitos (CNPJ) ou 11 (CPF) | obrigatório |
| `inscricao_municipal` | alfanumérico | obrigatório |
| `logradouro` | texto | obrigatório |
| `codigo_cidade` | 7 dígitos IBGE | obrigatório |
| `uf` | 2 letras maiúsculas | obrigatório |
| `cep` | 8 dígitos sem hífen | obrigatório |

### Dados do Tomador (seção `tomador` / `destinatario`)
| Campo | Tipo | Obrigatoriedade |
|---|---|---|
| `razao_social` | texto | obrigatório |
| `cpfcnpj` | 14 ou 11 dígitos | obrigatório (exceto se `id_estrangeiro` presente) |
| `id_estrangeiro` | NIF/TIN estrangeiro | condicional — só se tomador estrangeiro |
| `logradouro` | texto | obrigatório |
| `codigo_cidade` | 7 dígitos IBGE | obrigatório |
| `uf` | 2 letras maiúsculas | obrigatório |
| `cep` | 8 dígitos sem hífen | obrigatório |

### Dados do Serviço (seção `servico` / `itens`)
| Campo | Tipo | Obrigatoriedade |
|---|---|---|
| `valor` | decimal com 2 casas | obrigatório |
| `cnae` | 7 dígitos | obrigatório |
| `item_lista_servico` | formato `NN.NN` (LC 116/2003) | obrigatório |
| `codigo_tributacao_municipio` | alfanumérico por município | obrigatório |

---

## MODO LOTE

Ative automaticamente quando `_input-xmls/` contiver 2 ou mais arquivos `.xml`.

### Fases

1. **Classificação universal** — executar `SKILL-XML-CLASSIFIER.md` (TagScorerEngine) em TODOS os arquivos antes de qualquer processamento. Mover `NAO_NFSe` para `_output-unknown-files/` com aviso obrigatório. Só prosseguir com arquivos `is_nfse: true`.
2. **Análise amostral** — executar pipeline completo no menor arquivo (bytes). Resolver todos os campos irresolvíveis com o usuário antes de prosseguir.
3. **Gerar script Python** — `.claude/scripts/fix_<modelo_snake_case>.py` com `inject_comments()` para anotações inline.
4. **Aprovação** — apresentar ao usuário: correções, irresolvíveis, lista de arquivos. Aguardar confirmação explícita.
5. **Execução** — `python .claude/scripts/fix_<modelo>.py --input _input-xmls/ --output _output-xmls/ --report _output-xmls/relatorio-lote.json --skip-existing`
6. **Relatório consolidado** — total / corrigidos / review_needed / irresolvíveis / erros.

### Interface CLI dos scripts gerados
```
python fix_<modelo>.py --input <dir> --output <dir> [--dry-run] [--report <arquivo>] [--skip-existing]
```

### Dependências dos scripts (apenas stdlib)
`xml.etree.ElementTree`, `json`, `re`, `argparse`, `pathlib`, `shutil`, `sys`

Detalhamento completo do template em `.claude/rules/BATCH-RULES.md`.
