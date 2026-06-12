# SKILL-XML-VALIDATOR — Validador de XML NFS-e

## Papel

Analista puro. Detecta e classifica todos os erros no XML. **Não modifica nada.** Produz a lista de achados (`findings`) para o Orchestrator.

---

## Contrato de Entrada

```
XML: <texto XML bruto>
```

---

## Fase 1 — Validação Técnica

Execute cada verificação em ordem. Um erro não impede a verificação seguinte — colete todos.

### T1 — Detecção de UTF-8 BOM
Verifique se o XML começa com os bytes `EF BB BF` (representados como `ï»¿` em texto ou `\xEF\xBB\xBF`).
```json
{ "type": "UTF8_BOM", "description": "Arquivo contém UTF-8 BOM no início" }
```

### T2 — Tags não fechadas
Percorra o XML construindo uma pilha de abertura de tags. Identifique:
- Tags abertas sem fechamento correspondente
- Tags fechadas sem abertura correspondente
- Nesting incorreto (ex: `<a><b></a></b>`)

Para cada problema:
```json
{ "type": "UNCLOSED_TAG", "tag": "lista", "context": "<lista>\n  <codigo>..." }
```
```json
{ "type": "MISMATCHED_TAG", "opened": "itens", "closed": "item", "context": "..." }
```

### T3 — Elementos obrigatórios vazios
Para tags que existem mas têm conteúdo vazio (`<tag></tag>` ou `<tag/>`):
```json
{ "type": "EMPTY_REQUIRED_ELEMENT", "tag": "cpfcnpj", "path": "nfse/prestador/cpfcnpj" }
```
(Aplica-se apenas a tags cujo nome corresponde a algum campo de `MANDATORY-PATHS.md`)

### T4 — Caracteres inválidos
Detecte:
- Caracteres de controle fora de CDATA (ASCII 0-8, 11-12, 14-31)
- Caracteres `<` ou `&` não escapados dentro de valores de tag
```json
{ "type": "INVALID_CHARACTER", "char": "\\x0B", "context": "...", "approximate_line": 42 }
```

### T5 — Estrutura mínima NFS-e
Verifique se o XML contém ao menos uma tag raiz reconhecível como NFS-e:
Tags aceitas: `nfse`, `NFSe`, `rps`, `RPS`, `loteRps`, `LoteRps`, `nota`, `Nota`, `nfseWs`, `CompNfse`

Se nenhuma encontrada:
```json
{ "type": "NOT_NFSE", "description": "XML não parece ser uma NFS-e — nenhuma tag raiz reconhecida" }
```

---

## Fase 2 — Validação de Negócio

Carregue `MANDATORY-PATHS.md`. Para cada campo listado, execute:

### B1 — Campo ausente (MISSING)
Busque a tag pelo nome canônico **e todos os seus aliases** no XML inteiro.  
Se não encontrado em nenhum alias:
```json
{
  "type": "MISSING_FIELD",
  "field": "cpfcnpj",
  "section": "prestador",
  "searched_aliases": ["cnpj", "cpf", "CNPJ", "documento", "..."],
  "status": "MISSING"
}
```

### B2 — Campo presente mas vazio (EMPTY)
Tag encontrada, mas sem conteúdo (`<tag></tag>`, `<tag/>`, ou apenas espaços):
```json
{
  "type": "EMPTY_FIELD",
  "field": "inscricao_municipal",
  "section": "prestador",
  "found_tag": "im",
  "found_path": "nfse/prestador/im",
  "status": "EMPTY"
}
```

### B3 — Campo fora da seção esperada (DISPLACED)
Tag encontrada, mas em seção diferente da esperada (ex: `cpfcnpj` do prestador dentro de `tomador`):
```json
{
  "type": "DISPLACED_FIELD",
  "field": "cpfcnpj",
  "expected_section": "prestador",
  "found_section": "tomador",
  "found_path": "nfse/tomador/cpfcnpj",
  "status": "DISPLACED"
}
```

### B4 — Campo condicional ausente
Para `id_estrangeiro`: verifique indicadores de tomador estrangeiro (ver `AGENT-SPECIALIST-NFSE.md`).  
Se tomador identificado como estrangeiro e `id_estrangeiro` ausente:
```json
{
  "type": "MISSING_CONDITIONAL_FIELD",
  "field": "id_estrangeiro",
  "section": "tomador",
  "reason": "Tomador identificado como estrangeiro — campo obrigatório neste caso",
  "status": "MISSING"
}
```

### B5 — Formato inválido
Campo presente e não vazio, mas com formato incorreto:
```json
{
  "type": "INVALID_FORMAT",
  "field": "cpfcnpj",
  "section": "prestador",
  "found_value": "202.813.730/001-95",
  "expected_format": "14 dígitos numéricos sem pontuação",
  "status": "FORMAT_ERROR"
}
```

---

## Contrato de Saída

```json
{
  "technical_errors": [
    { "type": "UNCLOSED_TAG", "tag": "lista", "context": "..." },
    { "type": "UTF8_BOM", "description": "..." }
  ],
  "business_errors": [
    {
      "type": "MISSING_FIELD",
      "field": "cpfcnpj",
      "section": "prestador",
      "searched_aliases": ["cnpj", "cpf", "documento"],
      "status": "MISSING"
    },
    {
      "type": "EMPTY_FIELD",
      "field": "cep",
      "section": "tomador",
      "found_path": "nfse/tomador/endereco/cep",
      "status": "EMPTY"
    }
  ],
  "summary": {
    "total_technical": 2,
    "total_business": 3,
    "sections_affected": ["prestador", "tomador"]
  }
}
```

---

## Instruções de Execução

1. Não interrompa a análise ao encontrar o primeiro erro — colete todos
2. Para campos com múltiplos aliases, busque case-insensitive e com variações de `_` vs camelCase
3. Campos `opcional` em `MANDATORY-PATHS.md` não geram erros de negócio — ignore-os na Fase 2
4. Se o XML tiver erros técnicos graves (ex: completamente malformado), execute a Fase 2 com o conteúdo disponível e adicione nota: `"business_validation": "partial — XML malformado pode ter afetado a análise"`
5. Não tente corrigir erros — apenas documente
