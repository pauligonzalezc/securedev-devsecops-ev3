#!/usr/bin/env python3
"""Genera el registro de trazabilidad de una ejecución del pipeline.

Lee los reportes de reports/ (JUnit, Bandit, pip-audit, ZAP) y produce:
  - reports/trazabilidad.json : registro estructurado para auditoría
  - reports/trazabilidad.md   : resumen legible
  - reports/trazabilidad.html : mismo resumen, publicado en Jenkins
Cada reporte queda con su hash SHA-256 para demostrar su integridad.
"""

import hashlib
import html
import json
import os
import platform
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

REPORTS = Path("reports")
RISK = {"3": "Alto", "2": "Medio", "1": "Bajo", "0": "Informativo"}


def _load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def junit_summary():
    path = REPORTS / "junit.xml"
    if not path.exists():
        return None
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    total = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    for s in suites:
        for k in total:
            total[k] += int(s.get(k, 0))
    return total


def bandit_summary(name: str):
    data = _load_json(REPORTS / "bandit" / name)
    if not data:
        return None
    counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
    findings = []
    for r in data.get("results", []):
        counts[r["issue_severity"]] = counts.get(r["issue_severity"], 0) + 1
        findings.append(
            f'{r["test_id"]} {r["issue_severity"]} {r["filename"]}:{r["line_number"]} - {r["issue_text"]}'
        )
    return {"por_severidad": counts, "hallazgos": findings}


def pip_audit_summary():
    data = _load_json(REPORTS / "sca" / "pip-audit.json")
    if data is None:
        return None
    deps = data.get("dependencies", []) if isinstance(data, dict) else data
    vulns = []
    for d in deps:
        for v in d.get("vulns", []):
            vulns.append(
                {
                    "paquete": d["name"],
                    "version": d.get("version"),
                    "id": v.get("id"),
                    "corregido_en": v.get("fix_versions", []),
                }
            )
    return {"total": len(vulns), "vulnerabilidades": vulns}


def zap_summary(name: str):
    data = _load_json(REPORTS / "zap" / name)
    if not data:
        return None
    alerts = []
    for site in data.get("site", []):
        for a in site.get("alerts", []):
            alerts.append(
                {
                    "regla": a.get("pluginid"),
                    "alerta": a.get("alert") or a.get("name"),
                    "riesgo": RISK.get(str(a.get("riskcode")), a.get("riskcode")),
                    "instancias": a.get("count"),
                }
            )
    return {"total": len(alerts), "alertas": alerts}


def artifacts():
    items = []
    for p in sorted(REPORTS.rglob("*")):
        if p.is_file() and not p.name.startswith("trazabilidad."):
            items.append(
                {
                    "archivo": str(p),
                    "bytes": p.stat().st_size,
                    "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                }
            )
    return items


def build_record():
    env = os.environ.get
    return {
        "generado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pipeline": {
            "job": env("JOB_NAME"),
            "build": env("BUILD_NUMBER"),
            "url": env("BUILD_URL"),
            "repositorio": env("GIT_URL"),
            "rama": env("GIT_BRANCH"),
            "commit": env("GIT_COMMIT"),
            "imagen": f'{env("APP_NAME", "securedev-app")}:{env("IMAGE_TAG", "?")}',
            "python": platform.python_version(),
        },
        "pruebas_unitarias": junit_summary(),
        "sast_bandit_original": bandit_summary("bandit-vulnerable.json"),
        "sast_bandit_corregido": bandit_summary("bandit-app.json"),
        "sca_pip_audit": pip_audit_summary(),
        "dast_zap_original": zap_summary("zap-vulnerable.json"),
        "dast_zap_corregido": zap_summary("zap-app.json"),
        "artefactos": artifacts(),
    }


def to_markdown(rec):
    p = rec["pipeline"]
    lines = [
        "# Registro de trazabilidad del pipeline SecureDev",
        "",
        f'- Generado (UTC): {rec["generado_utc"]}',
        f'- Job / build: {p["job"]} #{p["build"]}',
        f'- Repositorio: {p["repositorio"]} ({p["rama"]})',
        f'- Commit: {p["commit"]}',
        f'- Imagen desplegada: {p["imagen"]}',
        "",
        "## Resultados por etapa",
    ]
    j = rec["pruebas_unitarias"]
    if j:
        lines.append(
            f'- Pruebas: {j["tests"]} ejecutadas, {j["failures"]} fallidas, {j["errors"]} errores'
        )
    for key, label in [
        ("sast_bandit_original", "Bandit (código original)"),
        ("sast_bandit_corregido", "Bandit (código corregido)"),
    ]:
        b = rec[key]
        if b:
            c = b["por_severidad"]
            lines.append(f'- {label}: Alta={c["HIGH"]} Media={c["MEDIUM"]} Baja={c["LOW"]}')
            lines += [f"    - {f}" for f in b["hallazgos"]]
    s = rec["sca_pip_audit"]
    if s is not None:
        lines.append(f'- pip-audit: {s["total"]} vulnerabilidades conocidas en dependencias')
        lines += [
            f'    - {v["paquete"]} {v["version"]}: {v["id"]} (corregido en {", ".join(v["corregido_en"]) or "-"})'
            for v in s["vulnerabilidades"]
        ]
    for key, label in [
        ("dast_zap_original", "OWASP ZAP (app original)"),
        ("dast_zap_corregido", "OWASP ZAP (app corregida)"),
    ]:
        z = rec[key]
        if z:
            lines.append(f'- {label}: {z["total"]} tipos de alerta')
            lines += [
                f'    - [{a["riesgo"]}] {a["alerta"]} (regla {a["regla"]}, {a["instancias"]} instancias)'
                for a in z["alertas"]
            ]
    lines += ["", "## Artefactos (integridad SHA-256)", "", "| Archivo | Bytes | SHA-256 |", "|---|---|---|"]
    lines += [f'| {a["archivo"]} | {a["bytes"]} | `{a["sha256"]}` |' for a in rec["artefactos"]]
    return "\n".join(lines) + "\n"


def main():
    REPORTS.mkdir(exist_ok=True)
    rec = build_record()
    (REPORTS / "trazabilidad.json").write_text(
        json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    md = to_markdown(rec)
    (REPORTS / "trazabilidad.md").write_text(md, encoding="utf-8")
    (REPORTS / "trazabilidad.html").write_text(
        "<!DOCTYPE html><html lang='es'><meta charset='utf-8'><title>Trazabilidad</title>"
        f"<pre>{html.escape(md)}</pre></html>",
        encoding="utf-8",
    )
    print(md)


if __name__ == "__main__":
    main()
