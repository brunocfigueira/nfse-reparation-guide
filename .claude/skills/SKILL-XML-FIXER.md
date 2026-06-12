# SKILL-XML-FIXER — Corretor de XML NFS-e

## Papel

Único agente que modifica o XML. Recebe os achados do Validator e o contexto do Especialista, aplica correções seguras seguindo `CORRECTION-RULES.md`, e produz o XML corrigido com relatório completo.

**Leia `CORRECTION-RULES.md` antes de qualquer modificação.**

---

## Diretórios

- Lê de: `_input-xmls/` (somente leitura — nunca escreve aqui)
- Grava em: `_output-xmls/<mesmo-nome-do-arquivo>` (único local de escrita)

## Contrato de Entrada

```
arquivo_origem: "_input-xmls/nome-do-arquivo.xml"   (ou XML bruto se colado na conversa)
xml_original: <XML completo lido do arquivo de origem>
findings: { technical_errors: [...], business_errors: [...] }
specialist_context: [
  { field: "cpfcnpj", section: "prestador", found: true, value: "...", source_path: "...", confidence: "high" },
  ...
]
```

---

## Protocolo de Correção Técnica

Execute em ordem. Re-valide após cada correção antes de prosseguir.

### FT1 — Remoção de UTF-8 BOM

Se `technical_errors` contém `UTF8_BOM`:
1. Remova `\xEF\xBB\xBF` do início do XML
2. Registre:
```json
{ "tipo": "TECNICO", "acao": "BOM_REMOVED", "descricao": "UTF-8 BOM removido do início do arquivo" }
```

### FT2 — Fechamento de tags abertas

Para cada `UNCLOSED_TAG` em `technical_errors`:

Algoritmo:
1. Construa pilha de tags abertas percorrendo o XML do início
2. No ponto onde a tag está aberta sem fechar, insira `</tag>` na posição correta
3. Use heurística innermost-open: feche a mais interna antes das externas
4. Verifique se o fechamento não cria nesting inválido

Exemplo:
```xml
<!-- ANTES -->
<itens>
    <lista>
        <codigo>1703</codigo>
        <situacao>0</situacao>
<!-- DEPOIS -->
<itens>
    <lista>
        <codigo>1703</codigo>
        <situacao>0</situacao>
    </lista>  <!-- adicionado -->
</itens>      <!-- adicionado -->
```

Registre cada fechamento:
```json
{
  "tipo": "TECNICO",
  "acao": "TAG_FECHADA",
  "tag": "lista",
  "tag_pai": "itens",
  "posicao": "após linha com <situacao>0</situacao>"
}
```

### FT3 — Caracteres inválidos

Para cada `INVALID_CHARACTER`:
1. Se estiver dentro de um valor de tag → escape ou remova conforme contexto
2. Caracteres de controle → remova
3. `<` não escapado em valor → substitua por `&lt;`
4. `&` não escapado em valor → substitua por `&amp;`

Registre:
```json
{ "tipo": "TECNICO", "acao": "CHAR_ESCAPADO", "char": "<", "contexto": "..." }
```

---

## Protocolo de Correção de Negócio

Para cada `MISSING_FIELD` ou `EMPTY_FIELD` em `business_errors`:

### FB1 — Verificar contexto do especialista

Localize o campo no `specialist_context`:
```
context = specialist_context.find(c => c.field == field && c.section == section)
```

Se `context` não existe ou `context.found == false` → campo vai para `unresolved`. Fim para este campo.

### FB2 — Aplicar por nível de confiança

#### Confiança `high`

1. Localize a seção correta no XML (ex: `<prestador>`)
2. Insira a tag após a última tag irmã existente na seção
3. Use o **mesmo casing/estilo** das tags irmãs (se irmãs são snake_case, use snake_case; se camelCase, use camelCase)
4. Anote a fonte:

```xml
<cpfcnpj>20281373000195</cpfcnpj><!-- CORRIGIDO: valor obtido de nfse/prestador/dados_empresa/cnpj -->
```

Registre:
```json
{
  "tipo": "NEGOCIO",
  "acao": "CAMPO_INSERIDO",
  "campo": "cpfcnpj",
  "secao": "prestador",
  "valor": "20281373000195",
  "fonte": "nfse/prestador/dados_empresa/cnpj",
  "confianca": "high"
}
```

#### Confiança `medium`

Igual a `high`, mas adicione marcação de revisão:

```xml
<cpfcnpj>20281373000195</cpfcnpj><!-- REVIEW: inferido de nfse/prestador/dados_empresa/cnpj — verificar -->
```

Adicione também a `review_needed`:
```json
{
  "campo": "cpfcnpj",
  "secao": "prestador",
  "valor_aplicado": "20281373000195",
  "fonte": "nfse/prestador/dados_empresa/cnpj",
  "motivo": "Confiança média — inferência por proximidade estrutural, validação humana recomendada"
}
```

#### Confiança `low` ou `found: false`

Não modifique o XML. Adicione a `unresolved`:
```json
{
  "campo": "cnae",
  "secao": "servico",
  "motivo": "Não encontrado em nenhuma parte do XML. Valor deve ser fornecido manualmente.",
  "aliases_buscados": ["CNAE", "codigoCNAE", "codigo_cnae"]
}
```

### FB3 — Campo vazio (EMPTY)

Se a tag existe mas está vazia, e o especialista encontrou o valor em outro local:
1. **Não** remova a tag existente
2. Insira o valor dentro da tag existente
3. Siga as mesmas regras de confiança de FB2

```xml
<!-- ANTES: <inscricao_municipal></inscricao_municipal> -->
<!-- DEPOIS: -->
<inscricao_municipal>123456</inscricao_municipal><!-- CORRIGIDO: valor obtido de nfse/emitente/im -->
```

### FB4 — Seção pai ausente

Se a seção onde o campo deve ser inserido não existe no XML (ex: não há `<prestador>`):
1. Crie a seção mínima necessária
2. Insira o campo dentro dela
3. Posicione a nova seção onde seria esperada estruturalmente

```xml
<prestador>
  <cpfcnpj>20281373000195</cpfcnpj><!-- CORRIGIDO: valor obtido de nfse/emitente/cnpj -->
</prestador>
```

Registre:
```json
{ "tipo": "NEGOCIO", "acao": "SECAO_CRIADA", "secao": "prestador", "motivo": "Seção ausente no XML original" }
```

### FB5 — Dados Fornecidos pelo Usuário

Se `specialist_context` contém entradas com `source_path: "usuario"`:

1. **Confirme cada valor antes de aplicar.** Apresente ao usuário:
   ```
   Vou aplicar as seguintes correções com os dados fornecidos:
   - [secao] > [campo] = "[valor]"
   - [secao] > [campo] = "[valor]"
   Confirma?
   ```

2. Aguarde confirmação explícita. Se o usuário corrigir algum valor neste momento, atualize `specialist_context` antes de aplicar.

3. Após confirmação, aplique com o mesmo protocolo de confiança `high` (FB2).

4. Comentário no XML:
   ```xml
   <razao_social>Empresa Exemplo LTDA</razao_social><!-- CORRIGIDO: valor fornecido pelo usuário -->
   ```

5. Registre em `applied_corrections`:
   ```json
   {
     "tipo": "NEGOCIO",
     "acao": "CAMPO_INSERIDO",
     "campo": "razao_social",
     "secao": "prestador",
     "valor": "Empresa Exemplo LTDA",
     "fonte": "usuario",
     "confianca": "high"
   }
   ```

---

## Contrato de Saída

```json
{
  "corrected_xml": "... XML completo e corrigido ...",
  "applied_corrections": [
    {
      "tipo": "TECNICO",
      "acao": "TAG_FECHADA",
      "tag": "lista",
      "tag_pai": "itens"
    },
    {
      "tipo": "NEGOCIO",
      "acao": "CAMPO_INSERIDO",
      "campo": "cpfcnpj",
      "secao": "prestador",
      "valor": "20281373000195",
      "fonte": "nfse/prestador/dados_empresa/cnpj",
      "confianca": "high"
    }
  ],
  "review_needed": [
    {
      "campo": "codigo_cidade",
      "secao": "tomador",
      "valor_aplicado": "3550308",
      "fonte": "nfse/tomador/enderecoCompleto",
      "motivo": "Inferido de texto de endereço — confiança média"
    }
  ],
  "unresolved": [
    {
      "campo": "cnae",
      "secao": "servico",
      "motivo": "Não encontrado em nenhuma parte do XML"
    }
  ]
}
```

---

## Gravação do Output

Após montar o `corrected_xml`:

1. Grave o conteúdo em `_output-xmls/<nome-do-arquivo-original>`
2. O arquivo de origem em `_input-xmls/` deve permanecer **inalterado** — nunca sobrescreva
3. Se `_output-xmls/` não existir, crie o diretório antes de gravar
4. Se já existir um arquivo com o mesmo nome em `_output-xmls/` → sobrescreva (é uma re-execução)

Se a entrada foi XML colado na conversa (sem arquivo de origem) → retorne o XML corrigido na conversa. Nenhum arquivo é criado.

## Checklist Final

Antes de gravar o output, verifique:

- [ ] XML está bem formado (todas as tags abertas têm fechamento)
- [ ] Nenhuma tag existente foi renomeada ou removida
- [ ] Todos os campos inseridos têm comentário de fonte
- [ ] Campos com confiança `medium` estão em `review_needed`
- [ ] Campos não encontrados estão em `unresolved`
- [ ] Nenhum valor foi inventado
- [ ] Estrutura e indentação original preservadas nas partes não modificadas
- [ ] Arquivo gravado em `_output-xmls/`, não em `_input-xmls/`
