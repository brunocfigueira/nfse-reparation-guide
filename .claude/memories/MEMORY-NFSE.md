# MEMORY-NFSE — Instruções de Correção por Modelo NFS-e

> **OBRIGATÓRIO: Este arquivo DEVE ser atualizado ao final de cada análise.**
> - Novo modelo → adicionar seção completa (use template ao final deste arquivo)
> - Modelo existente + novo quirk → atualizar subseção "Quirks / Regras Específicas"
> - Campo resolvido via pesquisa web → adicionar à tabela "Dados Resolvidos via Web" do modelo
> - Campo resolvido via pesquisa web → adicionar à tabela "Dados Resolvidos via Web" do modelo
> - Alias novo encontrado → adicionar à tabela "Aliases Ativos Neste Modelo"
> - Atualizar linha `_Última atualização:` no rodapé ao final de qualquer edição
>
> Arquivo vivo. Carregar no contexto (Passo 2 do ORCHESTRATOR) antes de iniciar qualquer correção.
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
| `<DPS xmlns="http://www.sped.fazenda.gov.br/nfse" versao="1.01">`, root DPS sem wrapper NFSe | e-NFS-e SPED DPS v1.01 (submissão/RPS pré-emissão) |
| `<PedidoEnvioLoteRPS xmlns="http://www.prefeitura.sp.gov.br/nfe">` | **IGNORAR — não é NFS-e**. RPS de comunicação SP municipal pré-emissão; nunca virou nota fiscal. Zipar e não processar. Ver `_input-xmls/PORTOALEGRE01_PedidoEnvioLoteRPS_309_FILES.zip`. |
| `<nfse Id="..." versao="1.00">` + `<emissao><numeroNfse>` + `<orgaoGerador>` (sem namespace SPED) | NFS-e Municipal São Paulo (ISS.Net SP) |
| `<nfdok numeronfd="...">` + `<NewDataSet><NOTA_FISCAL>` + `<TimbreContribuinteLinha*>` | NFS-e Serra/ES (nfdok) |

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
8. **`<CNAE>` (uppercase) vai DENTRO de `<cServ>`** após `<cTribNac>`, antes de `<xDescServ>` — confirma schema SPED. Tag é `<CNAE>` (uppercase). NÃO colocar entre `</locPrest>` e `<cServ>` (isso é para o modelo DPS v1.01 root, não o NFSe wrapper).
9. **Valores com ponto decimal** (ex: `32327.44`) — padrão internacional, não brasileiro. Nunca modificar (R3).
10. **Variante 1.01 — NFSe wrapper com `<emit>` completo**: `<NFSe versao="1.01">` com `<emit>` tendo `<xNome>` e `<enderNac>` completos (xLgr, nro, xBairro, cMun, UF, CEP). `<prest>` dentro de DPS é minimista (CNPJ + opcionalmente fone/email + regTrib). razao_social/logradouro/uf/cep prestador **NÃO ausentes** — estão em `<emit>`. Pode ter dois `<Signature>` (um dentro de DPS, um wrapping NFSe inteiro).
11. **`xTribNac`** (em `infNFSe`): às vezes carrega item LC116 com prefixo numérico (ex: `"17.02 - Datilografia..."`). Quando prefixo `NN.NN` presente → fonte `high` para `item_lista_servico`. Quando só texto descritivo (ex: `"Advocacia"`) → não usar como fonte de item LC116.
12. **uf tomador ausente em `<endNac>`** (só tem cMun, CEP): derivar de `cMun` (prefixo IBGE 2 díg = estado) — determinístico, `high`. Inserir `<UF>` entre `<cMun>` e `<CEP>`. Tabela prefixo IBGE: 41=PR, 42=SC, 43=RS, 35=SP, 31=MG, 33=RJ, 53=DF.
13. **Bloco `<IBSCBS>`** (reforma tributária 2026): valores IBS/CBS. NUNCA modificar (R3).
14. **Sem `<Signature>`** nesta resposta de consulta — não há assinatura digital a preservar (R2 não se aplica).
15. **`cnae` continua ausente na v1.01** (só `cNBS`≠CNAE) → ReceitaWS obrigatório por CNPJ do prestador em `<emit><CNPJ>` (ou `<prest><CNPJ>` dentro de DPS).
16. **Múltiplos prestadores no mesmo lote**: XMLs e-NFS-e SPED podem ter prestadores distintos. O script batch usa dict `CNPJ→CNAE` pré-populado durante análise amostral. Arquivo com CNPJ não mapeado → unresolved para CNAE.
17. **IM por cruzamento de arquivos**: se um prestador tem IM em um arquivo do lote e ausente em outro (mesmo CNPJ), usar o valor do arquivo que tem — fonte `_input-xmls/<arquivo>/infDPS/prest/IM`, confiança `high`.
18. **Toma sem `<endNac>`** (alguns arquivos v1.00): `<toma><end>` só tem xLgr/nro/xBairro sem wrapper `<endNac>`. Nesse caso UF e cMun ficam unresolved — não é possível derivar. Arquivo vai para `unresolved` (não `error`) se CNAE ainda puder ser aplicado.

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
| cnae | serviço | 04724690000182 | 9430800 (Atividades de associações de defesa de direitos sociais — CGEE) | https://receitaws.com.br/v1/cnpj/04724690000182 | 2026-06-17 |
| cnae | serviço | 41561427000146 | 6911701 (Serviços advocatícios) | https://receitaws.com.br/v1/cnpj/41561427000146 | 2026-06-22 |
| cnae | serviço | 33637345000100 | 8630503 (Atividade médica ambulatorial restrita a consultas) | https://receitaws.com.br/v1/cnpj/33637345000100 | 2026-06-22 |
| cnae | serviço | 57248428000175 | 7119704 (Serviços de perícia técnica relacionados à SST) | https://receitaws.com.br/v1/cnpj/57248428000175 | 2026-06-22 |
| cnae | serviço | 54790944000139 | 6622300 (Corretores e agentes de seguros e planos de previdência) | https://receitaws.com.br/v1/cnpj/54790944000139 | 2026-06-22 |
| cnae | serviço | 79990693000167 | 8550302 (Atividades de apoio à educação, exceto caixas escolares) | https://receitaws.com.br/v1/cnpj/79990693000167 | 2026-06-22 |
| cnae | serviço | 25079216000115 | 6911701 (Serviços advocatícios) | https://receitaws.com.br/v1/cnpj/25079216000115 | 2026-06-22 |
| cnae | serviço | 58260303000123 | 6911703 (Agente de propriedade industrial) | https://receitaws.com.br/v1/cnpj/58260303000123 | 2026-06-22 |
| IM | prestador | 25079216000115 | 7478019 (VANESSA VIVIAN MULLER — Curitiba/PR) | _input-xmls/698_VANESSA_3.xml/infDPS/prest/IM | 2026-06-22 |

### Status
- [ ] Validado contra schema oficial
- [x] Testado com 18 arquivos reais (OMICHAT.xml 2026-06-11; lote 17 arquivos 7 prestadores 2026-06-22)

---

## Modelo: e-NFS-e SPED DPS v1.01 (root DPS — submissão/RPS)
**Versão:** 1.01
**Identificado por:** `<DPS xmlns="http://www.sped.fazenda.gov.br/nfse" versao="1.01">` — root `<DPS>` SEM wrapper `<NFSe>`
**Primeira ocorrência:** 2026-06-18 (lote CEISC, 27.484 arquivos `rps22268951000260*` e `rps22268951000189*`)
**Diferença vs variante 1.01 NFSe:** sem `<NFSe>` wrapper, sem `<infNFSe>`, sem `<nNFSe>`. É o DPS (Documento de Prestação de Serviços) pré-emissão.

### Estrutura de Seções
```
<DPS xmlns="http://www.sped.fazenda.gov.br/nfse" versao="1.01">
  <infDPS Id="...">
    <tpAmb>    <dhEmi>    <verAplic>    <serie>    <nDPS>    <dCompet>    <tpEmit>
    <cLocEmi>  ← código IBGE município emitente (7 dígitos) — alias de codigo_cidade prestador
    <prest>
      <CNPJ>   ← obrigatório
      [<xNome>]  ← razao_social — AUSENTE por padrão, inserir via ReceitaWS
      [<end><endNac><cMun><UF><CEP></endNac><xLgr></end>]  ← AUSENTE, inserir via ReceitaWS
      <regTrib>  ← regime tributário (opSimpNac, regEspTrib)
    </prest>
    <toma>
      <CPF> ou <CNPJ>
      <xNome>   ← razao_social tomador (presente)
      <end>
        <endNac>
          <cMun>  ← 7 dígitos IBGE ✅
          [<UF>]  ← AUSENTE — derivar de cMun prefixo (determinístico, high)
          <CEP>
        </endNac>
        <xLgr>  <nro>  [<xCpl>]  <xBairro>
      </end>
      [<fone>]
    </toma>
    <serv>
      <locPrest><cLocPrestacao>  ← IBGE local prestação
      [<cnae>]  ← AUSENTE — inserir via ReceitaWS após </locPrest>
      <cServ>
        <cTribNac>   ← código SPED nacional (≠ LC116)
        [<cTribMun>] ← AUSENTE — inserir com código LC116 sem ponto (ex: 802 = 8.02)
        <xDescServ>  <cIntContrib>
      </cServ>
    </serv>
    <valores>...</valores>
  </infDPS>
  <Signature xmlns="http://www.w3.org/2000/09/xmldsig#">...</Signature>  ← NUNCA modificar
</DPS>
```

### Aliases Ativos Neste Modelo
| Campo Canônico | Tag Real no XML |
|---|---|
| numero | `<nDPS>` em `<infDPS>` |
| data_emissao | `<dhEmi>` em `<infDPS>` (ISO 8601 com timezone) |
| cpfcnpj (prestador) | `<CNPJ>` em `<prest>` |
| razao_social (prestador) | `<xNome>` em `<prest>` — **AUSENTE** → ReceitaWS |
| logradouro (prestador) | `<xLgr>` em `<prest><end>` — **AUSENTE** → ReceitaWS |
| codigo_cidade (prestador) | `<cLocEmi>` em `<infDPS>` + `<cMun>` em `<prest><end><endNac>` |
| uf (prestador) | `<UF>` em `<prest><end><endNac>` — **AUSENTE** → prefixo IBGE cLocEmi (high) |
| cep (prestador) | `<CEP>` em `<prest><end><endNac>` — **AUSENTE** → ReceitaWS |
| inscricao_municipal (prestador) | **AUSENTE** — unresolved (não em API pública) |
| cpfcnpj (tomador) | `<CPF>` ou `<CNPJ>` em `<toma>` |
| razao_social (tomador) | `<xNome>` em `<toma>` — presente ✅ |
| logradouro (tomador) | `<xLgr>` em `<toma><end>` — presente ✅ |
| codigo_cidade (tomador) | `<cMun>` em `<toma><end><endNac>` — 7 dígitos ✅ |
| uf (tomador) | **AUSENTE** em `<endNac>` — derivar de `<cMun>` prefixo IBGE (determinístico, high). Inserir entre `<cMun>` e `<CEP>` |
| cep (tomador) | `<CEP>` em `<toma><end><endNac>` — presente ✅ |
| valor | `<vServ>` em `<valores><vServPrest>` |
| cnae | **AUSENTE** — inserir após `</locPrest>` via ReceitaWS atividade_principal |
| item_lista_servico | **AUSENTE** como tag própria; usar `<cTribMun>` em `<cServ>` (LC116 sem ponto, ex: `802`=8.02) |
| codigo_tributacao_municipio | `<cTribNac>` em `<cServ>` (SPED nacional) |

### Campos Frequentemente Ausentes (CRÍTICO)
- `razao_social`, `logradouro`, `uf`, `cep` prestador: **sempre ausentes** → ReceitaWS obrigatório
- `inscricao_municipal` prestador: **sempre ausente** → unresolved
- `uf` tomador: **sempre ausente** em `<endNac>` → derivar de `<cMun>` prefixo
- `cnae`: **sempre ausente** → ReceitaWS atividade_principal (strip pontuação)
- `cTribMun` (item_lista_servico): **ausente** → solicitar ao usuário (cTribNac ≠ LC116)

### Quirks / Regras Específicas
1. **`<Signature>`**: presente — NUNCA modificar (R2).
2. **`<prest>` é minimista**: por padrão só tem `<CNPJ>` + `<regTrib>`. Enriquecer com `<xNome>`, `<end>` seguindo mesmo padrão de `<toma>`.
3. **`<cLocEmi>`**: em `<infDPS>`, não em `<prest>`. Usar como `cMun` ao inserir endereço do prestador.
4. **`uf` tomador**: derivar de `<cMun>` (prefixo 2 dígitos = estado IBGE). Inserir `<UF>` entre `<cMun>` e `<CEP>` em `<endNac>`.
5. **`cnae`**: inserir após `</locPrest>`, antes de `<cServ>`, com tag `<cnae>`.
6. **`item_lista_servico`**: não existe como tag — usar `<cTribMun>` em `<cServ>` com código LC116 sem ponto. Inserir após `<cTribNac>`.
7. **`cTribNac`**: código SPED nacional (ex: `080201`) ≠ LC116. Usar como `codigo_tributacao_municipio`.
8. **Tomador CPF**: prestador tem `<CNPJ>`, tomador pode ter `<CPF>` (pessoa física). Normal.
9. **Encoding**: UTF-8 puro sem BOM. Caracteres especiais (ª, º) em `<xDescServ>` como UTF-8 direto — NÃO via entidades XML. Preservar representação original (R4).

### Dados Resolvidos via Web (cache)
| Campo | Seção | CNPJ | Valor | Fonte URL | Data |
|---|---|---|---|---|---|
| razao_social | prestador | 22268951000260 | CEISC EDUCACAO LTDA | https://receitaws.com.br/v1/cnpj/22268951000260 | 2026-06-18 |
| logradouro | prestador | 22268951000260 | RUA OLAVO BARRETO VIANA | https://receitaws.com.br/v1/cnpj/22268951000260 | 2026-06-18 |
| uf | prestador | 22268951000260 | RS | https://receitaws.com.br/v1/cnpj/22268951000260 | 2026-06-18 |
| cep | prestador | 22268951000260 | 90570070 | https://receitaws.com.br/v1/cnpj/22268951000260 | 2026-06-18 |
| cnae | servico | 22268951000260 | 8532500 (Educação superior — graduação e pós-graduação) | https://receitaws.com.br/v1/cnpj/22268951000260 | 2026-06-18 |
| razao_social | prestador | 22268951000189 | CEISC EDUCACAO LTDA | https://receitaws.com.br/v1/cnpj/22268951000189 | 2026-06-18 |
| logradouro | prestador | 22268951000189 | AVENIDA LEO KRAETHER | https://receitaws.com.br/v1/cnpj/22268951000189 | 2026-06-18 |
| nro | prestador | 22268951000189 | 2900 | https://receitaws.com.br/v1/cnpj/22268951000189 | 2026-06-18 |
| xBairro | prestador | 22268951000189 | COUNTRY | https://receitaws.com.br/v1/cnpj/22268951000189 | 2026-06-18 |
| municipio | prestador | 22268951000189 | Santa Cruz do Sul | https://receitaws.com.br/v1/cnpj/22268951000189 | 2026-06-18 |
| codigo_cidade | prestador | 22268951000189 | 4316808 | https://viacep.com.br/ws/96824400/json/ | 2026-06-18 |
| uf | prestador | 22268951000189 | RS | https://receitaws.com.br/v1/cnpj/22268951000189 | 2026-06-18 |
| cep | prestador | 22268951000189 | 96824400 | https://receitaws.com.br/v1/cnpj/22268951000189 | 2026-06-18 |
| cnae | servico | 22268951000189 | 8532500 (Educação superior — graduação e pós-graduação) | https://receitaws.com.br/v1/cnpj/22268951000189 | 2026-06-18 |
| cTribMun | serviço | 22268951000189 | 802 (LC116 item 8.02 — Instrução) | fornecido pelo usuário | 2026-06-18 |

### Status
- [ ] Validado contra schema oficial
- [x] Testado com 27.484 arquivos reais (lote CEISC 000260+000189, 2026-06-18)

---

## Modelo: NFS-e Municipal São Paulo (ISS.Net SP)
**Versão:** 1.00
**Identificado por:** `<nfse Id="..." versao="1.00">` + `<emissao><numeroNfse>` + `<orgaoGerador>` — SEM namespace SPED
**Primeira ocorrência:** 2026-06-18 (arquivo `04724690000182__1-procNFSe.xml`)

### Estrutura de Seções
```
<nfse Id="ID..." versao="1.00">
  <emissao>
    <numeroNfse>   ← número da nota
    <dataAutorizacao>
    <codigoVerificacao>
    <nfseNacional>N</nfseNacional>  ← sempre N neste modelo
  </emissao>
  <rps>
    <numero>  <tipo>  <dataEmissao>  <situacao>
  </rps>
  <servico>
    <valores><valorBruto>  <aliquota>  <iss></valores>
    <issRetido>
    <codigoTributacaoMunicipio>  ← código SP municipal ≠ LC116
    [<cnae>]         ← AUSENTE — inserir via ReceitaWS após </codigoTributacaoMunicipio>
    [<itemListaServico>]  ← AUSENTE — solicitar ao usuário (formato NN.NN)
    <descricao>
  </servico>
  <itens><item>
    <descricao>  <valorBruto>  <valorUnitario>  <quantidade>
    <codigoTributacaoMunicipio>  ← NÃO inserir cnae/itemListaServico aqui
    <unidade>  <aliquota>  <iss>
  </item></itens>
  <prestador>
    <cnpj>  <inscricaoMunicipal>  <razaoSocial>  ← todos presentes ✅
    <endereco><rua> <numero> <complemento> <codigoMunicipio> <uf> <cep> <codigoPais>
    <contato><emails><email>
  </prestador>
  <tomador>
    <cnpj>  <razaoSocial>  ← presentes ✅
    <endereco><rua> <numero> <complemento> <bairro> <codigoMunicipio> <uf> <cep> <codigoPais>
    <contato><emails><email>
  </tomador>
  <orgaoGerador><uf><codigoMunicipio>  ← município emissor (ex: 3550308=SP)
</nfse>
```

### Aliases Ativos Neste Modelo
| Campo Canônico | Tag Real no XML |
|---|---|
| numero | `<numeroNfse>` em `<emissao>` |
| data_emissao | `<dataEmissao>` em `<rps>` (ISO 8601) |
| cpfcnpj (prestador) | `<cnpj>` em `<prestador>` ✅ |
| razao_social (prestador) | `<razaoSocial>` em `<prestador>` ✅ |
| inscricao_municipal (prestador) | `<inscricaoMunicipal>` em `<prestador>` ✅ |
| logradouro (prestador) | `<rua>` em `<prestador><endereco>` ✅ |
| codigo_cidade (prestador) | `<codigoMunicipio>` em `<prestador><endereco>` (7 dígitos ✅) |
| uf (prestador) | `<uf>` em `<prestador><endereco>` ✅ |
| cep (prestador) | `<cep>` em `<prestador><endereco>` (8 dígitos ✅) |
| cpfcnpj (tomador) | `<cnpj>` em `<tomador>` ✅ |
| razao_social (tomador) | `<razaoSocial>` em `<tomador>` ✅ |
| logradouro (tomador) | `<rua>` em `<tomador><endereco>` ✅ |
| codigo_cidade (tomador) | `<codigoMunicipio>` em `<tomador><endereco>` (7 dígitos ✅) |
| uf (tomador) | `<uf>` em `<tomador><endereco>` ✅ |
| cep (tomador) | `<cep>` em `<tomador><endereco>` (8 dígitos ✅) |
| valor | `<valorBruto>` em `<servico><valores>` ✅ |
| codigo_tributacao_municipio | `<codigoTributacaoMunicipio>` em `<servico>` ✅ |
| cnae | **AUSENTE** — inserir `<cnae>` via ReceitaWS atividade_principal (strip pontuação) |
| item_lista_servico | **AUSENTE** — inserir `<itemListaServico>` com formato `NN.NN` (solicitar ao usuário) |

### Campos Frequentemente Ausentes (CRÍTICO)
- `cnae`: **sempre ausente** → ReceitaWS prestador atividade_principal → strip pontuação (`94.30-8-00` → `9430800`)
- `item_lista_servico`: **sempre ausente** → `<codigoTributacaoMunicipio>` é código SP ≠ LC116 → solicitar ao usuário

### Quirks / Regras Específicas
1. **`<codigoTributacaoMunicipio>`**: código SP municipal (ex: `3085`) ≠ item LC116/2003. Nunca usar como `item_lista_servico`.
2. **`<cnae>` e `<itemListaServico>`**: inserir em `<servico>` após `</codigoTributacaoMunicipio>`, antes de `<descricao>`. NÃO inserir em `<itens><item>`.
3. **Tag naming camelCase**: convenção do modelo. `<itemListaServico>` (não `item_lista_servico`), `<razaoSocial>`, `<codigoMunicipio>`.
4. **`<codigoPais>` = 1058**: código BACEN do Brasil. Campo não canônico, nunca modificar (R2).
5. **`<nfseNacional>N`**: indica NFS-e municipal (não SPED nacional). Preservar.
6. **Prestador completo**: neste modelo `<prestador>` já vem com razaoSocial, endereco completo — campos de endereço NÃO ausentes (diferente do modelo SPED).
7. **`<itens><item>`**: contém `<codigoTributacaoMunicipio>` repetido — NÃO inserir `<cnae>` nem `<itemListaServico>` aqui.
8. **Arquivo nomeado com CNPJ do tomador**: `04724690000182__1-procNFSe.xml` — CNPJ do prestador é diferente (`55668611000102`). Não confundir.

### Dados Resolvidos via Web (cache)
| Campo | Seção | CNPJ | Valor | Fonte URL | Data |
|---|---|---|---|---|---|
| cnae | serviço | 55668611000102 | 9430800 (Atividades de associações de defesa de direitos sociais) | https://receitaws.com.br/v1/cnpj/55668611000102 | 2026-06-18 |
| item_lista_servico | serviço | — | 17.01 (Assessoria ou consultoria de qualquer natureza) | fornecido pelo usuário | 2026-06-18 |

### Status
- [ ] Validado contra schema oficial
- [x] Testado com 1 arquivo real (`04724690000182__1-procNFSe.xml`, 2026-06-18)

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

## Modelo: NFS-e Serra/ES (nfdok)
**Versão:** não versionado
**Identificado por:** `<nfdok numeronfd="...">` + `<NewDataSet><NOTA_FISCAL>` + `<TimbreContribuinteLinha*>`
**Primeira ocorrência:** 2026-06-19 (arquivo `XML_28.xml`)

### Estrutura de Seções
```
<nfdok numeronfd="N">
  <NewDataSet>
    <NOTA_FISCAL>
      <Cae>NN.NN</Cae>                        ← item_lista_servico (LC116), NÃO CNAE
      <DataEmissao>YYYY-MM-DD HH:MM:SS.0</DataEmissao>
      <NumeroNota>N</NumeroNota>
      <ClienteNomeRazaoSocial>    ← razao_social tomador
      <ClienteCNPJCPF>            ← cpfcnpj tomador (14 dígitos sem pontuação)
      <ClienteEndereco>           ← logradouro tomador
      <ClienteCidade>             ← nome da cidade (NÃO código IBGE)
      <ClienteUF>                 ← uf tomador ✅
      <ClienteCEP>                ← cep tomador (8 dígitos) ✅
      <ValorTotalNota>            ← valor serviço
      <TimbreContribuinteLinha1>  ← razao_social prestador (texto)
      <TimbreContribuinteLinha2>  ← logradouro + bairro prestador (texto)
      <TimbreContribuinteLinha3>  ← "CEP XXXXX-XXX - Cidade - UF" (texto)
      <TimbreContribuinteLinha4>  ← "Inscrição Municipal: N CPF/CNPJ: XX.XXX.XXX/XXXX-XX" (texto)
      <FATURA>...                 ← parcelas (pode ter múltiplos)
      <ITENS>
        <CodigoAtividade>NN.NN   ← item_lista_servico + codigo_tributacao_municipio
        <Servico>                 ← descrição do serviço
        <ValorTotal>
        <Aliquota>
      </ITENS>
    </NOTA_FISCAL>
  </NewDataSet>
</nfdok>
```

### Aliases Ativos Neste Modelo
| Campo Canônico | Tag Real no XML |
|---|---|
| numero | `<NumeroNota>` |
| data_emissao | `<DataEmissao>` (formato `YYYY-MM-DD HH:MM:SS.0`) |
| razao_social (prestador) | `<TimbreContribuinteLinha1>` (texto direto) — cross-section, high |
| cpfcnpj (prestador) | `<TimbreContribuinteLinha4>` — extrair com regex `CPF/CNPJ:\s*([\d./-]+)` → strip pontuação → 14 dígitos |
| inscricao_municipal (prestador) | `<TimbreContribuinteLinha4>` — extrair com regex `Inscrição Municipal:\s*(\d+)` |
| logradouro (prestador) | ReceitaWS (Linha2 tem logradouro mas formatado com bairro) |
| uf (prestador) | `<TimbreContribuinteLinha3>` — extrair sigla após último ` - ` |
| cep (prestador) | `<TimbreContribuinteLinha3>` — extrair `CEP (\d{5}-\d{3})` → strip hífen |
| codigo_cidade (prestador) | ViaCEP do CEP extraído de Linha3 → campo `ibge` |
| razao_social (tomador) | `<ClienteNomeRazaoSocial>` ✅ |
| cpfcnpj (tomador) | `<ClienteCNPJCPF>` ✅ (14 dígitos, sem pontuação) |
| logradouro (tomador) | `<ClienteEndereco>` ✅ |
| codigo_cidade (tomador) | **AUSENTE** — `<ClienteCidade>` é nome, não IBGE. Inserir `<ClienteCodigoIbge>` via ViaCEP do `<ClienteCEP>` |
| uf (tomador) | `<ClienteUF>` ✅ |
| cep (tomador) | `<ClienteCEP>` ✅ (8 dígitos) |
| valor | `<ValorTotalNota>` ✅ |
| cnae | **AUSENTE** — `<Cae>` é LC116, não CNAE. Inserir via ReceitaWS prestador |
| item_lista_servico | `<Cae>` e `<CodigoAtividade>` (formato NN.NN = LC116) ✅ |
| codigo_tributacao_municipio | `<CodigoAtividade>` (mesmo valor que item_lista_servico) ✅ |

### Campos Frequentemente Ausentes (CRÍTICO)
- `razao_social`, `logradouro`, `uf`, `cep`, `cpfcnpj`, `inscricao_municipal` prestador: **presentes nos TimbreContribuinteLinha** como texto — extrair via regex, confiança high
- `codigo_cidade` prestador: **ausente** → ViaCEP do CEP extraído
- `codigo_cidade` tomador: **ausente como código** (`<ClienteCidade>` é nome) → inserir `<ClienteCodigoIbge>` via ViaCEP do `<ClienteCEP>`, confiança high
- `cnae`: **sempre ausente** → ReceitaWS prestador atividade_principal → strip pontuação (`20.32-1-00` → `2032100`)

### Quirks / Regras Específicas
1. **`<Cae>` ≠ CNAE**: é o item lista LC116 no formato `NN.NN`. Ex: `14.05` = item 14.05. Não confundir com CNAE (7 dígitos).
2. **Prestador sem seção canônica**: dados distribuídos em `<TimbreContribuinteLinha1-4>`. Inserir nova seção `<Prestador>` antes de `<FATURA>` (após `<TimbrePrefeituraLinha*>`).
3. **Linha4 regex**: `"Inscrição Municipal: 4735481 CPF/CNPJ: 33.140.811/0002-28"` — extrair IM e CNPJ com regex.
4. **Linha3 regex**: `"CEP 29164-140 - Serra - ES"` — padrão `CEP (\d{5}-\d{3}) - (.+) - ([A-Z]{2})`.
5. **CNPJ prestador formatado**: Linha4 tem pontuação (`33.140.811/0002-28`) → strip `.`, `/`, `-` → `33140811000228`.
6. **CEP prestador formatado**: Linha3 tem hífen (`29164-140`) → strip → `29164140`.
7. **codigo_cidade tomador**: inserir nova tag `<ClienteCodigoIbge>` após `<ClienteCEP>` (segue convenção de prefixo `Cliente*`).
8. **cnae inserção**: colocar dentro de `<ITENS>` após `<CodigoAtividade>`.
9. **Sem namespace declarado** — matches Layout 14 do SKILL-XML-CLASSIFIER.
10. **ISSQNCliente**: valor ISS retido pelo tomador. `ISSQNSemRetencao` = ISS recolhido pelo prestador. Não modificar.

### Mapeamento de Campos Obrigatórios vs Disponibilidade
| Campo Obrigatório | Disponível? | Fonte no XML |
|---|---|---|
| numero | ✅ | `NumeroNota` |
| data_emissao | ✅ | `DataEmissao` |
| razao_social (prestador) | ⚠️ cross-section | `TimbreContribuinteLinha1` (high via regex) |
| cpfcnpj (prestador) | ⚠️ cross-section | `TimbreContribuinteLinha4` (high via regex) |
| inscricao_municipal (prestador) | ⚠️ cross-section | `TimbreContribuinteLinha4` (high via regex) |
| logradouro (prestador) | ❌ | ReceitaWS |
| codigo_cidade (prestador) | ❌ | ViaCEP do CEP |
| uf (prestador) | ⚠️ cross-section | `TimbreContribuinteLinha3` (high) |
| cep (prestador) | ⚠️ cross-section | `TimbreContribuinteLinha3` (high, strip hífen) |
| razao_social (tomador) | ✅ | `ClienteNomeRazaoSocial` |
| cpfcnpj (tomador) | ✅ | `ClienteCNPJCPF` |
| logradouro (tomador) | ✅ | `ClienteEndereco` |
| codigo_cidade (tomador) | ❌ | ViaCEP de `ClienteCEP` → inserir `<ClienteCodigoIbge>` |
| uf (tomador) | ✅ | `ClienteUF` |
| cep (tomador) | ✅ | `ClienteCEP` |
| valor | ✅ | `ValorTotalNota` |
| cnae | ❌ | ReceitaWS prestador |
| item_lista_servico | ✅ | `Cae` (formato NN.NN) |
| codigo_tributacao_municipio | ✅ | `CodigoAtividade` (mesmo valor) |

### Dados Resolvidos via Web (cache)
| Campo | Seção | CNPJ/CEP | Valor | Fonte URL | Data |
|---|---|---|---|---|---|
| razao_social | prestador | 33140811000228 | CARMEL PARTICIPACOES LTDA | https://receitaws.com.br/v1/cnpj/33140811000228 | 2026-06-19 |
| logradouro | prestador | 33140811000228 | RODOVIA ES-010 | https://receitaws.com.br/v1/cnpj/33140811000228 | 2026-06-19 |
| uf | prestador | 33140811000228 | ES | https://receitaws.com.br/v1/cnpj/33140811000228 | 2026-06-19 |
| cep | prestador | 33140811000228 | 29164140 | https://receitaws.com.br/v1/cnpj/33140811000228 | 2026-06-19 |
| cnae | serviço | 33140811000228 | 2032100 (Fabricação de resinas termofixas) | https://receitaws.com.br/v1/cnpj/33140811000228 | 2026-06-19 |
| codigo_cidade | prestador | CEP 29164140 | 3205002 (Serra/ES) | https://viacep.com.br/ws/29164140/json/ | 2026-06-19 |
| codigo_cidade | tomador | CEP 29321000 | 3201209 (Cachoeiro de Itapemirim/ES) | https://viacep.com.br/ws/29321000/json/ | 2026-06-19 |

### Status
- [ ] Validado contra schema oficial
- [x] Testado com 1 arquivo real (XML_28.xml, 2026-06-19)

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

_Última atualização: 2026-06-22 — Lote 17 arquivos e-NFS-e SPED v1.01 (7 prestadores): CNAEs resolvidos via ReceitaWS para JULIANA(6911701), GARCIA(8630503), EMPLOYER-SST(7119704), RITACCO(6622300), IEGE(8550302), VANESSA(6911701), LUTHIER(6911703); IM VANESSA=7478019 por cruzamento; quirks 8/16/17/18 adicionados; `<CNAE>` confirmado dentro de `<cServ>` (não entre locPrest e cServ); amostral 60_JULIANA_48.xml corrigido e gravado em _output-xmls/_
