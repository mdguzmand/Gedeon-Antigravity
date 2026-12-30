#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OCR de los PDF escaneados de la biblioteca GEDEON (rapidocr + fitz).

Genera un sidecar de texto por archivo en corpus/_ocr/<ruta-aplanada>.ocr.txt.
La lista de escaneados se toma de corpus_legibilidad.json (clasificacion == 'escaneado').

Modos:
  python corpus_ocr.py test        # lista los escaneados y OCR-iza 3 paginas del mas pequeno (validacion)
  python corpus_ocr.py one <idx>   # OCR completo del archivo escaneado #idx -> sidecar
  python corpus_ocr.py all         # OCR completo de TODOS los escaneados -> sidecars

NO modifica los PDF originales; solo escribe los .ocr.txt.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import fitz
from rapidocr_onnxruntime import RapidOCR

# Consola Windows en cp1252: evita crashes al imprimir texto OCR con unicode amplio.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

CORPUS = Path(__file__).resolve().parent / "corpus"
LEG = CORPUS.parent / "corpus_legibilidad.json"
OCR_DIR = CORPUS / "_ocr"
DPI = 200

_engine = None


def engine():
    global _engine
    if _engine is None:
        _engine = RapidOCR()
    return _engine


def scanned():
    leg = json.loads(LEG.read_text(encoding="utf-8"))
    items = [r for r in leg if r.get("clasificacion") == "escaneado"]
    items.sort(key=lambda r: r.get("paginas", 0))
    return items


def page_image(page, dpi=DPI):
    pix = page.get_pixmap(dpi=dpi)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
    if pix.n == 4:
        img = img[:, :, :3]
    elif pix.n == 1:
        img = np.repeat(img, 3, axis=2)
    return np.ascontiguousarray(img)


def ocr_page(page):
    res, _ = engine()(page_image(page))
    if not res:
        return ""
    return "\n".join(line[1] for line in res)


def ocr_file(rel, page_limit=None):
    doc = fitz.open(CORPUS / rel)
    n = doc.page_count if page_limit is None else min(page_limit, doc.page_count)
    parts, t0 = [], time.time()
    for i in range(n):
        parts.append("\n\n----- pagina %d -----\n%s" % (i + 1, ocr_page(doc.load_page(i))))
        if (i + 1) % 20 == 0:
            print("   %s: %d/%d (%.0fs)" % (Path(rel).name[:38], i + 1, n, time.time() - t0), flush=True)
    doc.close()
    OCR_DIR.mkdir(parents=True, exist_ok=True)
    out = OCR_DIR / (rel.replace("/", "__").replace("\\", "__") + ".ocr.txt")
    out.write_text("".join(parts), encoding="utf-8")
    return out, n, time.time() - t0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "test"
    items = scanned()
    print("Escaneados (%d):" % len(items))
    for k, r in enumerate(items):
        print("  [%d] %4s p  %5s MB  %s" % (k, r.get("paginas"), r.get("mb"), r["path"]))

    if mode == "test":
        r = items[0]
        rel = r["path"]
        doc = fitz.open(CORPUS / rel)
        n = doc.page_count
        idxs = [max(0, n // 4), n // 2, min(n - 1, 3 * n // 4)]
        print("\n=== PRUEBA OCR: %s ===" % rel)
        for i in idxs:
            t0 = time.time()
            txt = ocr_page(doc.load_page(i))
            print("\n--- pagina %d  (%.1fs, %d chars) ---" % (i + 1, time.time() - t0, len(txt)))
            print(txt[:900])
        doc.close()

    elif mode == "one":
        idx = int(sys.argv[2])
        out, n, dt = ocr_file(items[idx]["path"])
        print("\nOK %s  (%d pag, %.0fs) -> %s" % (items[idx]["path"], n, dt, out))

    elif mode == "all":
        for r in items:
            print("\n>>> OCR %s (%s pag)" % (r["path"], r.get("paginas")))
            out, n, dt = ocr_file(r["path"])
            print("    -> %s  (%.0fs)" % (out.name, dt))
        print("\nTODOS los escaneados procesados.")


if __name__ == "__main__":
    main()
