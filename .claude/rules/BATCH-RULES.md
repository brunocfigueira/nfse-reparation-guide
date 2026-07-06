# BATCH-RULES — Protocolo de Processamento em Lote

Regras para quando `_input-xmls/` contém múltiplos arquivos XML do mesmo modelo NFS-e.

---

## Quando Ativar Modo Lote

Ative modo lote automaticamente quando:
- Usuário solicitar "analise todos os XMLs em `_input-xmls/`"
- Usuário solicitar processamento sem especificar um arquivo
- `_input-xmls/` contiver 2 ou mais arquivos `.xml`

Para arquivo único explícito (ex: `_input-xmls/nota-001.xml`) → execute pipeline normal, não modo lote. A classificação ainda é obrigatória — executar como Passo 1 do ORCHESTRATOR antes do pipeline.

---

## Fase 1 — Classificação Universal ⚠ OBRIGATÓRIA

**Execute antes de qualquer outra fase, em todos os arquivos do lote.**

Para cada arquivo `.xml` em `_input-xmls/`, execute `SKILL-XML-CLASSIFIER.md` (TagScorerEngine).

### Triagem dos resultados

| Resultado | Ação |
|---|---|
| `is_nfse: true` | Arquivo entra no lote para processamento. |
| `is_nfse: false` | Mover imediatamente para `_output-unknown-files/` (criar diretório se não existir). Não processa. |

### Exibir ao usuário ao final da Fase 1

```
Classificação concluída:
✓ NFS-e confirmadas: X arquivos → prosseguem para processamento
✗ Não classificados como NFS-e: Y arquivos → movidos para _output-unknown-files/

[Se Y > 0, exibir aviso obrigatório conforme SKILL-XML-CLASSIFIER.md Seção 5]
```

Se após a Fase 1 nenhum arquivo restar (`is_nfse: true` = 0) → **encerrar**. Informar usuário. Não prosseguir.

---

## Fase 2 — Análise Amostral

### Seleção do arquivo amostral

Escolha o arquivo amostral com esta prioridade:
1. Menor arquivo em bytes (menor complexidade, menos ruído)
2. Em caso de empate → primeiro por ordem alfabética de nome

### Execução

Execute o pipeline completo (Passos 1–9 do ORCHESTRATOR) no arquivo amostral:
- Passo 1: classificação (já executado na Fase 1 — reutilizar resultado, não reexecutar)
- Passo 2: carregar memória
- Passo 3: pré-análise
- Passo 4: validação
- Passo 5 + 5.1 + 5.2: especialista + pesquisa web + interação com usuário
- Passo 6: correção
- Passo 7: gravação do arquivo amostral em `_output-xmls/`
- Passo 8: relatório do arquivo amostral
- Passo 9: atualizar memória

**Importante:** interagir com o usuário normalmente nesta fase. Todos os campos irresolvíveis devem ser resolvidos antes de prosseguir para o lote.

---

## Fase 3 — Geração do Script Python

Após análise amostral completa, gere um script Python parametrizado para aplicar as mesmas correções aos demais arquivos.

### Naming do script

```
.claude/scripts/fix_<modelo_snake_case>.py
```

Exemplos:
- Modelo "ISS Atende.Net" → `fix_iss_atende_net.py`
- Modelo "ABRASF v2" → `fix_abrasf_v2.py`
- Modelo "Governa e-NFS-e" → `fix_governa_enfse.py`

### Interface CLI obrigatória

```
python fix_<modelo>.py \
  --input  <diretório ou arquivo de entrada> \
  --output <diretório de saída> \
  [--dry-run]          # processa mas não grava; imprime o que seria feito
  [--report <arquivo>] # caminho do relatório JSON (padrão: report_<timestamp>.json)
  [--skip-existing]    # pula arquivos já presentes em --output
```

### Dependências

**Apenas stdlib Python.** Proibido usar `pip install`. Bibliotecas permitidas:
- `xml.etree.ElementTree` — manipulação XML
- `json` — serialização
- `re` — expressões regulares
- `argparse` — CLI
- `pathlib.Path` — manipulação de caminhos
- `shutil` — cópia de arquivos
- `sys`, `os` — utilitários

### Template obrigatório

```python
"""
fix_<modelo>.py — Corretor automático NFS-e modelo <NOME DO MODELO>
Gerado em: <DATA ISO>
Identificado por: <tag ou namespace que identifica o modelo>
Campos corrigidos neste script:
  - <campo_1> (<secao>): <descrição da fonte>
  - <campo_2> (<secao>): <descrição da fonte>
"""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path
from xml.etree import ElementTree as ET


# ---------------------------------------------------------------------------
# Correções — uma função por campo corrigido
# ---------------------------------------------------------------------------

def fix_campo_exemplo(tree: ET.ElementTree) -> dict | None:
    """
    Retorna dict com {campo, secao, valor, fonte, acao} se correção aplicada,
    ou None se o campo já estava presente e correto.
    """
    root = tree.getroot()
    # ... lógica de correção ...
    return None


# ---------------------------------------------------------------------------
# Injeção de comentários de proveniência (R1 — CORRECTION-RULES)
# ---------------------------------------------------------------------------

def inject_comments(xml_str: str, applied_corrections: list) -> str:
    """Appends <!-- CORRIGIDO: ... --> after each inserted field's closing tag."""
    for corr in applied_corrections:
        if corr.get("acao") != "INSERIDO":
            continue
        tag = corr.get("campo")
        fonte = corr.get("fonte", "")
        if not tag or not fonte:
            continue
        if fonte == "usuario":
            comment = "<!-- CORRIGIDO: valor fornecido pelo usuário -->"
        else:
            comment = f"<!-- CORRIGIDO: valor obtido de {fonte} -->"
        # count=1: anota só a primeira ocorrência (a que foi inserida)
        # lookahead (?!<!--): evita duplicar se reprocessado
        pattern = rf"(</{re.escape(tag)}>)(?!<!--)"
        xml_str = re.sub(pattern, rf"\1{comment}", xml_str, count=1)
    return xml_str


# ---------------------------------------------------------------------------
# Pipeline por arquivo
# ---------------------------------------------------------------------------

def process_file(input_path: Path, output_path: Path, dry_run: bool) -> dict:
    """Processa um arquivo XML. Retorna relatório do arquivo."""
    report = {
        "arquivo": str(input_path),
        "output": str(output_path),
        "status": "ok",
        "applied_corrections": [],
        "review_needed": [],
        "unresolved": [],
        "errors": []
    }

    try:
        content = input_path.read_bytes()

        # Remove BOM se presente
        bom_removed = False
        if content.startswith(b'\xef\xbb\xbf'):
            content = content[3:]
            bom_removed = True
            report["applied_corrections"].append({
                "tipo": "TECNICO", "acao": "BOM_REMOVED"
            })

        tree = ET.ElementTree(ET.fromstring(content.decode("utf-8")))

        # Aplicar correções
        for fix_fn in [fix_campo_exemplo]:  # liste todas as funções de correção
            result = fix_fn(tree)
            if result:
                report["applied_corrections"].append(result)

        if not dry_run:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            xml_str = ET.tostring(tree.getroot(), encoding="unicode")
            xml_str = inject_comments(xml_str, report["applied_corrections"])
            output_path.write_text(
                '<?xml version="1.0" encoding="utf-8"?>' + xml_str,
                encoding="utf-8",
            )

    except Exception as exc:
        report["status"] = "error"
        report["errors"].append(str(exc))

    return report


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Corretor em lote NFS-e — modelo <NOME>"
    )
    parser.add_argument("--input", required=True, help="Diretório ou arquivo de entrada")
    parser.add_argument("--output", required=True, help="Diretório de saída")
    parser.add_argument("--dry-run", action="store_true", help="Não grava arquivos")
    parser.add_argument("--report", default=None, help="Caminho do relatório JSON")
    parser.add_argument("--skip-existing", action="store_true")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    files = [input_path] if input_path.is_file() else sorted(input_path.glob("*.xml"))
    if not files:
        print(f"Nenhum XML encontrado em {input_path}", file=sys.stderr)
        sys.exit(1)

    reports = []
    for f in files:
        out_file = output_path / f.name
        if args.skip_existing and out_file.exists():
            continue
        r = process_file(f, out_file, args.dry_run)
        reports.append(r)
        status = r["status"]
        n_fix = len(r["applied_corrections"])
        n_unres = len(r["unresolved"])
        print(f"[{status}] {f.name} | correções={n_fix} | irresolvíveis={n_unres}")

    summary = {
        "total": len(reports),
        "ok": sum(1 for r in reports if r["status"] == "ok"),
        "error": sum(1 for r in reports if r["status"] == "error"),
        "files": reports
    }

    report_path = args.report or f"report_{output_path.stem}.json"
    Path(report_path).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRelatório gravado em: {report_path}")


if __name__ == "__main__":
    main()
```

---

## Fase 4 — Aprovação do Plano

Antes de executar o script no lote, apresente ao usuário:

```
Análise amostral concluída: <arquivo_amostral>

Correções identificadas que serão aplicadas ao lote:
- [campo] em [seção]: <descrição da correção e fonte>
- [campo] em [seção]: <descrição da correção e fonte>

Campos que NÃO serão corrigidos automaticamente (irresolvíveis):
- [campo]: <motivo>

Arquivos que serão processados (<N> total):
- <lista dos arquivos em _input-xmls/>

Script gerado: .claude/scripts/fix_<modelo>.py

Confirma o processamento em lote?
```

Aguarde confirmação explícita antes de executar.

---

## Fase 5 — Execução em Lote

Após aprovação:

1. Execute o script com:
   ```
   python .claude/scripts/fix_<modelo>.py \
     --input _input-xmls/ \
     --output _output-xmls/ \
     --report _output-xmls/relatorio-lote.json
   ```

2. O arquivo amostral já foi processado na Fase 2 — o script deve pular arquivos já presentes em `_output-xmls/` (`--skip-existing`) para não reprocessar.

3. Monitore a saída do script. Se ocorrer erro em algum arquivo → reporte ao usuário e continue os demais.

---

## Fase 6 — Relatório Consolidado

Após execução, apresente:

```
Processamento em lote concluído.

Total de arquivos: N
✓ Corrigidos com sucesso: X
⚠ Correções parciais (review_needed): Y
✗ Irresolvíveis (dados ausentes): Z
✗ Erros de processamento: W

Arquivos com itens para revisão humana:
- [arquivo]: [campos em review_needed]

Arquivos com dados irresolvíveis:
- [arquivo]: [campos unresolved]

Relatório completo: _output-xmls/relatorio-lote.json
```

---

## Regras Gerais

- O arquivo amostral é processado pelo pipeline LLM completo (com pesquisa web e interação com usuário)
- Os demais arquivos são processados pelo script Python (sem pesquisa web — usa os dados já resolvidos)
- Se um arquivo do lote tiver uma estrutura diferente do amostral → o script registra `status: "error"` e o Orchestrator deve processar esse arquivo individualmente pelo pipeline LLM
- Scripts gerados ficam em `.claude/scripts/` e podem ser reutilizados para lotes futuros do mesmo modelo
- Nunca delete ou sobrescreva arquivos em `_input-xmls/`
