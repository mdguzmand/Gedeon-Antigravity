#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ensambla config/corpus_manifest.json desde:
  1) la salida de la clasificacion (workflow)  -> fichas autor/obra/alcance/tier
  2) corpus_legibilidad.json                    -> legibilidad (texto/escaneado/mixto) + paginas + MB
  3) la lista REAL de archivos en disco          -> fuente de verdad (descarta fichas con ruta inexistente)

El cruce por 'path' real elimina los duplicados que genero un glob recursivo en la clasificacion.
Uso:  python corpus_build_manifest.py <ruta_salida_workflow.output>
"""
import json
import sys
from pathlib import Path
from collections import Counter

CORPUS = Path(__file__).resolve().parent / "corpus"
LEG = CORPUS.parent / "corpus_legibilidad.json"
MANIFEST = CORPUS.parent / "config" / "corpus_manifest.json"


def norm(p):
    p = str(p).replace("\\", "/").strip()
    if p.lower().startswith("corpus/"):
        p = p[7:]
    return p


def load_entradas(wf_path):
    txt = Path(wf_path).read_text(encoding="utf-8", errors="replace")
    try:
        data = json.loads(txt)
        if isinstance(data, dict) and "entradas" in data:
            return data["entradas"]
        if isinstance(data, list):
            return data
    except json.JSONDecodeError:
        pass
    # fallback: extraer el arreglo tras '"entradas"' por balance de corchetes
    i = txt.find('"entradas"')
    j = txt.find('[', i)
    depth, k = 0, j
    for k in range(j, len(txt)):
        if txt[k] == '[':
            depth += 1
        elif txt[k] == ']':
            depth -= 1
            if depth == 0:
                break
    return json.loads(txt[j:k + 1])


def categoria_de(rel):
    return rel.split("/")[0]


def serie_de(rel):
    parts = rel.split("/")
    return parts[1] if len(parts) == 3 else None


def main():
    wf_path = sys.argv[1]
    entradas = load_entradas(wf_path)
    cls = {norm(e.get("path", "")): e for e in entradas if e.get("path")}

    leg = json.loads(LEG.read_text(encoding="utf-8"))
    legmap = {norm(r["path"]): r for r in leg}

    TIER = {"biblias": "T1", "diccionarios": "T1", "comentarios": "T2", "analisis-culturales": "T2"}

    corpus = []
    matched = fallback = 0
    for rel_norm, lr in sorted(legmap.items()):
        cat = categoria_de(rel_norm)
        serie = serie_de(rel_norm)
        e = cls.get(rel_norm)
        if e:
            matched += 1
            ficha = {k: e.get(k) for k in
                     ["tipo", "idioma", "lenguas_originales", "autor", "obra", "alcance",
                      "anio", "edicion", "clave_cita", "confianza", "verificar"]}
        else:
            fallback += 1
            ficha = {"tipo": "[VERIFICAR]", "idioma": "espanol", "lenguas_originales": [],
                     "autor": "[VERIFICAR]", "obra": Path(rel_norm).stem, "alcance": "[VERIFICAR]",
                     "anio": "[VERIFICAR]", "edicion": "[VERIFICAR]", "clave_cita": "[VERIFICAR]",
                     "confianza": "baja", "verificar": ["tipo", "autor", "obra", "alcance", "anio", "edicion"]}
        entry = {
            "id": rel_norm.replace("/", "__"),
            "archivo": Path(rel_norm).name,
            "path": "corpus/" + rel_norm,
            "categoria": cat,
            "serie": serie,
            "tier": TIER.get(cat, "T2"),
            "legibilidad": lr.get("clasificacion"),
            "paginas": lr.get("paginas"),
            "mb": lr.get("mb"),
        }
        entry.update(ficha)
        corpus.append(entry)

    out = {
        "manifest_version": "1.1",
        "_descripcion": ("Inventario de la biblioteca compartida de GEDEON. Clasificacion derivada del "
                         "NOMBRE de archivo; [VERIFICAR] = pendiente de confirmar abriendo el PDF. "
                         "Campo 'legibilidad': texto=legible, escaneado=necesita OCR, mixto=parcial."),
        "_tiers": {
            "T1": "primario/factico — texto biblico, lexicos, gramaticas, diccionarios",
            "T2": "secundario/interpretativo — comentarios y trasfondo cultural",
            "T3": "homiletico/devocional (no presente por ahora)"
        },
        "_legibilidad": {
            "texto": "legible (texto extraible)",
            "escaneado": "solo imagen — NECESITA OCR (no citable textualmente hasta procesar)",
            "mixto": "parcial — revisar",
            "error": "no abrible"
        },
        "total": len(corpus),
        "corpus": corpus,
    }
    MANIFEST.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Fichas de clasificacion (crudas):", len(entradas))
    print("Archivos reales (legibilidad)   :", len(legmap))
    print("Manifiesto -> entradas          :", len(corpus), "(matched %d, fallback %d)" % (matched, fallback))
    print("Por categoria:", dict(Counter(c["categoria"] for c in corpus)))
    print("Por legibilidad:", dict(Counter(c["legibilidad"] for c in corpus)))
    print("Escrito en:", MANIFEST)


if __name__ == "__main__":
    main()
