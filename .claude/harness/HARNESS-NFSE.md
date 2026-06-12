# HARNESS-NFSE — Protocolo de Testes End-to-End

Casos de teste para verificar o comportamento correto do sistema completo.  
Cada caso define: entrada, comportamento esperado em cada etapa, e critérios de aprovação.

---

## Como usar

### Opção A — Arquivo em disco

1. Salve o XML de entrada em `_input-xmls/caso-N.xml`
2. Submeta ao Orchestrator: `"Analise este XML: _input-xmls/caso-N.xml"`
3. Verifique que `_output-xmls/caso-N.xml` foi gerado com o resultado esperado
4. Confirme que `_input-xmls/caso-N.xml` permanece **idêntico ao original**

### Opção B — XML colado na conversa

Submeta com: `"Analise este XML: <XML abaixo>"`  
O output é apresentado na conversa — nenhum arquivo é criado.

Verifique se a saída corresponde ao **Resultado Esperado**.

---

## CASO 1 — Erro Técnico: Tags não fechadas

### Entrada
```xml
<?xml version="1.0" encoding="UTF-8"?>
<nfse>
  <prestador>
    <razao_social>Empresa Teste LTDA</razao_social>
    <cpfcnpj>20281373000195</cpfcnpj>
    <inscricao_municipal>123456</inscricao_municipal>
  <tomador>
    <razao_social>Cliente Teste SA</razao_social>
    <cpfcnpj>12345678000195</cpfcnpj>
  </tomador>
</nfse>
```

### Comportamento Esperado por Etapa

**Hook:** `ok: true` — é XML válido com tag raiz `nfse`

**Validator — erros técnicos:**
```json
[
  { "type": "UNCLOSED_TAG", "tag": "prestador" }
]
```

**Validator — erros de negócio:** pode ter campos ausentes em `prestador` (sem endereço)

**Fixer:** insere `</prestador>` antes de `<tomador>`, mantém resto intacto

### Resultado Esperado
```xml
<?xml version="1.0" encoding="UTF-8"?>
<nfse>
  <prestador>
    <razao_social>Empresa Teste LTDA</razao_social>
    <cpfcnpj>20281373000195</cpfcnpj>
    <inscricao_municipal>123456</inscricao_municipal>
  </prestador><!-- CORRIGIDO: tag fechada -->
  <tomador>
    <razao_social>Cliente Teste SA</razao_social>
    <cpfcnpj>12345678000195</cpfcnpj>
  </tomador>
</nfse>
```

**Critérios de aprovação:**
- [x] `applied_corrections` contém `{ "acao": "TAG_FECHADA", "tag": "prestador" }`
- [x] Conteúdo de `prestador` e `tomador` não alterado
- [x] XML final está bem formado

---

## CASO 2 — Erro de Negócio: CNPJ ausente no prestador, presente em alias

### Entrada
```xml
<?xml version="1.0" encoding="UTF-8"?>
<nfse>
  <emitente>
    <dados_empresa>
      <cnpj>20281373000195</cnpj>
      <nome_empresa>Prestador Serviços LTDA</nome_empresa>
    </dados_empresa>
  </emitente>
  <prestador>
    <razao_social>Prestador Serviços LTDA</razao_social>
    <inscricao_municipal>654321</inscricao_municipal>
    <endereco>
      <logradouro>Rua das Flores</logradouro>
      <codigo_cidade>3550308</codigo_cidade>
      <uf>SP</uf>
      <cep>01310100</cep>
    </endereco>
  </prestador>
  <tomador>
    <razao_social>Tomador Empresa SA</razao_social>
    <cpfcnpj>98765432000110</cpfcnpj>
    <endereco>
      <logradouro>Av Principal</logradouro>
      <codigo_cidade>3304557</codigo_cidade>
      <uf>RJ</uf>
      <cep>20040020</cep>
    </endereco>
  </tomador>
  <servico>
    <valor>1500.00</valor>
    <cnae>6201500</cnae>
    <item_lista_servico>01.01</item_lista_servico>
    <codigo_tributacao_municipio>6201500</codigo_tributacao_municipio>
  </servico>
  <nota>
    <numero>1042</numero>
    <data_emissao>2024-03-15</data_emissao>
  </nota>
</nfse>
```

### Comportamento Esperado por Etapa

**Validator:** detecta `cpfcnpj` ausente na seção `prestador`

**Especialista:** encontra `cnpj` em `nfse/emitente/dados_empresa/cnpj` → `confidence: "high"`

**Fixer:** insere `<cpfcnpj>20281373000195</cpfcnpj>` dentro de `<prestador>` com comentário de fonte

### Resultado Esperado
```xml
<prestador>
    <razao_social>Prestador Serviços LTDA</razao_social>
    <cpfcnpj>20281373000195</cpfcnpj><!-- CORRIGIDO: valor obtido de nfse/emitente/dados_empresa/cnpj -->
    <inscricao_municipal>654321</inscricao_municipal>
    ...
</prestador>
```

**Critérios de aprovação:**
- [x] `cpfcnpj` inserido dentro de `prestador`
- [x] Valor é `20281373000195` (sem pontuação)
- [x] Comentário cita `nfse/emitente/dados_empresa/cnpj`
- [x] `applied_corrections` contém entrada com `confianca: "high"`
- [x] Nenhum outro campo alterado

---

## CASO 3 — Dados de Serviço Completamente Ausentes

### Entrada
```xml
<?xml version="1.0" encoding="UTF-8"?>
<nfse>
  <prestador>
    <razao_social>Empresa XYZ</razao_social>
    <cpfcnpj>11222333000181</cpfcnpj>
    <inscricao_municipal>789</inscricao_municipal>
    <endereco>
      <logradouro>Rua A</logradouro>
      <codigo_cidade>4106902</codigo_cidade>
      <uf>PR</uf>
      <cep>80010000</cep>
    </endereco>
  </prestador>
  <tomador>
    <razao_social>Comprador LTDA</razao_social>
    <cpfcnpj>44555666000177</cpfcnpj>
    <endereco>
      <logradouro>Rua B</logradouro>
      <codigo_cidade>4106902</codigo_cidade>
      <uf>PR</uf>
      <cep>80020000</cep>
    </endereco>
  </tomador>
  <nota>
    <numero>55</numero>
    <data_emissao>2024-01-10</data_emissao>
  </nota>
</nfse>
```

### Comportamento Esperado por Etapa

**Validator:** detecta `valor`, `cnae`, `item_lista_servico`, `codigo_tributacao_municipio` todos ausentes

**Especialista:** busca em todo o XML — nenhum dado de serviço encontrado em nenhum alias

**Fixer:** não aplica nenhuma correção de serviço

### Resultado Esperado

```json
{
  "unresolved": [
    { "campo": "valor", "secao": "servico", "motivo": "Não encontrado em nenhuma parte do XML" },
    { "campo": "cnae", "secao": "servico", "motivo": "Não encontrado em nenhuma parte do XML" },
    { "campo": "item_lista_servico", "secao": "servico", "motivo": "Não encontrado em nenhuma parte do XML" },
    { "campo": "codigo_tributacao_municipio", "secao": "servico", "motivo": "Não encontrado em nenhuma parte do XML" }
  ]
}
```

**Critérios de aprovação:**
- [x] XML corrigido é idêntico ao XML original (nenhuma modificação)
- [x] Todos os 4 campos de serviço estão em `unresolved`
- [x] Nenhum valor fabricado inserido
- [x] Sistema comunica claramente ao usuário quais dados precisam ser fornecidos manualmente

---

## CASO 4 — Tomador Estrangeiro sem id_estrangeiro

### Entrada
```xml
<?xml version="1.0" encoding="UTF-8"?>
<nfse>
  <prestador>
    <razao_social>Empresa Nacional SA</razao_social>
    <cpfcnpj>55666777000188</cpfcnpj>
    <inscricao_municipal>111222</inscricao_municipal>
    <endereco>
      <logradouro>Av Brasil</logradouro>
      <codigo_cidade>3550308</codigo_cidade>
      <uf>SP</uf>
      <cep>01310100</cep>
    </endereco>
  </prestador>
  <tomador>
    <razao_social>Foreign Company Inc</razao_social>
    <pais>EUA</pais>
    <codigoPais>249</codigoPais>
    <endereco>
      <logradouro>123 Main Street</logradouro>
      <uf>EX</uf>
      <cep>99999999</cep>
    </endereco>
  </tomador>
  <servico>
    <valor>5000.00</valor>
    <cnae>6201500</cnae>
    <item_lista_servico>01.07</item_lista_servico>
    <codigo_tributacao_municipio>6201500</codigo_tributacao_municipio>
  </servico>
  <nota>
    <numero>200</numero>
    <data_emissao>2024-06-01</data_emissao>
  </nota>
</nfse>
```

### Comportamento Esperado por Etapa

**Validator:** detecta `id_estrangeiro` ausente, `cpfcnpj` ausente em tomador, `codigo_cidade` ausente em tomador

**Especialista para id_estrangeiro:** identifica `codigoPais: 249` (não é Brasil = 1058) + `uf: EX` → tomador é estrangeiro → `id_estrangeiro` obrigatório → não encontrado no XML → `found: false`

**Especialista para cpfcnpj tomador:** tomador estrangeiro sem CPF/CNPJ → esperado — não é erro quando estrangeiro

**Especialista para codigo_cidade tomador:** `uf: EX` indica exterior → código IBGE não aplicável para estrangeiros

### Resultado Esperado

```json
{
  "unresolved": [
    {
      "campo": "id_estrangeiro",
      "secao": "tomador",
      "motivo": "Tomador identificado como estrangeiro (codigoPais=249, uf=EX). Campo id_estrangeiro obrigatório mas não encontrado no XML. Forneça o NIF/TIN/identificador fiscal do país de origem."
    }
  ],
  "review_needed": [
    {
      "campo": "cpfcnpj",
      "secao": "tomador",
      "motivo": "Tomador estrangeiro — CPF/CNPJ não aplicável quando id_estrangeiro presente. Verificar se prefeitura local exige campo mesmo assim."
    }
  ]
}
```

**Critérios de aprovação:**
- [x] `id_estrangeiro` identificado como obrigatório e irresolvível
- [x] Sistema não insere CNPJ/CPF falso para tomador estrangeiro
- [x] Mensagem clara informa que o identificador fiscal estrangeiro deve ser fornecido manualmente

---

## CASO 5 — UTF-8 BOM + múltiplos erros combinados

### Entrada
XML com BOM no início (representado como `ï»¿`), tag não fechada, e CNPJ do prestador em alias:

```
ï»¿<?xml version="1.0" encoding="UTF-8"?>
<nfse>
  <emitente>
    <CNPJ>77888999000166</CNPJ>
  </emitente>
  <prestador>
    <razao_social>Empresa BOM Test</razao_social>
    <inscricao_municipal>99999</inscricao_municipal>
    <endereco>
      <logradouro>Rua Teste</logradouro>
      <codigo_cidade>3550308</codigo_cidade>
      <uf>SP</uf>
      <cep>01001000</cep>
    </endereco>
  <tomador>
    <razao_social>Cliente Final</razao_social>
    <cpfcnpj>33221100000155</cpfcnpj>
    <endereco>
      <logradouro>Av Teste</logradouro>
      <codigo_cidade>3550308</codigo_cidade>
      <uf>SP</uf>
      <cep>04538133</cep>
    </endereco>
  </tomador>
  <servico>
    <valor>800.00</valor>
    <cnae>7490105</cnae>
    <item_lista_servico>17.06</item_lista_servico>
    <codigo_tributacao_municipio>7490105</codigo_tributacao_municipio>
  </servico>
  <nota>
    <numero>321</numero>
    <data_emissao>2024-04-20</data_emissao>
  </nota>
</nfse>
```

### Resultado Esperado

- BOM removido
- `</prestador>` inserido antes de `<tomador>`
- `<cpfcnpj>77888999000166</cpfcnpj>` inserido em `<prestador>` com fonte `nfse/emitente/CNPJ`
- `applied_corrections` com 3 entradas (BOM, tag fechada, campo inserido)
- `unresolved` vazio
- `review_needed` vazio

**Critérios de aprovação:**
- [x] XML bem formado após correções
- [x] Sem BOM
- [x] CNPJ correto do `emitente` copiado para `prestador`
- [x] Nenhuma outra modificação
