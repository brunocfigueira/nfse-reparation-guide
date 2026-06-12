"""
fix_iss_atende_net.py — Corretor automático NFS-e modelo ISS Atende.Net
Gerado em: 2026-06-11
Identificado por: <retorno><nfse><nf><numero_nfse> + <prestador> flat + <itens><lista>
Campos corrigidos neste script:
  - razao_social (prestador): ReceitaWS CNPJ 79634960000163
  - logradouro (prestador): ReceitaWS CNPJ 79634960000163
  - uf (prestador): ReceitaWS CNPJ 79634960000163
  - cep (prestador): ReceitaWS CNPJ 79634960000163
  - cnae (servico): ReceitaWS CNPJ 79634960000163
  - codigo_tributacao_municipio (servico): fornecido pelo usuário
Campos NÃO corrigidos (unresolved/INCOMPLETE — R2+R12):
  - codigo_cidade (prestador): <cidade>7513</cidade> já presente, 4 dígitos truncados
  - codigo_cidade (tomador): <cidade>XXXX</cidade> já presente, 4 dígitos truncados
"""

import argparse
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET


# ---------------------------------------------------------------------------
# Dados do prestador resolvidos via ReceitaWS (cache imutável neste script)
# CNPJ 79634960000163 — EMPLOYER ORGANIZACAO DE RECURSOS HUMANOS S.A.
# ---------------------------------------------------------------------------

PRESTADOR_CNPJ = "79634960000163"

PRESTADOR_CACHE = {
    "razao_social": {
        "valor": "EMPLOYER ORGANIZACAO DE RECURSOS HUMANOS S.A.",
        "fonte": "https://receitaws.com.br/v1/cnpj/79634960000163",
        "tag": "razao_social",
    },
    "logradouro": {
        "valor": "R ANTONIO CHEMIN",
        "fonte": "https://receitaws.com.br/v1/cnpj/79634960000163",
        "tag": "logradouro",
    },
    "uf": {
        "valor": "PR",
        "fonte": "https://receitaws.com.br/v1/cnpj/79634960000163",
        "tag": "uf",
    },
    "cep": {
        "valor": "83403515",
        "fonte": "https://receitaws.com.br/v1/cnpj/79634960000163",
        "tag": "cep",
    },
}

SERVICO_CACHE = {
    "cnae": {
        "valor": "7830200",
        "fonte": "https://receitaws.com.br/v1/cnpj/79634960000163",
        "tag": "cnae",
    },
    "codigo_tributacao_municipio": {
        "valor": "1705",
        "fonte": "usuario",
        "tag": "codigo_tributacao_municipio",
    },
}


# ---------------------------------------------------------------------------
# Funções de correção — uma por campo
# ---------------------------------------------------------------------------

def fix_prestador_field(root: ET.Element, campo: str) -> dict | None:
    """Insere campo ausente em <prestador>. Retorna relatório ou None se já presente."""
    prestador = root.find(".//prestador")
    if prestador is None:
        return None

    cfg = PRESTADOR_CACHE[campo]

    # Verificar CNPJ do prestador — só aplica se for o CNPJ esperado
    cnpj_el = prestador.find("cpfcnpj")
    if cnpj_el is None or cnpj_el.text != PRESTADOR_CNPJ:
        return None

    existing = prestador.find(cfg["tag"])
    if existing is not None:
        return None  # já presente — não tocar (R2)

    el = ET.Element(cfg["tag"])
    el.text = cfg["valor"]
    prestador.append(el)

    return {
        "campo": campo,
        "secao": "prestador",
        "valor": cfg["valor"],
        "fonte": cfg["fonte"],
        "acao": "INSERIDO",
        "confianca": "high",
    }


def fix_servico_field(root: ET.Element, campo: str) -> dict | None:
    """Insere campo ausente em <itens><lista>. Retorna relatório ou None se já presente."""
    lista = root.find(".//itens/lista")
    if lista is None:
        return None

    cfg = SERVICO_CACHE[campo]

    existing = lista.find(cfg["tag"])
    if existing is not None:
        return None  # já presente — não tocar (R2)

    el = ET.Element(cfg["tag"])
    el.text = cfg["valor"]
    lista.append(el)

    return {
        "campo": campo,
        "secao": "servico",
        "valor": cfg["valor"],
        "fonte": cfg["fonte"],
        "acao": "INSERIDO",
        "confianca": "high",
    }


def check_cidade_incompleta(root: ET.Element) -> list:
    """Detecta <cidade> com menos de 7 dígitos → review_needed."""
    items = []
    for secao_tag, secao_nome in [("prestador", "prestador"), ("tomador", "tomador")]:
        secao = root.find(f".//{secao_tag}")
        if secao is None:
            continue
        cidade = secao.find("cidade")
        if cidade is not None and cidade.text and len(cidade.text.strip()) < 7:
            items.append({
                "campo": "codigo_cidade",
                "secao": secao_nome,
                "valor_atual": cidade.text.strip(),
                "motivo": "codigo_cidade incompleto: apenas "
                          f"{len(cidade.text.strip())} dígitos (IBGE requer 7). "
                          "Não corrigido — R2+R12.",
            })
    return items


def check_encoding_quebrado(root: ET.Element) -> list:
    """Detecta campos com encoding quebrado (ï¿½) → review_needed."""
    items = []
    broken = "ï¿½"
    for tag in ["observacao", "descritivo"]:
        for el in root.iter(tag):
            if el.text and broken in el.text:
                items.append({
                    "campo": tag,
                    "motivo": "Encoding quebrado (UTF-8 mal interpretado como Latin-1). "
                              "Artefato de origem — não corrigido.",
                })
    return items


# ---------------------------------------------------------------------------
# Injeção de comentários de proveniência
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
    report = {
        "arquivo": str(input_path),
        "output": str(output_path),
        "status": "ok",
        "applied_corrections": [],
        "review_needed": [],
        "unresolved": [],
        "errors": [],
    }

    try:
        content = input_path.read_bytes()

        bom_removed = False
        if content.startswith(b"\xef\xbb\xbf"):
            content = content[3:]
            bom_removed = True
            report["applied_corrections"].append({
                "campo": "BOM",
                "secao": "tecnico",
                "acao": "BOM_REMOVED",
                "tipo": "TECNICO",
            })

        root = ET.fromstring(content.decode("utf-8"))

        # Campos do prestador
        for campo in PRESTADOR_CACHE:
            result = fix_prestador_field(root, campo)
            if result:
                report["applied_corrections"].append(result)

        # Campos do serviço
        for campo in SERVICO_CACHE:
            result = fix_servico_field(root, campo)
            if result:
                report["applied_corrections"].append(result)

        # Unresolved: codigo_cidade incompleto
        report["unresolved"].extend(check_cidade_incompleta(root))

        # Review needed: encoding quebrado
        report["review_needed"].extend(check_encoding_quebrado(root))

        if not dry_run:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            xml_str = ET.tostring(root, encoding="unicode")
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
        description="Corretor em lote NFS-e — modelo ISS Atende.Net"
    )
    parser.add_argument("--input", required=True, help="Diretório ou arquivo de entrada")
    parser.add_argument("--output", required=True, help="Diretório de saída")
    parser.add_argument("--dry-run", action="store_true", help="Não grava arquivos")
    parser.add_argument("--report", default=None, help="Caminho do relatório JSON")
    parser.add_argument("--skip-existing", action="store_true")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    files = (
        [input_path]
        if input_path.is_file()
        else sorted(input_path.glob("*.xml"))
    )
    if not files:
        print(f"Nenhum XML encontrado em {input_path}", file=sys.stderr)
        sys.exit(1)

    reports = []
    for f in files:
        out_file = output_path / f.name
        if args.skip_existing and out_file.exists():
            print(f"[SKIP] {f.name}")
            continue
        r = process_file(f, out_file, args.dry_run)
        reports.append(r)
        status = r["status"]
        n_fix = len(r["applied_corrections"])
        n_rv = len(r["review_needed"])
        n_unres = len(r["unresolved"])
        print(
            f"[{status}] {f.name} | correções={n_fix} | "
            f"review={n_rv} | irresolvíveis={n_unres}"
        )

    summary = {
        "total": len(reports),
        "ok": sum(1 for r in reports if r["status"] == "ok"),
        "error": sum(1 for r in reports if r["status"] == "error"),
        "files": reports,
    }

    report_path = args.report or f"report_{output_path.stem}.json"
    Path(report_path).write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nRelatório gravado em: {report_path}")


if __name__ == "__main__":
    main()
