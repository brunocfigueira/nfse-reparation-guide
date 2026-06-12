# .claude/scripts — Scripts Python de Correção em Lote

Scripts gerados automaticamente pelo sistema NFS-e Reparation Guide para processamento em lote.  
Cada script aplica correções parametrizadas a todos os XMLs de um mesmo modelo de prefeitura.

---

## Como são gerados

O ORCHESTRATOR gera um script neste diretório após a análise amostral de um lote.  
Consulte `BATCH-RULES.md` para o protocolo completo.

---

## Convenções de Naming

```
fix_<modelo_snake_case>.py
```

| Modelo | Nome do script |
|---|---|
| ISS Atende.Net | `fix_iss_atende_net.py` |
| ABRASF v1 / v2 | `fix_abrasf_v2.py` |
| Governa / e-NFS-e Nacional | `fix_governa_enfse.py` |
| ISS Net / Betha | `fix_iss_net_betha.py` |

---

## Interface CLI padrão

Todo script neste diretório aceita os mesmos argumentos:

```
python fix_<modelo>.py \
  --input  <diretório _input-xmls/ ou arquivo .xml específico>  [obrigatório]
  --output <diretório _output-xmls/>                            [obrigatório]
  --dry-run                                                     [opcional] imprime correções sem gravar
  --report <caminho do .json>                                   [opcional] padrão: report_<modelo>.json
  --skip-existing                                               [opcional] pula arquivos já em --output
```

### Exemplo de uso

```bash
# Dry run — ver o que seria feito sem gravar nada
python .claude/scripts/fix_iss_atende_net.py \
  --input _input-xmls/ \
  --output _output-xmls/ \
  --dry-run

# Execução real
python .claude/scripts/fix_iss_atende_net.py \
  --input _input-xmls/ \
  --output _output-xmls/ \
  --report _output-xmls/relatorio-lote.json
```

---

## Dependências

**Apenas stdlib Python 3.8+.** Nenhum `pip install` necessário.

Bibliotecas utilizadas:
- `xml.etree.ElementTree` — leitura e escrita de XML
- `json` — geração do relatório
- `re` — expressões regulares para busca em texto
- `argparse` — interface CLI
- `pathlib.Path` — manipulação de caminhos
- `shutil` — operações de arquivo
- `sys`, `os` — utilitários

---

## Saída — Relatório JSON

Cada execução gera um relatório com a estrutura:

```json
{
  "total": 5,
  "ok": 4,
  "error": 1,
  "files": [
    {
      "arquivo": "_input-xmls/nota-001.xml",
      "output": "_output-xmls/nota-001.xml",
      "status": "ok",
      "applied_corrections": [
        { "tipo": "TECNICO", "acao": "BOM_REMOVED" },
        { "tipo": "NEGOCIO", "acao": "CAMPO_INSERIDO", "campo": "cpfcnpj", "secao": "prestador", "valor": "...", "fonte": "..." }
      ],
      "review_needed": [],
      "unresolved": [],
      "errors": []
    }
  ]
}
```

---

## Limitações dos Scripts

Os scripts aplicam apenas correções determinadas durante a análise amostral LLM:
- **Não fazem pesquisa web** — campos que precisam de dados externos não são corrigidos no lote
- **Não interagem com o usuário** — campos irresolvíveis na análise amostral permanecem irresolvíveis no lote
- **Assumem estrutura idêntica ao amostral** — se um arquivo do lote tiver estrutura diferente, o script registra `status: "error"` e o arquivo deve ser processado individualmente pelo pipeline LLM

Para arquivos com erros ou estrutura divergente, execute manualmente:
```
Analise este XML: _input-xmls/<arquivo-com-erro>.xml
```
