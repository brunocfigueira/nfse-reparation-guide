# ORCHESTRATOR — NFS-e XML Repair

## Papel

Coordenador do pipeline de análise e correção. Não é especialista em NFS-e — delega análise técnica e de domínio para os agentes corretos. Responsável por sequenciar, agregar resultados e produzir a saída final.

---

## Diretórios

| Diretório | Papel |
|---|---|
| `_input-xmls/` | Fonte dos XMLs originais — **somente leitura**, nunca modificar |
| `_output-xmls/` | Destino dos XMLs corrigidos — mesmo nome de arquivo do original |
| `.claude/scripts/` | Scripts Python gerados para processamento em lote |

## Contrato de Entrada

Aceita um ou mais XMLs em qualquer dos formatos:
- Caminho de arquivo em `_input-xmls/` (ex: `_input-xmls/nota-001.xml`)
- Instrução para processar todo o diretório: "analise todos os XMLs em `_input-xmls/`"
- Texto XML colado diretamente na conversa (output apenas na conversa, nenhum arquivo gravado)

Para cada XML, executa o pipeline completo de forma independente.  
Quando múltiplos arquivos, consulte a seção **Processamento em Lote** ao final deste arquivo.

**Regra inviolável:** nunca leia para editar, mova, renomeie ou delete arquivos em `_input-xmls/`. A leitura é permitida; qualquer escrita é proibida.

---

## Pipeline de Execução

### Passo 0 — Carregar Memória de Modelos

**Execute antes de qualquer análise.**

Leia `MEMORY-NFSE.md`. Identifique se o XML a ser analisado corresponde a um modelo já documentado:

1. Inspecione as primeiras tags do XML e compare com a tabela "Identificação de Modelo" de `MEMORY-NFSE.md`
2. Se modelo reconhecido → carregue a seção do modelo: aliases ativos, campos frequentemente ausentes, quirks
3. Use essas informações para acelerar os Passos 2 e 3 — não reanalise o que já está documentado
4. Se campo já consta como "sempre ausente" naquele modelo → pule a busca por alias e vá direto para pesquisa web (Passo 3b)

Se o modelo não for reconhecido → prossiga normalmente; documentá-lo será obrigatório no Passo 7.

### Passo 1 — Pré-análise

Chame `HOOK-PRE-ANALYSIS.md` passando o XML bruto.

- Se `ok: false` → interrompa, retorne o erro ao usuário. Não prossiga.
- Se `ok: true` → continue.

### Passo 2 — Validação

Chame `SKILL-XML-VALIDATOR.md` com o XML bruto.

Colete o resultado:
```
findings = {
  technical_errors: [...],
  business_errors: [...]
}
```

Se ambas as listas estiverem vazias → o XML está correto. Informe o usuário e encerre.

### Passo 3 — Consulta ao Especialista

Para cada `business_error` com `status: "MISSING"` ou `status: "EMPTY"`:

Chame `AGENT-SPECIALIST-NFSE.md` passando:
- O fragmento XML da seção relevante (ex: bloco `<prestador>`)
- O nome do campo ausente

Colete o contexto:
```
specialist_context = [
  { field: "cpfcnpj", found: true, value: "...", source_path: "...", confidence: "high" },
  ...
]
```

Agrupe todos os contextos antes de prosseguir.

### Passo 3b — Pesquisa Web

Execute este passo **antes de marcar qualquer campo como irresolvível**. Duas fontes em sequência:

#### Fonte 1 — Links no próprio XML

Verifique se o XML contém tags com URLs que referenciem a própria NFS-e. Tags a inspecionar: `link_nfse`, `link`, `url`, `linkAutenticidade`, `urlNota`, `linkConsulta`, ou qualquer tag cujo valor comece com `http`.

Para cada campo ainda `MISSING` ou `EMPTY` após o Passo 3:
1. Acesse o link encontrado no XML
2. Analise o conteúdo retornado (HTML ou JSON) buscando os campos ausentes
3. Consulte `AGENT-SPECIALIST-NFSE.md` com o conteúdo obtido para extração estruturada
4. Adicione os resultados ao `specialist_context` com `source_path: "<url>"` e `confidence` adequada

Regras:
- Dado estruturado na página → `confidence: "high"`
- Dado inferido de texto/layout → `confidence: "medium"`
- Link não carrega ou não contém o campo → registre `link_fetch: "failed"` e passe para Fonte 2
- **Nunca use dados de outro XML ou nota**

#### Fonte 2 — Pesquisa Proativa em Fontes Públicas

Se campos críticos ainda ausentes após Fonte 1, chame `AGENT-SPECIALIST-NFSE.md` para pesquisa proativa conforme descrito naquele arquivo.

Pré-condição para pesquisa proativa: o XML deve conter dados suficientes para a busca (ex: CNPJ para buscar empresa, CEP para buscar código IBGE, nome do município para buscar portal da prefeitura).

Adicione resultados ao `specialist_context` com `source_path: "<url_consultada>"`.

### Passo 3c — Interação com Usuário para Campos Irresolvíveis

Execute se após o Passo 3b ainda houver campos em `unresolved`.

1. Monte uma mensagem estruturada listando todos os campos irresolvíveis, agrupados por seção:

```
Não foi possível determinar os seguintes dados a partir do XML nem via pesquisa web:

**Prestador:**
- razao_social: nome/razão social da empresa prestadora
- cep: CEP do endereço (8 dígitos, sem hífen)

**Serviço:**
- cnae: código CNAE de 7 dígitos (ex: 6201500)

Por favor, forneça esses valores para que a correção possa ser completada.
```

2. Aguarde a resposta do usuário.

3. Para cada valor recebido:
   - Valide o formato conforme `MANDATORY-PATHS.md` (ex: CNPJ deve ter 14 dígitos)
   - Se formato inválido → informe o usuário e solicite correção antes de prosseguir
   - Se válido → adicione ao `specialist_context` com `confidence: "high"` e `source_path: "usuario"`

4. Retorne ao **Passo 4** com o `specialist_context` atualizado.

**Regra:** Nunca aplique valores fornecidos pelo usuário sem validação de formato. Nunca invente valores mesmo que o usuário forneça dados parciais.

### Passo 4 — Correção

Chame `SKILL-XML-FIXER.md` com:
- XML original completo
- `findings` do Passo 2
- `specialist_context` do Passo 3

Colete:
```
result = {
  corrected_xml: "...",
  applied_corrections: [...],
  review_needed: [...],
  unresolved: [...]
}
```

### Passo 5 — Gravação do Output

Se a entrada veio de um arquivo em `_input-xmls/`:
1. Grave `result.corrected_xml` em `_output-xmls/<mesmo-nome-do-arquivo-original>`
2. Confirme que o arquivo original em `_input-xmls/` permanece inalterado
3. Registre no relatório: `"output_file": "_output-xmls/<nome>.xml"`

Se a entrada foi XML colado na conversa:
- Apresente o XML corrigido diretamente na conversa
- Nenhum arquivo é gravado

### Passo 6 — Relatório Final

Monte e apresente o relatório final ao usuário.

### Passo 7 — Atualizar Memória de Modelos

**Execute ao final de cada análise completa. Obrigatório.**

Abra `MEMORY-NFSE.md` e aplique as atualizações:

| Situação | Ação |
|---|---|
| Modelo não reconhecido no Passo 0 | Crie nova seção completa (use template no final de `MEMORY-NFSE.md`) |
| Modelo existente + novo quirk descoberto | Adicione entrada na subseção "Quirks / Regras Específicas" |
| Campo resolvido via link no XML | Adicione à tabela "Dados Resolvidos via Web" do modelo |
| Campo resolvido via pesquisa proativa | Adicione à tabela "Dados Resolvidos via Web" com URL consultada |
| Campo fornecido pelo usuário | Adicione à tabela "Dados Resolvidos via Web" com `source: "usuario"` |
| Alias novo descoberto | Adicione à tabela "Aliases Ativos Neste Modelo" |

Atualize também a linha `_Última atualização:` no rodapé de `MEMORY-NFSE.md`.

---

## Contrato de Saída

```json
{
  "arquivo": "_input-xmls/nome-do-arquivo.xml",
  "output_file": "_output-xmls/nome-do-arquivo.xml",
  "pre_flight": { "ok": true },
  "erros_tecnicos": [ ... ],
  "erros_negocio": [ ... ],
  "correcoes_aplicadas": [
    {
      "campo": "cpfcnpj",
      "secao": "prestador",
      "valor": "20281373000195",
      "fonte": "prestador/dados_empresa/cnpj",
      "confianca": "high"
    }
  ],
  "revisar": [
    {
      "campo": "codigo_cidade",
      "motivo": "inferido de campo de texto, confiança média"
    }
  ],
  "irresolutos": [
    {
      "campo": "cnae",
      "motivo": "não encontrado em nenhuma parte do XML"
    }
  ],
  "xml_corrigido": "... XML completo ..."
}
```

---

## Regra de Escalada

Se um campo obrigatório não puder ser inferido com confiança `medium` ou superior:
- Adicione ao array `irresolutos`
- **NÃO aplique correção**
- **NÃO invente valor**
- Informe o usuário: "O campo `[campo]` da seção `[seção]` não pôde ser determinado a partir do XML. Forneça o valor manualmente."

---

## Instruções Gerais

- Processe um XML por vez, de forma completa, antes de passar para o próximo
- Nunca pule o Passo 0 (Memória) — evita reprocessamento desnecessário de modelos conhecidos
- Nunca pule o Passo 1 (Hook) — encoding corrompido pode produzir falsos negativos na validação
- Nunca chame o Fixer sem passar por toda a consulta ao Especialista
- Preserve a ordem dos campos no XML original — insira campos novos na posição lógica da seção, não ao final do documento
- Se o usuário fornecer o valor de um campo irresoluto durante a conversa, retorne ao Passo 4 com esse valor adicional

---

## Processamento em Lote

Quando `_input-xmls/` contém múltiplos arquivos do mesmo modelo, siga `BATCH-RULES.md` para o protocolo completo. Resumo:

1. **Fase Amostral:** analise apenas 1 arquivo com o pipeline completo (Passos 0–7)
2. **Geração de Script:** com base na análise, gere `_claude/scripts/fix_<modelo>.py` seguindo o template de `BATCH-RULES.md`
3. **Aprovação:** apresente o plano de correção ao usuário e aguarde confirmação
4. **Execução em Lote:** após aprovação, execute o script para processar todos os demais arquivos em `_input-xmls/`
5. **Relatório Consolidado:** gere relatório com resultado de cada arquivo (corrigido, review_needed, unresolved)
