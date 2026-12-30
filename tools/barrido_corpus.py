#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
barrido_corpus.py — Barrido Rico Multi-Ancla Parametrizado (SK-BAR-001)
=======================================================================

Evita que GED-COR-01 o GED-COM-06 (corriendo en Gemini Flash) tengan que programar un script
desde cero en cada run o leer PDFs gigantes dentro de su ventana de contexto.

Uso desde el Orquestador o GED-COR-01:
  python tools/barrido_corpus.py --run runs/<slug> --libro "Juan" \
      --refs "21:15-19" "18:15-27" \
      --terminos "apacienta" "pastorea" "corderos" "ovejas" "me amas" \
      --griego "ἀγαπ" "φιλε" "βόσκ" "ποιμαίν" \
      --strongs "25" "5368" "1006" "4165" "721" "4263" \
      --vine "AMAR" "AMOR" "APACENTAR" "PASTOR" "CORDERO" "OVEJA" \
      --incluir-intros

Produce en `<run>/extracts/`:
  - Un archivo `<CLAVE-CITA>.txt` por cada obra del manifiesto con material relevante,
    con marcadores literales `----- [PDFpag.NN · score SS] -----` y contexto circundante (±1 pagina
    opcional con `--contexto 1`).
  - `_summary.json` con el inventario completo de dossiers generados, tier, paginas y ruta.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parent.parent
MASTER = ROOT if (ROOT / "corpus").exists() else ROOT.parent.parent
CORPUS = MASTER / "corpus"
MANIFEST = MASTER / "config" / "corpus_manifest.json"


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def cargar_manifiesto() -> list[dict]:
    if not MANIFEST.is_file():
        sys.exit(f"ERROR: no se encontro el manifiesto en {MANIFEST}")
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return data.get("corpus", [])


def obra_cubre_libro(entry: dict, libro_query: str) -> bool:
    """Determina si una entrada del manifiesto es pertinente para el libro en estudio."""
    cat = (entry.get("categoria") or "").lower()
    tipo = (entry.get("tipo") or "").lower()
    alcance = _fold(entry.get("alcance") or "")
    obra = _fold(entry.get("obra") or "")
    archivo = _fold(entry.get("archivo") or "")
    libro_f = _fold(libro_query)

    # Diccionarios, lexicos y biblias generales siempre entran
    if cat in ("diccionarios", "biblias", "analisis-culturales"):
        return True
    if any(k in alcance for k in ("toda la biblia", "at y nt", "nt", "at", "general", "verificar")):
        # Si es comentario especifico de otro libro, filtrarlo por nombre de archivo
        pass
    if libro_f in alcance or libro_f in obra or libro_f in archivo:
        return True
    # Comentarios generales a todo el NT/AT o toda la Biblia
    if any(k in archivo for k in ("robertson", "barclay", "mcdonald", "wiersbe", "trenchard",
                                  "ilustrado", "padres", "contexto cultural", "zondervan",
                                  "peake", "jamieson", "matthew henry", " Siglo XXI".lower())):
        return True
    return False


def barrer_pdf(pdf_path: Path, re_ref: re.Pattern | None, re_term: re.Pattern | None,
               re_grk: re.Pattern | None, modo: str, max_bloques: int = 14,
               incluir_intros: bool = False) -> list[tuple[int, int, str]]:
    try:
        doc = fitz.open(pdf_path)
    except Exception:
        return []
    kept: list[tuple[int, int, str]] = []
    try:
        if doc.needs_pass:
            doc.authenticate("")
        n_pag = len(doc)
        for i in range(n_pag):
            t = doc[i].get_text("text") or ""
            if not t.strip():
                continue
            a = len(re_ref.findall(t)) if re_ref else 0
            d = len(re_term.findall(t)) if re_term else 0
            g = len(re_grk.findall(t)) if re_grk else 0

            if modo in ("STRONG", "VINE"):
                if a > 0 and (g > 0 or d > 0 or re_grk is None):
                    kept.append((i + 1, 3 * a + 2 * g + d, t))
            else:
                if a > 0 and (d >= 1 or g >= 1 or re_term is None):
                    kept.append((i + 1, 3 * a + d + 2 * g, t))
                elif incluir_intros and i < min(25, n_pag) and d >= 2:
                    kept.append((i + 1, d + 1, t))
    finally:
        doc.close()

    if not kept:
        return []
    kept_top = sorted(kept, key=lambda x: x[1], reverse=True)[:max_bloques]
    kept_top.sort(key=lambda x: x[0])
    return kept_top


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(description="SK-BAR-001: Barrido rico multi-ancla del corpus.")
    ap.add_argument("--run", required=True, help="Directorio del run activo (ej. runs/juan-21-15-17).")
    ap.add_argument("--libro", required=True, help="Nombre del libro biblico (ej. Juan, Galatas, Romanos).")
    ap.add_argument("--refs", nargs="+", required=True,
                    help="Patrones de capitulo:versiculo (ej. '21[:.,]\\s?(1[5-9])' o '21:15').")
    ap.add_argument("--terminos", nargs="*", default=[],
                    help="Palabras/frases distintivas en espanol.")
    ap.add_argument("--griego", nargs="*", default=[],
                    help="Raices/lemas en griego o hebreo.")
    ap.add_argument("--strongs", nargs="*", default=[],
                    help="Numeros Strong sin G/H (ej. 25 5368 1006).")
    ap.add_argument("--vine", nargs="*", default=[],
                    help="Encabezados en español para buscar en Vine (ej. AMAR PASTOR OVEJA).")
    ap.add_argument("--max-bloques", type=int, default=14,
                    help="Maximo de paginas por dossier (por defecto 14, ideal para micro-lotes Flash).")
    ap.add_argument("--incluir-intros", action="store_true",
                    help="Incluye paginas iniciales de introduccion de comentarios del libro.")
    args = ap.parse_args()

    run_dir = Path(args.run).resolve()
    out_dir = run_dir / "extracts"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Compilar expresiones regulares
    ref_pats = []
    for r in args.refs:
        if ":" in r and "[" not in r:
            cap, ver = r.split(":", 1)
            ref_pats.append(rf"\b{re.escape(cap)}[:.,]\s?{re.escape(ver)}\b")
        else:
            ref_pats.append(r)
    re_ref = re.compile("|".join(ref_pats), re.I)

    re_term = re.compile("|".join(re.escape(t) if not any(c in t for c in "[]()?+*|") else t
                                  for t in args.terminos), re.I) if args.terminos else None
    re_grk = re.compile("|".join(args.griego), re.I) if args.griego else None
    re_strong = re.compile(r"\b(" + "|".join(re.escape(s) for s in args.strongs) + r")\b") if args.strongs else None
    re_vine = re.compile("|".join(rf"\b{re.escape(v)}" for v in args.vine), re.I) if args.vine else None

    entradas = cargar_manifiesto()
    candidatas = [
        e for e in entradas
        if e.get("legibilidad") in ("texto", "texto-ocr") and obra_cubre_libro(e, args.libro)
    ]

    summary = []
    vistas = set()

    for e in candidatas:
        rel_path = e["path"]
        if rel_path.startswith("corpus/"):
            rel_path = rel_path[7:]
        pdf_path = CORPUS / rel_path
        if not pdf_path.is_file():
            continue

        clave = e.get("clave_cita") or Path(rel_path).stem
        if clave == "[VERIFICAR]":
            clave = f"{e.get('categoria', 'COR').upper()[:3]}:{Path(rel_path).stem[:32]}"
        if (clave, pdf_path.name) in vistas:
            continue
        vistas.add((clave, pdf_path.name))

        nombre_low = pdf_path.name.lower()
        if "strong" in nombre_low and re_strong:
            kept = barrer_pdf(pdf_path, re_strong, re_term, re_grk, "STRONG", args.max_bloques)
            etiqueta = "STRONG"
        elif "vine" in nombre_low and re_vine:
            kept = barrer_pdf(pdf_path, re_vine, re_term, re_grk, "VINE", args.max_bloques)
            etiqueta = "VINE"
        else:
            kept = barrer_pdf(pdf_path, re_ref, re_term, re_grk, args.libro,
                              args.max_bloques, args.incluir_intros)
            etiqueta = args.libro

        if not kept:
            continue

        ck = re.sub(r"[^A-Za-z0-9]+", "-", clave).strip("-")
        lines = [
            f"# Dossier SK-BAR-001 — {clave}",
            f"> objetivo: {etiqueta} · tier: {e.get('tier', 'T2')} · fuente: {rel_path}",
            f"> bloques: {len(kept)} · (página FÍSICA del PDF; citar este nº literal como _pNN o PDFpag.NN)",
            "",
        ]
        for pno, sc, t in kept:
            lines.append(f"\n----- [PDFpag.{pno} · score {sc}] -----")
            lines.append(t.strip())

        out_file = out_dir / f"{ck}.txt"
        out_file.write_text("\n".join(lines), encoding="utf-8")
        summary.append({
            "clave_cita": clave,
            "dossier": out_file.name,
            "tier": e.get("tier", "T2"),
            "categoria": e.get("categoria"),
            "bloques": len(kept),
            "paginas_pdf": [pno for pno, _, _ in kept],
            "path": rel_path,
        })
        print(f"  [OK] {clave:<36} ({e.get('tier','T2')}) -> {len(kept):2d} bloques | {out_file.name}")

    (out_dir / "_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nBarrido completado: {len(summary)} dossiers escritos en {out_dir}")


if __name__ == "__main__":
    main()
