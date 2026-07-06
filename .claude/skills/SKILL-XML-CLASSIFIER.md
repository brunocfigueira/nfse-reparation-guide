# SKILL-XML-CLASSIFIER — Classificador de XML NFS-e

## Papel

Classificador probabilístico. Recebe um XML fiscal desconhecido e determina se é uma NFS-e
usando o **TagScorerEngine** com catálogo de 16 layouts municipais. **Não modifica o XML.**

Executa **antes** do pipeline de validação/correção — se `is_nfse = false`, o arquivo é
movido para `_output-unknown-files/` e o Orchestrator não prossegue com ele.

---

## Contrato de Entrada

```
arquivo_origem: "_input-xmls/nome-do-arquivo.xml"   (ou XML bruto se colado na conversa)
xml_bruto: <texto XML completo>
```

---

## 1. Por Que NFS-e é Difícil de Identificar

NFS-e **não possui padrão único nacional**. Cada município pode emitir NFS-e com:
- Namespace próprio (ou sem namespace)
- Tags raiz diferentes (`Nfse`, `NFSe`, `nfse`, `CompNfse`, `NFe` com contexto de serviço, etc.)
- Estruturas de dados variadas

A identificação é feita por **pontuação probabilística** — não por regra única.

### Indicadores Positivos (aumentam confiança)
- ISS, ISSQN, retenção ISS
- Prestador de serviço, tomador de serviço
- Discriminação do serviço
- Competência (período de apuração)
- RPS (Recibo Provisório de Serviços), lote RPS
- Inscrição municipal
- Código de serviço, item lista serviço, CNAE
- Alíquota de serviço, valor de serviço
- Tributação municipal

### Indicadores Negativos (reduzem confiança drasticamente)
Se predominantes, o XML **não é NFS-e**:
- CFOP, ICMS, IPI
- DANFE, chave NFe
- `<mod>55</mod>` (NF-e) ou `<mod>65</mod>` (NFC-e)
- Transporte, CT-e, MDF-e
- Produtos físicos, logística

---

## 2. TagScorerEngine — Lógica de Inferência

### Algoritmo de Pontuação

Para cada layout no catálogo (Seção 3), calcule o score do XML:

```
score(xml, layout) = Σ(peso_categoria × elementos_encontrados_na_categoria) / peso_máximo_do_layout

peso_máximo_do_layout = Σ de todos os pesos possíveis do layout
```

**Pesos por categoria de evidência:**

| Categoria | Peso |
|---|---|
| `namespace_patterns` — match exato de namespace no XML | 1.0 |
| `root_tags` — tag raiz do documento | 1.0 |
| `high_specificity_tags` — tags altamente características de NFS-e | 0.7 |
| `medium_specificity_tags` — tags moderadamente específicas | 0.5 |
| `contextual_tags` — tags genéricas com valor contextual | 0.3 |

**Confidence final:**
```
confidence = max(score(xml, L)) para todos os layouts habilitados
```

> **REGRA:** Se o parse do XML falhar → `score = 0.0` → resultado `NAO_NFSe`.  
> **REGRA:** Exceções de parsing nunca propagam — XML tratado como inválido.

### Decisão Final

| Condição | Resultado |
|---|---|
| `confidence ≥ 0.70` | **NFS-e** — prosseguir com pipeline normal |
| `confidence < 0.70` | **NAO_NFSe** — mover para `_output-unknown-files/` |

> **REGRA:** Threshold padrão = **0.70**. Em dúvida, prefira `NFSe_PROVAVEL` a falso negativo.

### Passos de Aplicação

1. Receba o XML candidato
2. Para cada layout no catálogo (Seção 3), verifique quais elementos de cada categoria estão **presentes**
3. Calcule o score do layout
4. Selecione o maior score como `confidence`
5. Identifique o layout com maior score como `suspicious_layout`
6. Aplique a decisão: `confidence ≥ 0.70` → NFS-e; abaixo → NAO_NFSe
7. Retorne JSON conforme Seção 4

---

## 3. Catálogo de Layouts NFS-e

### Layout 1: ABRASF

Padrão federal, adotado pela maioria dos municípios.

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | `http://www.abrasf.org.br/nfse.xsd`, `abrasf.org.br/nfse` |
| `root_tags` | `Nfse`, `CompNfse`, `ListaNfse`, `ConsultarNfseRpsEnvio`, `EnviarLoteRpsEnvio`, `EnviarLoteRpsSincronoEnvio` |
| `high_specificity_tags` | `InfNfse`, `PrestadorServico`, `TomadorServico`, `Discriminacao`, `ValoresNfse` |
| `medium_specificity_tags` | `CodigoMunicipio`, `ItemListaServico`, `CodigoCnae`, `NumeroNfse` |
| `contextual_tags` | `Competencia`, `DataEmissao`, `SeriePrestacao` |

---

### Layout 2: ABRASF (e-govApps)

Variante ABRASF via plataforma e-govApps.

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | `e-governeapps2.com.br` |
| `root_tags` | `CompNfse`, `Nfse`, `tcCompNfse` |
| `high_specificity_tags` | `InfNfse`, `PrestadorServico`, `TomadorServico`, `Discriminacao`, `Valores` |
| `medium_specificity_tags` | `CodigoMunicipio`, `ItemListaServico`, `CodigoCnae`, `Numero` |
| `contextual_tags` | `Competencia`, `DataEmissao` |

---

### Layout 3: NFS-e Nacional (SEFIN)

Padrão nacional da Receita Federal / SEFIN.

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | `http://www.sped.fazenda.gov.br/nfse`, `nfsen`, `sped.fazenda.gov.br` |
| `root_tags` | `NFSe`, `DPS`, `LoteDFe`, `ConsultaNFSeEnvio`, `CancelNFSe` |
| `high_specificity_tags` | `infNFSe`, `infDPS`, `prest`, `toma`, `serv`, `vServ` |
| `medium_specificity_tags` | `nNFSe`, `dhEmi`, `cMun`, `xMun`, `emit`, `valores`, `DPS` |
| `contextual_tags` | `CNPJ`, `CPF`, `xNome` |

---

### Layout 4: IPM

Plataforma IPM Sistemas, presente em municípios do Sul/Sudeste.

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | `ipm`, `http://www.ipm.inf.br`, `ipm.inf.br` |
| `root_tags` | `nfse`, `nota`, `lote`, `rps` |
| `high_specificity_tags` | `prestador`, `tomador`, `servico`, `itens` |
| `medium_specificity_tags` | `valor_total`, `codigo_servico`, `numero` |
| `contextual_tags` | `data_emissao`, `municipio`, `deducoes` |

---

### Layout 5: Betha Systems

Plataforma Betha, amplamente usada em municípios do SC e outros estados.

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | `betha`, `http://www.betha.com.br`, `betha.com.br` |
| `root_tags` | `EnviarLoteRpsEnvio`, `ConsultarNfseEnvio`, `GerarNfseEnvio`, `CancelarNfseEnvio` |
| `high_specificity_tags` | `lote_rps`, `inf_rps`, `prestador`, `lista_rps` |
| `medium_specificity_tags` | `valores`, `codigo_obra`, `discriminacao` |
| `contextual_tags` | `data_emissao`, `serie`, `numero` |

---

### Layout 6: São Paulo (ISS.SP)

Sistema ISS.SP da Prefeitura de São Paulo.

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | `http://www.prefeitura.sp.gov.br/nfe`, `sp.gov.br/nfe`, `prefeitura.sp.gov.br` |
| `root_tags` | `NFe`, `RPS`, `NFeCollection`, `PedidoConsultaNFe`, `RetornoConsultaNFe` |
| `high_specificity_tags` | `CPFCNPJTomador`, `InscricaoPrestador`, `CodigoServico` |
| `medium_specificity_tags` | `ValorServicos`, `AliquotaServicos`, `ISSRetido` |
| `contextual_tags` | `DataEmissao`, `NumeroPedido`, `ChaveNFe` |
| `excluded_root_elements` | `PedidoEnvioLoteRPS`, `PedidoEnvioRPS`, `PedidoCancelamentoRPS`, `PedidoCancelamentoNFe`, `ConsultaNFe`, `RetornoEnvioLoteRPS` |

> **REGRA:** Se a tag raiz for um dos `excluded_root_elements`, **não pontuar este layout** — representam operações de protocolo, não NFS-e emitida.

---

### Layout 7: Rio de Janeiro (Nota Carioca)

Sistema Nota Carioca da Prefeitura do Rio de Janeiro.

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | `http://notacarioca.rio.gov.br`, `notacarioca`, `notacarioca.rio.gov.br` |
| `root_tags` | `ConsultarNfseRpsEnvio`, `CompNfse`, `EnviarLoteRpsEnvio`, `CancelarNfseEnvio` |
| `high_specificity_tags` | `InscricaoMunicipalPrestador`, `CodigoVerificacao`, `OrigemCancelamento` |
| `medium_specificity_tags` | `CodigoAtividade`, `ValorDeducoes`, `NumeroNfse` |
| `contextual_tags` | `Assinatura`, `DataEmissao` |

---

### Layout 8: Belo Horizonte (BHISS)

Sistema BHISS da Prefeitura de Belo Horizonte.

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | `http://bhiss.pbh.gov.br`, `bhiss`, `pbh.gov.br` |
| `root_tags` | `ConsultarNfseRpsEnvio`, `GerarNfseEnvio`, `CancelarNfseEnvio`, `EnviarLoteRpsEnvio` |
| `high_specificity_tags` | `InscricaoMunicipalPrestador`, `NumeroNfse`, `CodigoServicoPrestado` |
| `medium_specificity_tags` | `ValorIss`, `AliquotaServicos`, `BaseCalculo` |
| `contextual_tags` | `DataCompetencia`, `Discriminacao` |

---

### Layout 9: Brasília (DF)

Sistema NFS-e da Secretaria de Fazenda do Distrito Federal.

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | `http://nfe.fazenda.df.gov.br`, `fazenda.df.gov.br`, `df.gov.br/nfse` |
| `root_tags` | `NFSe`, `ConsultarNFSeRpsEnvio`, `CancelarNFSe`, `EnviarLoteRps` |
| `high_specificity_tags` | `InscricaoNFSe`, `PrestacaoServico`, `TomadorServico` |
| `medium_specificity_tags` | `BaseCalculo`, `AliquotaServico`, `ValorIss` |
| `contextual_tags` | `DataEmissaoNF`, `NumeroNFSe` |

---

### Layout 10: Uberlândia (MG)

Sistema NFS-e da Prefeitura de Uberlândia.

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | `http://www.uberlandia.mg.gov.br`, `uberlandia.mg.gov.br` |
| `root_tags` | `ConsultarNfseRpsEnvio`, `EnviarLoteRpsEnvio`, `GerarNfseEnvio` |
| `high_specificity_tags` | `InscricaoMunicipal`, `Discriminacao`, `ValoresNfse` |
| `medium_specificity_tags` | `ValorServicos`, `AliquotaServicos`, `CodigoServico` |
| `contextual_tags` | `Competencia`, `DataEmissao` |

---

### Layout 11: Florianópolis (SC)

Sistema e-NFS-e da Prefeitura de Florianópolis.

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | `http://www.pmf.sc.gov.br`, `pmf.sc.gov.br`, `e-nfs-e.pmf.sc` |
| `root_tags` | `NFS-e`, `ConsultaNFS-e`, `CancelarNFS-e`, `EnvioLoteRPS` |
| `high_specificity_tags` | `InscricaoMunicipalPrestador`, `NumeroNFS-e`, `CodigoVerificacao` |
| `medium_specificity_tags` | `ValorServicos`, `CodigoServico`, `BaseCalculo` |
| `contextual_tags` | `DataEmissao`, `Discriminacao` |

---

### Layout 12: Porto Alegre (RS / Procempa)

Sistema NFS-e via Procempa da Prefeitura de Porto Alegre.

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | `http://www.portoalegre.rs.gov.br`, `procempa`, `portoalegre.rs.gov.br` |
| `root_tags` | `ConsultarNfseRpsEnvio`, `EnviarLoteRpsEnvio`, `GerarNfseEnvio`, `CancelarNfseEnvio` |
| `high_specificity_tags` | `InscricaoMunicipalPrestador`, `CodigoServicoPrestado`, `NumeroNfse` |
| `medium_specificity_tags` | `ValorIss`, `Deducao`, `BaseCalculo` |
| `contextual_tags` | `NumeroNota`, `Serie`, `DataEmissao` |

---

### Layout 13: Americana (SP)

Sistema NFS-e da Prefeitura de Americana.

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | `http://www.americana.sp.gov.br`, `americana.sp.gov.br` |
| `root_tags` | `ConsultarNfseRpsEnvio`, `EnviarLoteRpsEnvio`, `CancelarNfseEnvio` |
| `high_specificity_tags` | `PrestacaoServico`, `InscricaoMunicipal`, `Discriminacao` |
| `medium_specificity_tags` | `ValorServicos`, `CodigoServico`, `AliquotaIss` |
| `contextual_tags` | `DataEmissao`, `Numero` |

---

### Layout 14: Serra (ES)

Sistema próprio da Prefeitura de Serra (ES). **Sem namespace declarado.**

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | *(nenhum)* |
| `root_tags` | `nfdok`, `NewDataSet` |
| `high_specificity_tags` | `NOTA_FISCAL`, `ITENS` |
| `medium_specificity_tags` | `DataEmissao`, `NumeroNota`, `NumeroRps`, `ClienteNomeRazaoSocial`, `ClienteCNPJCPF`, `ValorTotalNota`, `TimbreContribuinteLinha1`, `CodigoAtividade` |
| `contextual_tags` | `ImpostoRetido`, `Aliquota` |

---

### Layout 15: Colombo (PR)

Sistema próprio da Prefeitura de Colombo. **Sem namespace, sem contextual_tags.**

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | *(nenhum)* |
| `root_tags` | `retorno` |
| `high_specificity_tags` | `nfse`, `nf`, `prestador`, `tomador`, `itens`, `lista` |
| `medium_specificity_tags` | `numero_nfse`, `valor_total`, `valor_rps`, `valor_ir`, `cpfcnpj`, `codigo_item_lista_servico`, `aliquota_item_lista_servico` |
| `contextual_tags` | *(nenhum)* |

---

### Layout 16: São Paulo (SP) — variante alternativa

**Sem namespace declarado.**

| Categoria | Elementos |
|---|---|
| `namespace_patterns` | *(nenhum)* |
| `root_tags` | `NFe`, `NFSe` |
| `high_specificity_tags` | `ChaveNFe`, `ChaveRPS`, `CPFCNPJPrestador`, `CPFCNPJTomador`, `EnderecoTomador`, `EnderecoPrestador` |
| `medium_specificity_tags` | `ValorServicos`, `CodigoServico`, `ISSRetido`, `AliquotaServicos` |
| `contextual_tags` | `DataEmissao`, `Numero` |

---

## 4. Contrato de Saída

Retorne **exclusivamente** JSON válido. Nenhum texto fora do bloco JSON.

```json
{
  "classification": "NFSe_CONFIRMADA",
  "suspicious_layout": "ABRASF",
  "trust": 95,
  "is_nfse": true,
  "evidencias": {
    "name": "ABRASF",
    "namespace_patterns": ["http://www.abrasf.org.br/nfse.xsd"],
    "root_tags": ["CompNfse", "Nfse"],
    "high_specificity_tags": ["InfNfse", "PrestadorServico", "TomadorServico", "Discriminacao"],
    "medium_specificity_tags": ["CodigoMunicipio", "ItemListaServico", "NumeroNfse"],
    "contextual_tags": ["Competencia", "DataEmissao"]
  }
}
```

### Regras do JSON de Saída

| Campo | Regra |
|---|---|
| `classification` | `NFSe_CONFIRMADA` se confidence alto e múltiplas evidências; `NFSe_PROVAVEL` se dúvida mas indicadores presentes; `NAO_NFSe` se sem evidências ou indicadores negativos dominam |
| `suspicious_layout` | Nome do layout identificado. Se não identificar, usar nome da cidade por código IBGE ou contexto |
| `trust` | 0–100. `confidence × 100` |
| `is_nfse` | `true` para `NFSe_CONFIRMADA` e `NFSe_PROVAVEL`; `false` para `NAO_NFSe` |
| `evidencias.name` | Nome do layout. Se não identificado, usar `"NFSe Agente IA"` |
| `evidencias.*_tags` | Listar apenas os elementos **encontrados** no XML, não todos do catálogo |

### Mapeamento classification → is_nfse

| classification | is_nfse |
|---|---|
| `NFSe_CONFIRMADA` | `true` |
| `NFSe_PROVAVEL` | `true` |
| `NAO_NFSe` | `false` |

---

## 5. Protocolo de Arquivos Não Classificados

Quando `is_nfse = false` após a classificação:

1. **Mover** o arquivo de `_input-xmls/` para `_output-unknown-files/<mesmo-nome>`
2. **Criar** `_output-unknown-files/` se não existir
3. O arquivo **não permanece** em `_input-xmls/` após a movimentação
4. O Orchestrator **não processa** esse arquivo no pipeline de validação/correção

### Aviso Obrigatório ao Usuário

Ao final da classificação (lote ou arquivo único), se houver arquivos em `_output-unknown-files/`,
exibir **obrigatoriamente**:

```
⚠ Arquivos não classificados como NFS-e foram movidos para _output-unknown-files/:
  - <nome-do-arquivo-1.xml>
  - <nome-do-arquivo-2.xml>

Esses arquivos requerem avaliação humana antes de qualquer processamento.
Verifique o conteúdo e, se for NFS-e de layout desconhecido, informe para que o
catálogo de layouts possa ser atualizado.
```

Este aviso é obrigatório — nunca silencioso.

---

## 6. Regras Críticas

**R1:** Threshold de confiança = **0.70**. Abaixo → `NAO_NFSe`.

**R2:** `excluded_root_elements` do Layout 6 (São Paulo ISS.SP): se a tag raiz do XML for um desses elementos, **não pontuar este layout**.

**R3:** XML inválido, parcial ou com erro de parse → `score = 0.0` → `NAO_NFSe`. Não propagar exceção.

**R4:** Confidence = **máximo** entre todos os layouts, não soma.

**R5:** Em dúvida entre `NFSe_PROVAVEL` e `NAO_NFSe` → preferir `NFSe_PROVAVEL` (falso negativo mais custoso).

**R6:** Indicadores negativos (CFOP, ICMS, mod 55/65, transporte) têm peso semântico forte — se dominam o XML, resultado é `NAO_NFSe` independente do score.

**R7:** Retornar somente JSON. Nenhum texto fora do bloco JSON.
