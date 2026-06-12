# MEMORY-NFSE — Instruções de Correção por Modelo NFS-e

> **OBRIGATÓRIO: Este arquivo DEVE ser atualizado ao final de cada análise.**
> - Novo modelo → adicionar seção completa (use template ao final deste arquivo)
> - Modelo existente + novo quirk → atualizar subseção "Quirks / Regras Específicas"
> - Campo resolvido via pesquisa web → adicionar à tabela "Dados Resolvidos via Web" do modelo
> - Campo resolvido via pesquisa web → adicionar à tabela "Dados Resolvidos via Web" do modelo
> - Alias novo encontrado → adicionar à tabela "Aliases Ativos Neste Modelo"
> - Atualizar linha `_Última atualização:` no rodapé ao final de qualquer edição
>
> Arquivo vivo. Carregar no contexto (Passo 0 do ORCHESTRATOR) antes de iniciar qualquer correção.
> Formato: uma seção por modelo. Dentro: layout, campos problemáticos, regras específicas, cache de dados web.

---

## Como usar este arquivo

1. Identificar o modelo do XML recebido (ver seção "Identificação de Modelo")
2. Ler a seção correspondente — ela contém: estrutura esperada, aliases ativos, campos frequentemente ausentes
3. Aplicar correções conforme CORRECTION-RULES.md + instruções do modelo
4. Atualizar este arquivo se descobrir novo padrão ou quirk do modelo

---

## Identificação de Modelo

| Indicador no XML | Modelo |
|---|---|
| `<retorno><nfse><nf>`, `<numero_nfse>`, `<prestador>` flat, `<itens><lista>` | ISS Atende.Net (Colombo/PR e outros municípios) |
| `<InfNfse>`, namespace `nfse.abrasf.org.br` | ABRASF v1 / v2 |
| `<nfse>`, `<prestador>`, `<tomador>` flat | Modelo Simplificado Genérico |
| `<RPS>`, `<InfRps>` | ABRASF RPS |
| `<Nota>`, `<Cabecalho>`, `<Emitente>` | ISS Net / Betha |
| `<NFSe>`, `<DadosPrestacao>` | Governa / e-NFS-e Nacional |
| `<NFSe xmlns="http://www.sped.fazenda.gov.br/nfse">`, `<infNFSe>`, `<DPS>` | e-NFS-e Nacional SPED/gov.br (Receita Federal) |

---

## MODELOS ANALISADOS

---

## Modelo: e-NFS-e Nacional SPED/gov.br
**Versão:** 1.00
**Identificado por:** `<NFSe xmlns="http://www.sped.fazenda.gov.br/nfse">` + `<infNFSe>` + `<DPS>`
**Primeira ocorrência:** 2026-06-11 (arquivo `OMICHAT.xml`)

### Estrutura de Seções
```
<NFSe versao="1.00" xmlns="http://www.sped.fazenda.gov.br/nfse">
  <infNFSe Id="...">
    <nNFSe>          ← número da nota
    <cLocIncid>      ← código IBGE município prestação (7 dígitos) ✅
    <xTribNac>       ← descrição tributação nacional (não é item LC 116)
    <emit>           ← prestador: só <CNPJ> — SEM razao_social, endereço
    <valores>        ← valores financeiros (NÃO modificar)
    <DPS versao="1.00">
      <infDPS Id="...">
        <dhEmi>      ← data/hora emissão ISO 8601
        <cLocEmi>    ← código IBGE emitente (alias de codigo_cidade prestador)
        <prest>      ← dados adicionais prestador (fone, email, regTrib) — SEM endereço
        <toma>       ← tomador: só <CNPJ> — SEM razao_social, endereço
        <serv>
          <locPrest><cLocPrestacao>  ← IBGE local prestação
          <cServ>
            <cTribNac>   ← código tributação nacional (≠ LC 116/2003)
            <xDescServ>  ← descrição livre do serviço
            <cNBS>       ← NBS (Nomenclatura Brasileira de Serviços — ≠ CNAE)
        <valores>    ← valores DPS
  <Signature>        ← assinatura digital XML — NUNCA modificar
```

### Aliases Ativos Neste Modelo
| Campo Canônico | Tag Real no XML |
|---|---|
| numero | `<nNFSe>` em `<infNFSe>` |
| data_emissao | `<dhEmi>` em `<infDPS>` (ISO 8601 com timezone) |
| cpfcnpj (prestador) | `<CNPJ>` em `<emit>` e `<prest>` |
| razao_social (prestador) | **AUSENTE** — buscar ReceitaWS |
| logradouro (prestador) | **AUSENTE** — buscar ReceitaWS |
| codigo_cidade (prestador) | `<cLocEmi>` em `<infDPS>` (7 dígitos IBGE ✅) |
| uf (prestador) | **AUSENTE** — inferir de cLocEmi ou ReceitaWS |
| cep (prestador) | **AUSENTE** — buscar ReceitaWS |
| inscricao_municipal (prestador) | **AUSENTE** — unresolved (não na API pública) |
| cpfcnpj (tomador) | `<CNPJ>` em `<toma>` |
| razao_social (tomador) | **AUSENTE** — buscar ReceitaWS |
| logradouro (tomador) | **AUSENTE** — buscar ReceitaWS |
| codigo_cidade (tomador) | **AUSENTE** — inferir de municipio+uf ReceitaWS (medium) |
| uf (tomador) | **AUSENTE** — buscar ReceitaWS |
| cep (tomador) | **AUSENTE** — buscar ReceitaWS |
| valor | `<vServ>` em `<valores><vServPrest>` |
| cnae | **AUSENTE** — buscar ReceitaWS cnae_principal (remover pontuação: `62.02-3-00` → `6202300`) |
| item_lista_servico | **AUSENTE** — `cTribNac` ≠ LC 116. Solicitar ao usuário. |
| codigo_tributacao_municipio | `<cTribNac>` em `<cServ>` (código SPED nacional — aceitar como código tributação neste modelo) |

### Campos Frequentemente Ausentes (CRÍTICO)
- `razao_social` prestador e tomador: **sempre ausentes** — ReceitaWS obrigatório
- `logradouro` prestador e tomador: **sempre ausentes** — ReceitaWS obrigatório
- `uf` e `cep` prestador e tomador: **sempre ausentes** — ReceitaWS obrigatório
- `codigo_cidade` tomador: **ausente** — inferível de municipio+uf ReceitaWS (medium → REVIEW)
- `inscricao_municipal` prestador: **ausente** — não disponível em fontes públicas → unresolved
- `cnae`: **ausente** — ReceitaWS cnae_principal → remover pontuação (`.`, `-`) → 7 dígitos
- `item_lista_servico`: **ausente** — `cTribNac` ≠ LC 116 → solicitar ao usuário

### Quirks / Regras Específicas
1. **`<Signature>`**: bloco de assinatura digital ao final — NUNCA modificar (R2).
2. **`cTribNac`**: código SPED nacional (ex: `010701`) ≠ item lista LC 116/2003. Usar como `codigo_tributacao_municipio` neste modelo. Para `item_lista_servico` → solicitar ao usuário.
3. **`cNBS`**: Nomenclatura Brasileira de Serviços (ex: `115013000`) ≠ CNAE. Não usar como CNAE.
4. **CNAE da ReceitaWS**: vem formatado (`62.02-3-00`) → strip pontuação → `6202300` (7 dígitos).
5. **`codigo_cidade` tomador**: ReceitaWS retorna `municipio` (nome) + `uf`. Código IBGE deve ser inferido — confiança `medium`. Cidades muito conhecidas (São Paulo=3550308) aceitáveis com REVIEW. Para cidades ambíguas → unresolved.
6. **Campos inseridos em `<emit>`**: razao_social, logradouro, uf, cep do prestador vão dentro de `<emit>` (após `</CNPJ>`).
7. **Campos inseridos em `<toma>`**: razao_social, logradouro, codigo_cidade, uf, cep do tomador vão dentro de `<toma>` (após `</CNPJ>`).
8. **cnae e item_lista_servico**: inseridos em `<serv>` após `</locPrest>`, antes de `<cServ>`.
9. **Valores com ponto decimal** (ex: `32327.44`) — padrão internacional, não brasileiro. Nunca modificar (R3).

### Dados Resolvidos via Web (cache)
| Campo | Seção | CNPJ usado | Valor | Fonte URL | Data |
|---|---|---|---|---|---|
| razao_social | prestador | 23880273000173 | OMNICHAT TECNOLOGIA LTDA | https://receitaws.com.br/v1/cnpj/23880273000173 | 2026-06-11 |
| logradouro | prestador | 23880273000173 | AVENIDA PREF OSMAR CUNHA | https://receitaws.com.br/v1/cnpj/23880273000173 | 2026-06-11 |
| uf | prestador | 23880273000173 | SC | https://receitaws.com.br/v1/cnpj/23880273000173 | 2026-06-11 |
| cep | prestador | 23880273000173 | 88015100 | https://receitaws.com.br/v1/cnpj/23880273000173 | 2026-06-11 |
| cnae | serviço | 23880273000173 | 6202300 (Desenvolvimento e licenciamento de programas customizáveis) | https://receitaws.com.br/v1/cnpj/23880273000173 | 2026-06-11 |
| razao_social | tomador | 58731662000111 | RI HAPPY BRINQUEDOS S.A. | https://receitaws.com.br/v1/cnpj/58731662000111 | 2026-06-11 |
| logradouro | tomador | 58731662000111 | AV ENG LUIZ CARLOS BERRINI | https://receitaws.com.br/v1/cnpj/58731662000111 | 2026-06-11 |
| codigo_cidade | tomador | 58731662000111 | 3550308 (São Paulo/SP) | inferido de municipio=SAO PAULO+uf=SP | 2026-06-11 |
| uf | tomador | 58731662000111 | SP | https://receitaws.com.br/v1/cnpj/58731662000111 | 2026-06-11 |
| cep | tomador | 58731662000111 | 04571900 | https://receitaws.com.br/v1/cnpj/58731662000111 | 2026-06-11 |

### Status
- [ ] Validado contra schema oficial
- [x] Testado com 1 arquivo real (OMICHAT.xml, 2026-06-11)

---

## Modelo: ISS Atende.Net
**Versão:** não versionado explicitamente
**Identificado por:** `<retorno><nfse><nf><numero_nfse>` + `<prestador>` flat + `<itens><lista>`
**Primeira ocorrência:** 2026-06-09 (arquivo `EORH-2025-03-43276.xml`)

### Estrutura de Seções
```
<retorno>
  <mensagem><codigo/></mensagem>
  <nfse>
    <nf>            ← dados gerais da nota (numero, datas, valores, observacao)
    <prestador>     ← cpfcnpj, cidade (IBGE TRUNCADO 4 dígitos!), inscricao_municipal — SEM razao_social, SEM endereco
    <tomador>       ← campos flat, SEM sub-seção <endereco>
    <itens>
      <lista>       ← codigo_item_lista_servico, aliquota, valores, descritivo
```

### Aliases Ativos Neste Modelo
| Campo Canônico | Tag Real no XML |
|---|---|
| numero | `<numero_nfse>` |
| data_emissao | `<data_nfse>` (formato DD/MM/YYYY) |
| cpfcnpj (prestador) | `<cpfcnpj>` dentro de `<prestador>` |
| inscricao_municipal (prestador) | `<inscricao_municipal>` dentro de `<prestador>` |
| codigo_cidade (prestador) | `<cidade>` dentro de `<prestador>` — **ATENÇÃO: 4 dígitos, não 7** |
| razao_social (prestador) | **AUSENTE** — não existe no XML |
| logradouro (prestador) | **AUSENTE** — não existe no XML |
| uf (prestador) | **AUSENTE** — não existe no XML |
| cep (prestador) | **AUSENTE** — não existe no XML |
| razao_social (tomador) | `<nome_razao_social>` |
| cpfcnpj (tomador) | `<cpfcnpj>` dentro de `<tomador>` |
| logradouro (tomador) | `<logradouro>` dentro de `<tomador>` flat |
| codigo_cidade (tomador) | `<cidade>` dentro de `<tomador>` — **ATENÇÃO: 4 dígitos, não 7** |
| uf (tomador) | `<estado>` |
| cep (tomador) | `<cep>` (8 dígitos, sem hífen — OK) |
| item_lista_servico | `<codigo_item_lista_servico>` dentro de `<itens><lista>` |
| valor | `<valor_total>` em `<nf>` ou `<valor_tributavel>` em `<itens><lista>` |
| codigo_tributacao_municipio | **AUSENTE** — não mapeado neste modelo |
| cnae | **AUSENTE** — não existe no XML |

### Campos Frequentemente Ausentes (CRÍTICO)
- `razao_social (prestador)`: **sempre ausente** neste modelo → `unresolved` obrigatório
- `logradouro (prestador)`: **sempre ausente** → `unresolved`
- `uf (prestador)`: **sempre ausente** → `unresolved` (município Colombo é PR, mas não está no XML)
- `cep (prestador)`: **sempre ausente** → `unresolved`
- `codigo_cidade`: presente mas com **apenas 4 dígitos** (ex: `7513`) — IBGE requer 7 → `unresolved` com `INCOMPLETE`
- `cnae`: **sempre ausente** → `unresolved`
- `codigo_tributacao_municipio`: **sempre ausente** → `unresolved`

### Quirks / Regras Específicas
1. **`<cidade>` = 4 dígitos** — este modelo usa código IBGE truncado (sem os 2 primeiros dígitos de estado). Ex: `7513` em vez de `4104808` (Colombo/PR). Tratar como `INCOMPLETE` — nunca completar inferindo o estado.
2. **`<observacao>` com encoding quebrado** — contém sequências `ï¿½` (UTF-8 mal interpretado como Latin-1). São artefatos de encoding, não erro de negócio. Não corrigir texto — reportar como `review_needed` se impactar campo obrigatório.
3. **`<descritivo>` dentro de `<itens><lista>`** — texto livre com detalhamento financeiro. Pode conter encoding quebrado. Não é campo obrigatório canônico.
4. **Prestador sem dados de endereço** — seção `<prestador>` contém apenas `cpfcnpj`, `cidade`, `inscricao_municipal`. Todos os campos de endereço do prestador são `unresolved` neste modelo.
5. **Tomador com `<cidade>` 4 dígitos** — mesmo problema do prestador.
6. **`<sobrenome_nome_fantasia>0</sobrenome_nome_fantasia>`** — valor `0` é placeholder, não dado real. Ignorar.
7. **`<link_nfse>`** — URL de autenticidade. Não é campo canônico obrigatório.
8. **Valores monetários** com formato brasileiro (`67.075,49`) — ponto como separador de milhar, vírgula como decimal. Nunca modificar.

### Mapeamento de Campos Obrigatórios vs Disponibilidade
| Campo Obrigatório | Disponível? | Fonte no XML |
|---|---|---|
| numero | ✅ | `nfse/nf/numero_nfse` |
| data_emissao | ✅ | `nfse/nf/data_nfse` |
| razao_social (prestador) | ❌ | `unresolved` |
| cpfcnpj (prestador) | ✅ | `nfse/prestador/cpfcnpj` |
| inscricao_municipal (prestador) | ✅ | `nfse/prestador/inscricao_municipal` |
| logradouro (prestador) | ❌ | `unresolved` |
| codigo_cidade (prestador) | ⚠️ INCOMPLETO | `nfse/prestador/cidade` (4 dígitos) |
| uf (prestador) | ❌ | `unresolved` |
| cep (prestador) | ❌ | `unresolved` |
| razao_social (tomador) | ✅ | `nfse/tomador/nome_razao_social` |
| cpfcnpj (tomador) | ✅ | `nfse/tomador/cpfcnpj` |
| logradouro (tomador) | ✅ | `nfse/tomador/logradouro` |
| codigo_cidade (tomador) | ⚠️ INCOMPLETO | `nfse/tomador/cidade` (4 dígitos) |
| uf (tomador) | ✅ | `nfse/tomador/estado` |
| cep (tomador) | ✅ | `nfse/tomador/cep` |
| valor | ✅ | `nfse/nf/valor_total` |
| cnae | ❌ | `unresolved` |
| item_lista_servico | ✅ | `nfse/itens/lista/codigo_item_lista_servico` |
| codigo_tributacao_municipio | ❌ | `unresolved` |

### Dados Resolvidos via Web (cache)

> Reutilize esses dados em análises futuras do mesmo modelo/CNPJ sem nova consulta.

| Campo | Seção | CNPJ/CEP usado | Valor | Fonte URL | Data |
|---|---|---|---|---|---|
| razao_social | prestador | 79634960000163 | EMPLOYER ORGANIZACAO DE RECURSOS HUMANOS S.A. | https://receitaws.com.br/v1/cnpj/79634960000163 | 2026-06-10 |
| logradouro | prestador | 79634960000163 | R ANTONIO CHEMIN | https://receitaws.com.br/v1/cnpj/79634960000163 | 2026-06-10 |
| uf | prestador | 79634960000163 | PR | https://receitaws.com.br/v1/cnpj/79634960000163 | 2026-06-10 |
| cep | prestador | 79634960000163 | 83403515 | https://receitaws.com.br/v1/cnpj/79634960000163 | 2026-06-10 |
| codigo_cidade | prestador | CEP 83403515 | 4105805 (Colombo/PR) | https://viacep.com.br/ws/83403515/json/ | 2026-06-10 |
| cnae | servico | 79634960000163 | 7830200 (Fornecimento e gestão de RH) | https://receitaws.com.br/v1/cnpj/79634960000163 | 2026-06-10 |

### Status
- [ ] Validado contra schema oficial
- [x] Testado com 31 arquivos reais (lote EORH-2025-03-43276 a 43306, 2026-06-11)

---

### Template para novo modelo (copiar ao adicionar):

```
## Modelo: [NOME DO MODELO]
**Versão:** [versão se conhecida]
**Identificado por:** [tag/namespace único]
**Primeira ocorrência:** [data YYYY-MM-DD]

### Estrutura de Seções
- Prestador: `<[tag]>` contém `[campos diretos ou sub-seção endereco]`
- Tomador: `<[tag]>` contém `[campos diretos ou sub-seção endereco]`
- Serviço: `<[tag]>` contém `[campos]`

### Aliases Ativos Neste Modelo
| Campo Canônico | Tag Real no XML |
|---|---|
| cpfcnpj (prestador) | `<Cnpj>` |
| razao_social (prestador) | `<RazaoSocial>` |
| ... | ... |

### Campos Frequentemente Ausentes
- `[campo]`: ausente em X% dos XMLs; buscar valor em `[xpath_alternativo]`

### Quirks / Regras Específicas
- [qualquer comportamento não-padrão do modelo]
- [armadilhas conhecidas]

### Dados Resolvidos via Web (cache)
| Campo | Seção | Valor | Fonte URL | Data |
|---|---|---|---|---|
| _(nenhum ainda)_ | | | | |

### Status
- [ ] Validado contra schema oficial
- [ ] Testado com 5+ arquivos reais
```

---

## REGRAS TRANSVERSAIS (todos os modelos)

Estas regras aplicam independente do modelo. Derivadas de CORRECTION-RULES.md + experiência acumulada.

### Campos nunca inventados
`cpfcnpj`, `cep`, `codigo_cidade` (IBGE 7 dígitos), `inscricao_municipal` → se ausente e sem fonte no XML → `unresolved`.

### Confiança obrigatória para aplicar
- `high`: aplicar + anotar fonte com `<!-- CORRIGIDO: valor obtido de [xpath] -->`
- `medium`: aplicar + marcar `<!-- REVIEW: inferido de [xpath] -->`
- `low`: não aplicar → `unresolved`

### Campos parciais
CNPJ < 14 dígitos, CEP < 8 dígitos, IBGE ≠ 7 dígitos → `unresolved` com status `INCOMPLETE`. Nunca completar.

### Ordem de busca para valor ausente
1. Mesma seção (`prestador`, `tomador`, `servico`)
2. Seção irmã (ex: `emitente` quando `prestador` ausente)
3. Cabeçalho / metadados do documento
4. Outro campo com alias reconhecido (ver MANDATORY-PATHS.md)
5. Nenhuma das anteriores → `unresolved`

---

_Última atualização: 2026-06-11 — novo modelo e-NFS-e Nacional SPED/gov.br adicionado (OMICHAT.xml); lote ISS Atende.Net 31 arquivos processados com sucesso_
