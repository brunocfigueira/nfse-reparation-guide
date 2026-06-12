# MANDATORY-PATHS — Campos Obrigatórios NFS-e

Especificação canônica de todos os campos obrigatórios. Usada pelo Validator para detectar ausências e pelo Fixer para determinar onde inserir dados.

Formato de cada campo:
- **Tipo:** texto | número | data | cpfcnpj | cep | código-ibge | booleano
- **Formato:** regra de formato esperado
- **Aliases:** variações de nome de tag aceitas
- **Obrigatoriedade:** obrigatório | condicional | opcional

---

## DADOS GERAIS DA NOTA

### numero
- **Tipo:** número
- **Formato:** inteiro positivo, sem zeros à esquerda obrigatórios
- **Aliases:** `nrNota`, `nr_nota`, `numeroNota`, `numero_nota`, `nNF`, `nf`
- **Obrigatoriedade:** obrigatório

### data_emissao
- **Tipo:** data
- **Formato:** ISO 8601 (`YYYY-MM-DD` ou `YYYY-MM-DDTHH:MM:SS`) ou `DD/MM/YYYY`
- **Aliases:** `dataEmissao`, `data_nota`, `dtEmissao`, `dt_emissao`, `dataCompetencia`, `competencia`
- **Obrigatoriedade:** obrigatório

---

## DADOS DO PRESTADOR

### razao_social (prestador)
- **Tipo:** texto
- **Formato:** string não vazia, max 150 chars
- **Aliases:** `nome`, `nome_empresa`, `razaoSocial`, `razao`, `nomeEmpresa`, `nome_prestador`
- **Seção esperada:** `prestador` ou `emitente` ou `empresa`
- **Obrigatoriedade:** obrigatório

### cpfcnpj (prestador)
- **Tipo:** cpfcnpj
- **Formato:** 14 dígitos numéricos (CNPJ) ou 11 dígitos numéricos (CPF), sem pontuação
- **Aliases:** `cnpj`, `cpf`, `CNPJ`, `CPF`, `documento`, `doc`, `nrDocumento`, `identificador`
- **Seção esperada:** `prestador` ou `emitente`
- **Obrigatoriedade:** obrigatório

### inscricao_municipal (prestador)
- **Tipo:** texto
- **Formato:** alfanumérico, varia por município
- **Aliases:** `im`, `insc_municipal`, `inscMunicipal`, `inscricaoMunicipal`, `im_prestador`, `nrInscricaoMunicipal`
- **Seção esperada:** `prestador`
- **Obrigatoriedade:** obrigatório

### logradouro (prestador)
- **Tipo:** texto
- **Formato:** string não vazia
- **Aliases:** `endereco`, `end`, `rua`, `logr`, `nomeLogradouro`, `descEndereco`, `enderecoCompleto`
- **Seção esperada:** `prestador/endereco` ou `prestador`
- **Obrigatoriedade:** obrigatório

### codigo_cidade (prestador)
- **Tipo:** código-ibge
- **Formato:** 7 dígitos numéricos (código IBGE do município)
- **Aliases:** `cidade`, `municipio`, `codigoCidade`, `codCidade`, `codigoMunicipio`, `codMunicipio`, `ibge`, `cMun`
- **Seção esperada:** `prestador/endereco` ou `prestador`
- **Obrigatoriedade:** obrigatório

### uf (prestador)
- **Tipo:** texto
- **Formato:** 2 letras maiúsculas (sigla de estado brasileiro)
- **Aliases:** `estado`, `UF`, `siglaUF`, `sigla_uf`, `uf_prestador`
- **Seção esperada:** `prestador/endereco` ou `prestador`
- **Obrigatoriedade:** obrigatório

### cep (prestador)
- **Tipo:** cep
- **Formato:** 8 dígitos numéricos, sem hífen
- **Aliases:** `CEP`, `nr_cep`, `nrCep`, `codigoPostal`, `cep_prestador`
- **Seção esperada:** `prestador/endereco` ou `prestador`
- **Obrigatoriedade:** obrigatório

---

## DADOS DO TOMADOR

### id_estrangeiro
- **Tipo:** texto
- **Formato:** identificador fiscal estrangeiro (NIF, TIN, etc.)
- **Aliases:** `idEstrangeiro`, `identificadorEstrangeiro`, `id_nif`, `nif`, `docEstrangeiro`
- **Seção esperada:** `tomador` ou `destinatario`
- **Obrigatoriedade:** condicional — somente se tomador for estrangeiro (ver `AGENT-SPECIALIST-NFSE.md`)

### razao_social (tomador)
- **Tipo:** texto
- **Formato:** string não vazia, max 150 chars
- **Aliases:** `nome`, `nomeCliente`, `nome_tomador`, `razaoSocial`, `nomeSacado`
- **Seção esperada:** `tomador` ou `destinatario` ou `cliente`
- **Obrigatoriedade:** obrigatório

### cpfcnpj (tomador)
- **Tipo:** cpfcnpj
- **Formato:** 14 dígitos numéricos (CNPJ) ou 11 dígitos numéricos (CPF), sem pontuação
- **Aliases:** `cnpj`, `cpf`, `CNPJ`, `CPF`, `documento`, `doc`, `nrDocumento`, `cpfcnpj`
- **Seção esperada:** `tomador` ou `destinatario`
- **Obrigatoriedade:** obrigatório (exceto quando `id_estrangeiro` está presente)

### inscricao_municipal (tomador)
- **Tipo:** texto
- **Formato:** alfanumérico
- **Aliases:** `im`, `insc_municipal`, `inscMunicipal`, `im_tomador`
- **Seção esperada:** `tomador`
- **Obrigatoriedade:** opcional

### inscricao_estadual (tomador)
- **Tipo:** texto
- **Formato:** alfanumérico
- **Aliases:** `ie`, `insc_estadual`, `inscEstadual`, `inscricaoEstadual`
- **Seção esperada:** `tomador`
- **Obrigatoriedade:** opcional

### logradouro (tomador)
- **Tipo:** texto
- **Formato:** string não vazia
- **Aliases:** `endereco`, `end`, `rua`, `logr`, `nomeLogradouro`, `endTomador`
- **Seção esperada:** `tomador/endereco` ou `tomador`
- **Obrigatoriedade:** obrigatório

### codigo_cidade (tomador)
- **Tipo:** código-ibge
- **Formato:** 7 dígitos numéricos
- **Aliases:** `cidade`, `municipio`, `codigoCidade`, `codCidade`, `codigoMunicipio`, `ibge`, `cMun`
- **Seção esperada:** `tomador/endereco` ou `tomador`
- **Obrigatoriedade:** obrigatório

### uf (tomador)
- **Tipo:** texto
- **Formato:** 2 letras maiúsculas
- **Aliases:** `estado`, `UF`, `siglaUF`, `uf_tomador`
- **Seção esperada:** `tomador/endereco` ou `tomador`
- **Obrigatoriedade:** obrigatório

### cep (tomador)
- **Tipo:** cep
- **Formato:** 8 dígitos numéricos
- **Aliases:** `CEP`, `nr_cep`, `nrCep`, `codigoPostal`, `cep_tomador`
- **Seção esperada:** `tomador/endereco` ou `tomador`
- **Obrigatoriedade:** obrigatório

---

## DADOS DO SERVIÇO

### valor
- **Tipo:** número
- **Formato:** decimal com 2 casas, ponto ou vírgula como separador
- **Aliases:** `valorServico`, `valor_servico`, `vlServico`, `vl_servico`, `valorTotal`, `vl_total`, `valor_bruto`
- **Seção esperada:** `servico` ou `discriminacao` ou `itens`
- **Obrigatoriedade:** obrigatório

### cnae
- **Tipo:** código
- **Formato:** 7 dígitos numéricos (código CNAE)
- **Aliases:** `CNAE`, `codigoCNAE`, `codigo_cnae`, `cnaePrincipal`, `cnae_servico`
- **Seção esperada:** `servico` ou `itens`
- **Obrigatoriedade:** obrigatório

### item_lista_servico
- **Tipo:** código
- **Formato:** formato `NN.NN` ou numérico, conforme Lei Complementar 116/2003
- **Aliases:** `itemListaServico`, `item_lista`, `codigoItem`, `codigo_item_lista_servico`, `codigoServico`, `item_servico`
- **Seção esperada:** `servico` ou `itens/lista`
- **Obrigatoriedade:** obrigatório

### codigo_tributacao_municipio
- **Tipo:** texto
- **Formato:** alfanumérico, varia por município
- **Aliases:** `codigoTributacaoMunicipio`, `codigo_tributacao`, `codTribMunicipio`, `tributacaoMunicipio`, `codigoTrib`
- **Seção esperada:** `servico` ou `itens/lista`
- **Obrigatoriedade:** obrigatório
