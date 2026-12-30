#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OCR con Tesseract (maneja columnas) de los PDF escaneados de la biblioteca GEDEON.

Requiere Tesseract instalado (por defecto C:\\Program Files\\Tesseract-OCR\\tesseract.exe) con idioma 'spa'.
Render de paginas con fitz a 300 DPI -> Tesseract (spa+eng, segmentacion automatica que respeta columnas).
Escribe un sidecar de texto por archivo en corpus/_ocr/<ruta-aplanada>.ocr.txt (NO toca los PDF originales).

Modos:
  python corpus_ocr_tess.py test       # OCR 3 paginas del escaneado mas pequeno (validar calidad/columnas)
  python corpus_ocr_tess.py one <idx>  # OCR completo del escaneado #idx -> sidecar
  python corpus_ocr_tess.py all        # OCR completo de TODOS los escaneados -> sidecars
"""
import io
import json
import sys
import time
from pathlib import Path

import fitz
from PIL import Image
import pytesseract

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

TESS = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
if Path(TESS).exists():
    pytesseract.pytesseract.tesseract_cmd = TESS
LANG = "spa+eng"
PSM = "--psm 3"        # segmentacion automatica de pagina (detecta y ordena columnas)
DPI = 300

CORPUS = Path(__file__).resolve().parent / "corpus"
LEG = CORPUS.parent / "corpus_legibilidad.json"
OCR_DIR = CORPUS / "_ocr"


def scanned():
    leg = json.loads(LEG.read_text(encoding="utf-8"))
    items = [r for r in leg if r.get("clasificacion") == "escaneado"]
    items.sort(key=lambda r: r.get("paginas", 0))
    return items


def page_text(page, dpi=DPI):
    pix = page.get_pixmap(dpi=dpi)
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    return pytesseract.image_to_string(img, lang=LANG, config=PSM)


def ocr_file(rel, page_limit=None):
    doc = fitz.open(CORPUS / rel)
    n = doc.page_count if page_limit is None else min(page_limit, doc.page_count)
    parts, t0 = [], time.time()
    for i in range(n):
        parts.append("\n\n----- pagina %d -----\n%s" % (i + 1, page_text(doc.load_page(i))))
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
    try:
        print("Tesseract version:", pytesseract.get_tesseract_version())
        print("Idiomas:", ", ".join(pytesseract.get_languages()))
    except Exception as e:
        print("AVISO: Tesseract no disponible aun:", str(e)[:120])
    print("Escaneados (%d):" % len(items))
    for k, r in enumerate(items):
        print("  [%d] %4s p  %5s MB  %s" % (k, r.get("paginas"), r.get("mb"), r["path"]))

    if mode == "test":
        r = items[0]
        doc = fitz.open(CORPUS / r["path"])
        n = doc.page_count
        print("\n=== PRUEBA OCR (Tesseract): %s ===" % r["path"])
        for i in [max(0, n // 4), n // 2, min(n - 1, 3 * n // 4)]:
            t0 = time.time()
            txt = page_text(doc.load_page(i))
            print("\n--- pagina %d  (%.1fs, %d chars) ---" % (i + 1, time.time() - t0, len(txt)))
            print(txt[:900])
        doc.close()
    elif mode == "one":
        out, n, dt = ocr_file(items[int(sys.argv[2])]["path"])
        print("\nOK  %d pag  %.0fs -> %s" % (n, dt, out))
    elif mode == "all":
        for r in items:
            print("\n>>> OCR %s (%s pag)" % (r["path"], r.get("paginas")))
            out, n, dt = ocr_file(r["path"])
            print("    -> %s  (%.0fs)" % (out.name, dt))
        print("\nTODOS los escaneados procesados.")


if __name__ == "__main__":
    main()
