#!/usr/bin/env python3
"""Resume resultados XCCDF sin convertirlos en una declaración de certificación."""
from __future__ import annotations
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

RESULTADOS = {
    "pass", "fail", "error", "unknown", "notapplicable", "notchecked",
    "notselected", "informational", "fixed",
}


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def resumir(xml: str, result_id: str | None = None) -> dict:
    if "<!DOCTYPE" in xml.upper() or "<!ENTITY" in xml.upper():
        raise ValueError("No se aceptan DTD ni entidades en las evidencias XCCDF")
    raiz = ET.fromstring(xml)
    tests = [n for n in raiz.iter() if local_name(n.tag) == "TestResult"]
    if result_id is not None:
        tests = [n for n in tests if n.attrib.get("id") == result_id]
    if len(tests) != 1:
        raise ValueError("Se requiere exactamente un TestResult; use --result-id para seleccionar")
    test = tests[0]
    conteo: Counter[str] = Counter()
    reglas: set[str] = set()
    for regla in test:
        if local_name(regla.tag) != "rule-result":
            continue
        identificador = regla.attrib.get("idref", "")
        instancia = tuple((n.attrib.get("context", ""), n.text or "") for n in regla if local_name(n.tag) == "instance")
        identidad = identificador + repr(instancia)
        if not identificador or identidad in reglas:
            raise ValueError("Regla sin idref o instancia de resultado duplicada")
        reglas.add(identidad)
        valores = [(n.text or "").strip() for n in regla if local_name(n.tag) == "result"]
        if len(valores) != 1 or valores[0] not in RESULTADOS:
            raise ValueError("Resultado XCCDF ausente, duplicado o desconocido")
        conteo[valores[0]] += 1
    if not conteo:
        raise ValueError("No hay resultados de reglas en el TestResult seleccionado")
    return {
        "esquema": 1,
        "resultado_id": test.attrib.get("id", ""),
        "inicio": test.attrib.get("start-time", ""),
        "fin": test.attrib.get("end-time", ""),
        "reglas_evaluadas_y_excluidas": sum(conteo.values()),
        "conteo_por_resultado": dict(sorted(conteo.items())),
        "hallazgos_fail": conteo.get("fail", 0),
        "errores_y_desconocidos": conteo.get("error", 0) + conteo.get("unknown", 0),
        "certificacion_de_cumplimiento": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archivo", type=Path)
    parser.add_argument("--result-id")
    args = parser.parse_args()
    try:
        if args.archivo.stat().st_size > 128 * 1024 * 1024:
            raise ValueError("El archivo supera el límite de 128 MiB")
        resultado = resumir(args.archivo.read_text(encoding="utf-8"), args.result_id)
    except (ValueError, OSError, ET.ParseError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
