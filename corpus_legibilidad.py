#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Chequeo profundo de legibilidad / necesidad de OCR de la biblioteca corpus/ de GEDEON.

Para cada PDF muestrea paginas repartidas a lo largo del documento, extrae el texto y mide
cuanto texto real sale. Clasifica:
  - "texto"     : legible (la mayoria de las paginas muestreadas tienen texto extraible).
  - "escaneado" : casi ninguna pagina tiene texto  ->  NECESITA OCR.
  - "mixto"     : parte con texto y parte sin       ->  revisar / OCR parcial.
  - "error"     : no se pudo abrir/leer.

Salida: corpus_legibilidad.json + corpus_legibilidad.txt + resumen por stdout.
Uso:  python corpus_legibilidad.py
"""
import json
from collections import Counter
from pathlib import Path

import fitz  # PyMuPDF

CORPUS = Path(__file__).resolve().parent / "corpus"
SAMPLE = 16        # paginas a muestrear por documento
MIN_CHARS = 100    # umbral de caracteres para considerar "pagina con texto"
OUT_JSON = CORPUS.parent / "corpus_legibilidad.json"
OUT_TXT = CORPUS.parent / "corpus_legibilidad.txt"


def sample_indices(n, k):
    """Indices de paginas repartidos a lo largo del documento (evita los extremos)."""
    if n <= k:
        return list(range(n))
    step = n / (k + 1)
    return sorted({int(step * (i + 1)) for i in range(k)})


def analizar(p):
    try:
        doc = fitz.open(p)
    except Exception as e:
        return {"clasificacion": "error", "detalle": str(e)[:140], "paginas": 0,
                "muestreadas": 0, "con_texto": 0, "prom_chars": 0, "frac_texto": 0}
    try:
        if doc.needs_pass:
            doc.authenticate("")
        n = doc.page_count
        idxs = sample_indices(n, SAMPLE)
        chars = []
        for i in idxs:
            try:
                t = doc.load_page(i).get_text("text") or ""
            except Exception:
                t = ""
            chars.append(len(t.strip()))
        con = sum(1 for c in chars if c >= MIN_CHARS)
        prom = round(sum(chars) / max(1, len(chars)))
        frac = con / max(1, len(idxs))
        clasi = "texto" if frac >= 0.6 else ("escaneado" if frac <= 0.15 else "mixto")
        return {"clasificacion": clasi, "paginas": n, "muestreadas": len(idxs),
                "con_texto": con, "prom_chars": prom, "frac_texto": round(frac, 2)}
    except Exception as e:
        return {"clasificacion": "error", "detalle": str(e)[:140], "paginas": 0,
                "muestreadas": 0, "con_texto": 0, "prom_chars": 0, "frac_texto": 0}
    finally:
        doc.close()


def main():
    pdfs = sorted(CORPUS.rglob("*.pdf"))
    res = []
    for p in pdfs:
        r = analizar(p)
        r["path"] = str(p.relative_to(CORPUS))
        r["mb"] = round(p.stat().st_size / 1e6, 1)
        res.append(r)

    OUT_JSON.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(OUT_TXT, "w", encoding="utf-8") as f:
        for cl in ["escaneado", "mixto", "error", "texto"]:
            grupo = [r for r in res if r["clasificacion"] == cl]
            f.write("\n=== %s (%d) ===\n" % (cl.upper(), len(grupo)))
            for r in sorted(grupo, key=lambda x: x["path"]):
                f.write("  [%4s p | %5s ch/p | %5s MB] %s\n"
                        % (r.get("paginas", "?"), r.get("prom_chars", 0), r.get("mb", "?"), r["path"]))

    c = Counter(r["clasificacion"] for r in res)
    print("=== RESUMEN LEGIBILIDAD ===")
    for k in ["texto", "mixto", "escaneado", "error"]:
        print("%-10s: %d" % (k, c.get(k, 0)))
    print("Total PDFs:", len(res))
    print("Reportes:", OUT_JSON.name, "|", OUT_TXT.name)


if __name__ == "__main__":
    main()
