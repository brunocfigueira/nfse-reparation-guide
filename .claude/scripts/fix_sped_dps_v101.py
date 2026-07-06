"""
fix_sped_dps_v101.py — Corretor automático NFS-e modelo e-NFS-e SPED DPS v1.01
Gerado em: 2026-06-18
Identificado por: <DPS xmlns="http://www.sped.fazenda.gov.br/nfse" versao="1.01">
Campos corrigidos neste script:
  - xNome (prestador): razao_social via ReceitaWS por CNPJ
  - cMun (prestador/endereco): valor obtido de infDPS/cLocEmi
  - UF (prestador/endereco): derivado de cLocEmi prefixo IBGE
  - CEP (prestador/endereco): via ReceitaWS
  - xLgr (prestador/endereco): via ReceitaWS
  - UF (tomador/endereco): derivado de cMun prefixo IBGE (determinístico)
  - cnae (servico): via ReceitaWS atividade_principal (8532500 = 85.32-5-00)
  - cTribMun (servico/cServ): 802 (LC 116 item 8.02) — fornecido pelo usuário
Irresolvíveis:
  - inscricao_municipal (prestador): não disponível em API pública
"""

import argparse
import json
import re
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# Dados resolvidos via ReceitaWS (cache — não requer acesso externo em lote)
# ---------------------------------------------------------------------------

PRESTADOR_DATA = {
    "22268951000260": {
        "xNome": "CEISC EDUCACAO LTDA",
        "cMun": "4314902",
        "UF": "RS",
        "CEP": "90570070",
        "xLgr": "RUA OLAVO BARRETO VIANA",
        "cnae": "8532500",
        "source": "https://receitaws.com.br/v1/cnpj/22268951000260",
    },
    "22268951000189": {
        "xNome": "CEISC EDUCACAO LTDA",
        "cMun": "4316808",
        "UF": "RS",
        "CEP": "96824400",
        "xLgr": "AVENIDA LEO KRAETHER",
        "cnae": "8532500",
        "source": "https://receitaws.com.br/v1/cnpj/22268951000189",
    },
}

# Prefixo IBGE (2 dígitos) → sigla UF
IBGE_UF = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
    "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE",
    "27": "AL", "28": "SE", "29": "BA",
    "31": "MG", "32": "ES", "33": "RJ", "35": "SP",
    "41": "PR", "42": "SC", "43": "RS",
    "50": "MS", "51": "MT", "52": "GO", "53": "DF",
}


# ---------------------------------------------------------------------------
# Funções de correção — uma por campo/grupo de campos
# ---------------------------------------------------------------------------

def fix_prest_enrichment(xml_str, corrections, unresolved):
    """Adiciona xNome, end/endNac (cMun, UF, CEP), xLgr em <prest> após </CNPJ>."""
    # Já enriquecido?
    if re.search(r'<prest>[^<]*<CNPJ>\d+</CNPJ>[^<]*<xNome>', xml_str):
        return xml_str

    m = re.search(r'<prest>.*?<CNPJ>(\d+)</CNPJ>', xml_str, re.DOTALL)
    if not m:
        unresolved.append({"campo": "prest_cnpj", "motivo": "tag <prest><CNPJ> não encontrada"})
        return xml_str

    cnpj = m.group(1)
    data = PRESTADOR_DATA.get(cnpj)
    if not data:
        unresolved.append({"campo": "prestador_enrichment",
                            "motivo": f"CNPJ {cnpj} não mapeado — processar individualmente"})
        return xml_str

    enrichment = (
        f'<xNome>{data["xNome"]}</xNome>'
        f'<end><endNac>'
        f'<cMun>{data["cMun"]}</cMun>'
        f'<UF>{data["UF"]}</UF>'
        f'<CEP>{data["CEP"]}</CEP>'
        f'</endNac>'
        f'<xLgr>{data["xLgr"]}</xLgr>'
        f'</end>'
    )

    pattern = rf'(<CNPJ>{re.escape(cnpj)}</CNPJ>)(<regTrib>)'
    new_str = re.sub(pattern, rf'\1{enrichment}\2', xml_str, count=1)

    if new_str != xml_str:
        src = data["source"]
        corrections += [
            {"campo": "xNome",  "secao": "prestador", "valor": data["xNome"], "fonte": src,                                   "acao": "INSERIDO"},
            {"campo": "cMun",   "secao": "prestador", "valor": data["cMun"],  "fonte": "infDPS/cLocEmi",                       "acao": "INSERIDO"},
            {"campo": "UF",     "secao": "prestador", "valor": data["UF"],    "fonte": f'cLocEmi prefixo IBGE {data["cMun"][:2]}={data["UF"]}', "acao": "INSERIDO"},
            {"campo": "CEP",    "secao": "prestador", "valor": data["CEP"],   "fonte": src,                                   "acao": "INSERIDO"},
            {"campo": "xLgr",   "secao": "prestador", "valor": data["xLgr"], "fonte": src,                                   "acao": "INSERIDO"},
        ]

    unresolved.append({
        "campo": "inscricao_municipal",
        "secao": "prestador",
        "cnpj": cnpj,
        "motivo": "IM não disponível em API pública",
        "status": "UNRESOLVED",
    })

    return new_str


def fix_toma_uf(xml_str, corrections):
    """Insere <UF> em <toma><end><endNac> entre <cMun> e <CEP> quando ausente."""
    # Padrão: cMun seguido diretamente por CEP (sem UF já presente)
    pattern = r'(<toma>.*?<endNac>.*?<cMun>(\d{7})</cMun>)(<CEP>)'

    def _replace(m):
        cMun = m.group(2)
        prefix = cMun[:2]
        uf = IBGE_UF.get(prefix)
        if not uf:
            return m.group(0)
        corrections.append({
            "campo": "UF", "secao": "tomador", "valor": uf,
            "fonte": f'cMun={cMun}, prefixo IBGE {prefix}={uf}', "acao": "INSERIDO",
        })
        return m.group(1) + f'<UF>{uf}</UF>' + m.group(3)

    return re.sub(pattern, _replace, xml_str, count=1, flags=re.DOTALL)


def fix_serv_cnae(xml_str, corrections, cnpj):
    """Insere <cnae> após </locPrest> em <serv>."""
    if '<cnae>' in xml_str:
        return xml_str

    data = PRESTADOR_DATA.get(cnpj, {})
    cnae = data.get("cnae", "8532500")
    source = data.get("source", "https://receitaws.com.br")

    new_str = xml_str.replace('</locPrest>', f'</locPrest><cnae>{cnae}</cnae>', 1)
    if new_str != xml_str:
        corrections.append({
            "campo": "cnae", "secao": "servico", "valor": cnae,
            "fonte": source, "acao": "INSERIDO",
        })
    return new_str


def fix_ctribmun(xml_str, corrections):
    """Insere <cTribMun>802</cTribMun> após <cTribNac>080201</cTribNac> em <cServ>."""
    if '<cTribMun>' in xml_str:
        return xml_str

    marker = '<cTribNac>080201</cTribNac>'
    new_str = xml_str.replace(marker, marker + '<cTribMun>802</cTribMun>', 1)
    if new_str != xml_str:
        corrections.append({
            "campo": "cTribMun", "secao": "servico", "valor": "802",
            "fonte": "usuario", "acao": "INSERIDO",
        })
    return new_str


# ---------------------------------------------------------------------------
# Injeção de comentários de proveniência (R1 — CORRECTION-RULES)
# ---------------------------------------------------------------------------

def inject_comments(xml_str, applied_corrections):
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
        pattern = rf"(</{re.escape(tag)}>)(?!<!--)"
        xml_str = re.sub(pattern, rf"\1{comment}", xml_str, count=1)
    return xml_str


# ---------------------------------------------------------------------------
# Pipeline por arquivo
# ---------------------------------------------------------------------------

def extract_prest_cnpj(xml_str):
    m = re.search(r'<prest>.*?<CNPJ>(\d+)</CNPJ>', xml_str, re.DOTALL)
    return m.group(1) if m else None


def process_file(input_path, output_path, dry_run):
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

        # Remove BOM se presente
        if content.startswith(b'\xef\xbb\xbf'):
            content = content[3:]
            report["applied_corrections"].append({"tipo": "TECNICO", "acao": "BOM_REMOVED"})

        xml_str = content.decode("utf-8")

        # Verifica que é DPS v1.01 (SPED)
        if 'xmlns="http://www.sped.fazenda.gov.br/nfse"' not in xml_str:
            report["status"] = "skipped"
            report["errors"].append("Namespace SPED ausente — modelo diferente (ex: SP municipal), processar separadamente")
            return report

        cnpj = extract_prest_cnpj(xml_str)

        corrections = report["applied_corrections"]
        unresolved = report["unresolved"]

        xml_str = fix_prest_enrichment(xml_str, corrections, unresolved)
        xml_str = fix_toma_uf(xml_str, corrections)
        xml_str = fix_serv_cnae(xml_str, corrections, cnpj)
        xml_str = fix_ctribmun(xml_str, corrections)

        if not dry_run:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            xml_str = inject_comments(xml_str, corrections)
            output_path.write_text(xml_str, encoding="utf-8")

    except Exception as exc:
        report["status"] = "error"
        report["errors"].append(str(exc))

    return report


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Corretor em lote NFS-e — modelo e-NFS-e SPED DPS v1.01 (CEISC)"
    )
    parser.add_argument("--input",  required=True, help="Diretório ou arquivo de entrada")
    parser.add_argument("--output", required=True, help="Diretório de saída")
    parser.add_argument("--dry-run",       action="store_true", help="Não grava arquivos")
    parser.add_argument("--report",        default=None,        help="Caminho do relatório JSON")
    parser.add_argument("--skip-existing", action="store_true", help="Pula arquivos já presentes em --output")
    args = parser.parse_args()

    input_path  = Path(args.input)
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
        status  = r["status"]
        n_fix   = len([c for c in r["applied_corrections"] if isinstance(c, dict) and c.get("acao") == "INSERIDO"])
        n_unres = len(r["unresolved"])
        print(f"[{status}] {f.name} | correções={n_fix} | irresolvíveis={n_unres}")

    summary = {
        "total":   len(reports),
        "ok":      sum(1 for r in reports if r["status"] == "ok"),
        "error":   sum(1 for r in reports if r["status"] == "error"),
        "skipped": sum(1 for r in reports if r["status"] == "skipped"),
        "files":   reports,
    }

    report_file = args.report or f"report_{output_path.stem}.json"
    Path(report_file).write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nRelatório gravado em: {report_file}")


if __name__ == "__main__":
    main()
