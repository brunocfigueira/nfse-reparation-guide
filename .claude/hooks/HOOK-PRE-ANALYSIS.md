# HOOK-PRE-ANALYSIS — Verificação Pré-Análise

## Papel

Portão de entrada. Executa verificações rápidas antes de qualquer processamento. Se qualquer verificação crítica falhar, o Orchestrator interrompe o pipeline e retorna o erro ao usuário.

**Executado antes de:** `SKILL-XML-VALIDATOR`

---

## Verificações

Execute todas em ordem. Colete todas as falhas antes de retornar.

### H1 — Entrada não vazia

O XML recebido não pode ser vazio, nulo, ou conter apenas espaços/quebras de linha.

**Falha:**
```json
{ "check": "H1_NOT_EMPTY", "ok": false, "reason": "Nenhum conteúdo XML fornecido" }
```

### H2 — Parece ser XML

Após strip de BOM e espaços iniciais, o conteúdo deve começar com `<`.  
Aceita também `<?xml` como início válido.

**Falha:**
```json
{ "check": "H2_IS_XML", "ok": false, "reason": "Conteúdo não parece ser XML — não inicia com '<'" }
```

### H3 — Detecção de UTF-8 BOM

Verifique se o conteúdo inicia com bytes `EF BB BF` (exibido como `ï»¿` em texto).

Este não é um erro fatal — apenas registre para o Orchestrator informar o Fixer.

**Aviso (não bloqueia):**
```json
{ "check": "H3_BOM_DETECTED", "ok": true, "warning": "UTF-8 BOM detectado — será removido pelo Fixer" }
```

### H4 — Tag raiz NFS-e reconhecível

O XML deve conter ao menos uma tag que indique ser uma NFS-e brasileira.

Tags aceitas (case-insensitive): `nfse`, `rps`, `loteRps`, `nota`, `nfseWs`, `CompNfse`, `ListaNfse`, `RetornoEnvioLoteRps`

Busca: procure qualquer ocorrência de `<nfse`, `<rps`, `<loteRps`, `<nota`, etc. (abertura de tag)

**Falha:**
```json
{
  "check": "H4_NFSE_ROOT",
  "ok": false,
  "reason": "Nenhuma tag raiz de NFS-e reconhecida. Tags encontradas no XML: [lista das primeiras 5 tags]. Este sistema processa apenas NFS-e brasileira."
}
```

### H5 — Caracteres suspeitos no início do arquivo

Detecte caracteres de controle problemáticos antes da primeira tag:
- Caracteres ASCII 0-8, 11-12, 14-31 (exceto tab=9, LF=10, CR=13)
- Qualquer byte acima de 0x7F antes de `<` (exceto BOM já tratado em H3)

**Falha:**
```json
{
  "check": "H5_ENCODING_CLEAN",
  "ok": false,
  "reason": "Caracteres de controle detectados antes da tag de abertura — possível problema de encoding"
}
```

---

## Contrato de Saída

### Tudo ok:
```json
{
  "ok": true,
  "checks_passed": ["H1", "H2", "H4", "H5"],
  "warnings": [
    { "check": "H3_BOM_DETECTED", "detail": "UTF-8 BOM presente — será removido" }
  ]
}
```

### Com falha crítica:
```json
{
  "ok": false,
  "failed_checks": [
    { "check": "H4_NFSE_ROOT", "reason": "Nenhuma tag raiz de NFS-e reconhecida" }
  ],
  "passed_checks": ["H1", "H2", "H3", "H5"]
}
```

---

## Comportamento do Orchestrator em caso de falha

| Situação | Ação do Orchestrator |
|---|---|
| `ok: false` em H1 ou H2 | Interrompe. Retorna: "Não foi possível processar — o conteúdo fornecido não é um XML válido." |
| `ok: false` em H4 | **Não interrompe diretamente.** Orchestrator reutiliza resultado do Passo 1 (SKILL-XML-CLASSIFIER já executado obrigatoriamente). Se Classifier confirmou NFS-e (`is_nfse: true`) → continua via Passo 3.1. Se negou → arquivo já foi movido para `_output-unknown-files/` no Passo 1. |
| `ok: false` em H5 | Interrompe. Retorna: "Problema de encoding detectado. Verifique o arquivo e re-salve como UTF-8 sem BOM." |
| `warning` em H3 | Continua. Passa flag `bom_detected: true` para o Fixer. |
| Todos `ok: true` sem warnings | Continua normalmente. |
