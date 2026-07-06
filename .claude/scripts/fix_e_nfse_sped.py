"""
fix_e_nfse_sped.py — Corretor automático NFS-e modelo e-NFS-e Nacional SPED/gov.br
Gerado em: 2026-06-22
Identificado por: xmlns="http://www.sped.fazenda.gov.br/nfse" + root <NFSe> + <infNFSe> + <DPS>
Campos corrigidos neste script:
  - UF (toma/end/endNac): derivado do prefixo IBGE de cMun (determinístico, high)
  - CNAE (infDPS/serv/cServ): obtido de ReceitaWS por CNPJ do prestador (2026-06-22)
  - IM (infDPS/prest): cruzamento de arquivos do lote — somente CNPJ 25079216000115
Campos NÃO corrigidos (unresolved — dados não disponíveis):
  - cTribMun (item LC116): usuário não informou; cada município tem codificação própria
  - inscricao_municipal: não fornecida por ReceitaWS para CNPJs sem IM nos XMLs
"""

import argparse
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

# ---------------------------------------------------------------------------
# Namespace e helpers
# ---------------------------------------------------------------------------

NS = "http://www.sped.fazenda.gov.br/nfse"
ET.register_namespace("", NS)
ET.register_namespace("ds", "http://www.w3.org/2000/09/xmldsig#")


def T(local: str) -> str:
    return f"{{{NS}}}{local}"


# ---------------------------------------------------------------------------
# Dados resolvidos durante análise amostral (ReceitaWS 2026-06-22)
# ---------------------------------------------------------------------------

CNPJ_CNAE: dict[str, str] = {
    "41561427000146": "6911701",   # JULIANA CARNEIRO SAMPAIO — Serviços advocatícios
    "33637345000100": "8630503",   # GARCIA PERICIA TECNICA — Atividade médica ambulatorial
    "57248428000175": "7119704",   # EMPLOYER SAUDE E SEGURANCA — Perícia técnica SST
    "54790944000139": "6622300",   # RITACCO CORRETORA — Corretores de seguros
    "79990693000167": "8550302",   # IEGE EDUCACAO — Apoio à educação
    "25079216000115": "6911701",   # VANESSA VIVIAN MULLER — Serviços advocatícios
    "58260303000123": "6911703",   # LUTHIER LTDA — Agente de propriedade industrial
}

# IM resolvido por cruzamento de arquivos do lote (698_VANESSA_3.xml/infDPS/prest/IM)
CNPJ_IM: dict[str, str] = {
    "25079216000115": "7478019",
}

# Prefixo IBGE (2 dígitos) → sigla UF
IBGE_UF: dict[int, str] = {
    11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO",
    21: "MA", 22: "PI", 23: "CE", 24: "RN", 25: "PB", 26: "PE",
    27: "AL", 28: "SE", 29: "BA",
    31: "MG", 32: "ES", 33: "RJ", 35: "SP",
    41: "PR", 42: "SC", 43: "RS",
    50: "MS", 51: "MT", 52: "GO", 53: "DF",
}


def ibge_to_uf(cmun: str) -> str | None:
    try:
        return IBGE_UF.get(int(cmun[:2]))
    except (ValueError, IndexError):
        return None


def _prestador_cnpj(root: ET.Element) -> str | None:
    prest = root.find(f".//{T('prest')}")
    if prest is None:
        return None
    el = prest.find(T("CNPJ"))
    return (el.text or "").strip() if el is not None else None


def _dps_start(content: str) -> int:
    pos = content.find("<DPS ")
    return pos if pos != -1 else content.find("<DPS>")


# ---------------------------------------------------------------------------
# Correções — uma função por campo corrigido (R11)
# ---------------------------------------------------------------------------

def fix_uf_toma(content: str, tree: ET.ElementTree) -> tuple[str, dict | None]:
    """Insere <UF> em toma/end/endNac se ausente. Deriva de cMun via prefixo IBGE."""
    root = tree.getroot()
    endnac = root.find(f".//{T('toma')}/{T('end')}/{T('endNac')}")
    if endnac is None:
        return content, {
            "campo": "UF", "secao": "toma/end/endNac", "status": "UNRESOLVED",
            "motivo": "toma/end sem <endNac> — estrutura diferente do amostral",
        }
    if endnac.find(T("UF")) is not None:
        return content, None  # já presente
    cmun_el = endnac.find(T("cMun"))
    if cmun_el is None:
        return content, {
            "campo": "UF", "secao": "toma/end/endNac", "status": "UNRESOLVED",
            "motivo": "<cMun> ausente em endNac — não é possível derivar UF",
        }
    cmun = (cmun_el.text or "").strip()
    uf = ibge_to_uf(cmun)
    if not uf:
        return content, {
            "campo": "UF", "secao": "toma/end/endNac", "status": "UNRESOLVED",
            "motivo": f"prefixo IBGE de cMun={cmun} não reconhecido",
        }
    # Restringir substituição à seção DPS para não colidir com cMun de emit
    dps_pos = _dps_start(content)
    if dps_pos == -1:
        return content, None
    pre, post = content[:dps_pos], content[dps_pos:]
    pattern = rf"(<cMun>{re.escape(cmun)}</cMun>)(?!<UF>)"
    replacement = (
        rf"\1<UF>{uf}</UF>"
        r"<!-- CORRIGIDO: valor obtido de infDPS/toma/end/endNac/cMun -->"
    )
    new_post, n = re.subn(pattern, replacement, post, count=1)
    if n == 0:
        return content, None
    return pre + new_post, {
        "campo": "UF", "secao": "toma/end/endNac",
        "valor": uf, "fonte": "infDPS/toma/end/endNac/cMun", "acao": "INSERIDO",
    }


def fix_cnae(content: str, tree: ET.ElementTree) -> tuple[str, dict | None]:
    """Insere <CNAE> em infDPS/serv/cServ após <cTribNac> se ausente."""
    root = tree.getroot()
    cserv = root.find(f".//{T('cServ')}")
    if cserv is None:
        return content, None
    if cserv.find(T("CNAE")) is not None:
        return content, None  # já presente
    cnpj = _prestador_cnpj(root)
    if not cnpj:
        return content, None
    cnae = CNPJ_CNAE.get(cnpj)
    if not cnae:
        return content, {
            "campo": "CNAE", "secao": "infDPS/serv/cServ", "status": "UNRESOLVED",
            "motivo": f"CNPJ {cnpj} não mapeado em CNPJ_CNAE — adicionar ao dict e reexecutar",
        }
    ctrib_el = cserv.find(T("cTribNac"))
    if ctrib_el is None:
        return content, None
    ctrib_val = (ctrib_el.text or "").strip()
    pattern = rf"(<cTribNac>{re.escape(ctrib_val)}</cTribNac>)(?!<CNAE>)"
    replacement = (
        rf"\1<CNAE>{cnae}</CNAE>"
        f"<!-- CORRIGIDO: valor obtido de https://receitaws.com.br/v1/cnpj/{cnpj} -->"
    )
    new_content, n = re.subn(pattern, replacement, content, count=1)
    if n == 0:
        return content, None
    return new_content, {
        "campo": "CNAE", "secao": "infDPS/serv/cServ",
        "valor": cnae, "fonte": f"https://receitaws.com.br/v1/cnpj/{cnpj}", "acao": "INSERIDO",
    }


def fix_im_prestador(content: str, tree: ET.ElementTree) -> tuple[str, dict | None]:
    """Insere <IM> em infDPS/prest se ausente e CNPJ mapeado em CNPJ_IM."""
    root = tree.getroot()
    prest = root.find(f".//{T('prest')}")
    if prest is None:
        return content, None
    if prest.find(T("IM")) is not None:
        return content, None  # já presente
    cnpj = _prestador_cnpj(root)
    if not cnpj:
        return content, None
    im = CNPJ_IM.get(cnpj)
    if not im:
        return content, {
            "campo": "IM", "secao": "infDPS/prest", "status": "UNRESOLVED",
            "motivo": f"IM do CNPJ {cnpj} não disponível — ReceitaWS não fornece IM",
        }
    # Inserir <IM> após <CNPJ> do prest; restringir à seção DPS para não atingir emit
    dps_pos = _dps_start(content)
    if dps_pos == -1:
        return content, None
    pre, post = content[:dps_pos], content[dps_pos:]
    pattern = rf"(<CNPJ>{re.escape(cnpj)}</CNPJ>)(?!<IM>)"
    replacement = (
        rf"\1<IM>{im}</IM>"
        r"<!-- CORRIGIDO: valor obtido de _input-xmls/698_VANESSA_3.xml/infDPS/prest/IM -->"
    )
    new_post, n = re.subn(pattern, replacement, post, count=1)
    if n == 0:
        return content, None
    return pre + new_post, {
        "campo": "IM", "secao": "infDPS/prest",
        "valor": im, "fonte": "_input-xmls/698_VANESSA_3.xml/infDPS/prest/IM", "acao": "INSERIDO",
    }


# ---------------------------------------------------------------------------
# inject_comments — R1 (mantido por conformidade com template)
# Comentários já embutidos inline nas funções fix_* — esta função é no-op
# para os campos corrigidos neste script, mas preserva comentários em
# reprocessamentos onde fix_* não seja disparado.
# ---------------------------------------------------------------------------

def inject_comments(xml_str: str, applied_corrections: list) -> str:
    """Appends <!-- CORRIGIDO: ... --> after closing tag of each inserted field."""
    for corr in applied_corrections:
        if corr.get("acao") != "INSERIDO":
            continue
        campo = corr.get("campo", "")
        fonte = corr.get("fonte", "")
        if not campo or not fonte:
            continue
        if fonte.startswith("http"):
            comment = f"<!-- CORRIGIDO: valor obtido de {fonte} -->"
        elif fonte == "usuario":
            comment = "<!-- CORRIGIDO: valor fornecido pelo usuário -->"
        else:
            comment = f"<!-- CORRIGIDO: valor obtido de {fonte} -->"
        pattern = rf"(</{re.escape(campo)}>)(?!<!--)"
        xml_str = re.sub(pattern, rf"\1{comment}", xml_str, count=1)
    return xml_str


# ---------------------------------------------------------------------------
# Pipeline por arquivo
# ---------------------------------------------------------------------------

FIX_FUNCTIONS = [fix_uf_toma, fix_cnae, fix_im_prestador]


def process_file(input_path: Path, output_path: Path, dry_run: bool) -> dict:
    report: dict = {
        "arquivo": str(input_path),
        "output": str(output_path),
        "status": "ok",
        "applied_corrections": [],
        "review_needed": [],
        "unresolved": [],
        "errors": [],
    }

    try:
        raw = input_path.read_bytes()

        # R10 — UTF-8 BOM
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
            report["applied_corrections"].append({"tipo": "TECNICO", "acao": "BOM_REMOVED"})

        content = raw.decode("utf-8")
        tree = ET.ElementTree(ET.fromstring(content))

        for fix_fn in FIX_FUNCTIONS:
            content, result = fix_fn(content, tree)
            if result is None:
                continue
            if result.get("status") == "UNRESOLVED":
                report["unresolved"].append(result)
            else:
                report["applied_corrections"].append(result)
            # R11 — re-validar após cada correção
            try:
                tree = ET.ElementTree(ET.fromstring(content))
            except ET.ParseError as exc:
                report["errors"].append(
                    f"Re-parse falhou após correção de {result.get('campo')}: {exc}"
                )
                report["status"] = "error"
                return report

        if not dry_run:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            # inject_comments é no-op aqui (comentários já embutidos inline)
            output_path.write_text(content, encoding="utf-8")

    except ET.ParseError as exc:
        report["status"] = "error"
        report["errors"].append(f"XML inválido: {exc}")
    except Exception as exc:
        report["status"] = "error"
        report["errors"].append(str(exc))

    return report


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Corretor em lote NFS-e — e-NFS-e Nacional SPED/gov.br"
    )
    parser.add_argument("--input",  required=True, help="Diretório ou arquivo de entrada")
    parser.add_argument("--output", required=True, help="Diretório de saída")
    parser.add_argument("--dry-run", action="store_true", help="Não grava arquivos")
    parser.add_argument("--report",  default=None,  help="Caminho do relatório JSON")
    parser.add_argument("--skip-existing", action="store_true",
                        help="Pula arquivos já presentes em --output")
    args = parser.parse_args()

    input_path  = Path(args.input)
    output_path = Path(args.output)

    files = [input_path] if input_path.is_file() else sorted(input_path.glob("*.xml"))
    if not files:
        print(f"Nenhum XML encontrado em {input_path}", file=sys.stderr)
        sys.exit(1)

    reports: list[dict] = []
    for f in files:
        out_file = output_path / f.name
        if args.skip_existing and out_file.exists():
            print(f"[skip] {f.name}")
            continue
        r = process_file(f, out_file, args.dry_run)
        reports.append(r)
        print(
            f"[{r['status']}] {f.name} "
            f"| correções={len(r['applied_corrections'])} "
            f"| irresolvíveis={len(r['unresolved'])}"
        )

    summary = {
        "total":  len(reports),
        "ok":     sum(1 for r in reports if r["status"] == "ok"),
        "error":  sum(1 for r in reports if r["status"] == "error"),
        "files":  reports,
    }

    report_path = args.report or f"report_{output_path.stem}.json"
    Path(report_path).write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nRelatório gravado em: {report_path}")


if __name__ == "__main__":
    main()
