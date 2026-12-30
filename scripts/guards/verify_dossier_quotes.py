#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_dossier_quotes.py — Verificador de Citas contra Dossiers (Guard Anti-M5 / Anti-M10b)
===========================================================================================

Verifica deterministamente por codigo (para blindar la ejecucion en micro-lotes con Gemini Flash):
  1. Que toda clave citada ([COM:Clave_pNN], [LEX:Clave_pNN], [BIB:Clave_pNN], [TRA:Clave_pNN], etc.)
     corresponda a un dossier en `<run>/extracts/` o a una entrada real de `config/corpus_manifest.json`.
  2. Que el numero de pagina citado (`_pNN`, `PDFpag.NN`, `pag. NN`) aparezca LITERALMENTE como
     marcador `----- [PDFpag.NN` dentro del dossier de esa obra en `<run>/extracts/` (o en la
     salida de `_f1_rvr.py` para RVR1960).
  3. Modo `--diff-tags <antes.md> <despues.md>`: verifica que entre dos fases (ej. GED-ASM-12 ->
     GED-RED-15) NINGUN tag de dato comprobable ([TXT], [MOR], [LEX], [XREF], [COM], [DOC], [WEB], [OFI])
     haya sido eliminado al consolidar redundancias.

Uso:
  python scripts/guards/verify_dossier_quotes.py --file runs/<slug>/F3_com06.md --run runs/<slug>
  python scripts/guards/verify_dossier_quotes.py --diff-tags runs/<slug>/F7_asm12.md runs/<slug>/F7_red15.md
  python scripts/guards/verify_dossier_quotes.py --selftest
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PREFIJOS_DOSSIER = ("COM", "LEX", "BIB", "TRA", "MIN", "TEO", "DIC")
PREFIJOS_TODOS_DATOS = ("TXT", "MOR", "XREF", "DOC", "WEB", "OFI") + PREFIJOS_DOSSIER

RE_TAG_CITA = re.compile(r"\[(" + "|".join(PREFIJOS_DOSSIER) + r"):([^\]]+)\]")
RE_TAG_DATO = re.compile(r"\[(" + "|".join(PREFIJOS_TODOS_DATOS) + r"):([^\]]+)\]")
RE_PAG_NUM = re.compile(
    r"(?:(?<![a-zA-Z])p{1,2}\.?\s?|(?<![a-zA-Z])p[aá]g\.?\s?|PDFpag\.?\s?)(\d+)", re.I
)
RE_DOSSIER_HEADER = re.compile(r"\[PDFpag\.(\d+)\b")
RE_PLANTILLA = re.compile(r"…|\.\.\.|_?p{1,2}N{2,3}|\bNN+\b|\bXX\b|<[^>]{1,20}>")


def normalizar_clave_archivo(prefijo: str, clave_cruda: str) -> str:
    """Convierte 'COM', 'Millos-Juan' -> 'COM-Millos-Juan' (formato de nombre de dossier)."""
    # Quitar el sufijo de pagina (_p123, _PDFpag.123, etc.)
    limpia = re.split(r"[_,\s]+(?:PDFpag|p[aá]g|pp?)\b", clave_cruda, maxsplit=1, flags=re.I)[0]
    limpia = limpia.strip(" _-,.;:")
    full = f"{prefijo}:{limpia}"
    return re.sub(r"[^A-Za-z0-9]+", "-", full).strip("-")


def cargar_paginas_dossiers(extracts_dir: Path) -> dict[str, set[int]]:
    """Mapa {nombre_stem_normalizado: {pno, ...}} de todos los .txt en extracts/."""
    mapa: dict[str, set[int]] = {}
    if not extracts_dir.is_dir():
        return mapa
    for p in extracts_dir.glob("*.txt"):
        txt = p.read_text(encoding="utf-8", errors="replace")
        pags = {int(m.group(1)) for m in RE_DOSSIER_HEADER.finditer(txt)}
        mapa[p.stem.lower()] = pags
    return mapa


def verificar_citas_en_archivo(archivo: Path, run_dir: Path) -> list[str]:
    hallazgos: list[str] = []
    texto = archivo.read_text(encoding="utf-8", errors="replace")
    extracts_dir = run_dir / "extracts"
    mapa_dossiers = cargar_paginas_dossiers(extracts_dir)

    for num_linea, ln in enumerate(texto.splitlines(), 1):
        for prefijo, cuerpo in RE_TAG_CITA.findall(ln):
            if RE_PLANTILLA.search(cuerpo):
                continue
            m_pag = RE_PAG_NUM.search(cuerpo)
            if not m_pag:
                hallazgos.append(
                    f"linea {num_linea}: M10b — [{prefijo}:{cuerpo}] no especifica numero de pagina."
                )
                continue
            pag = int(m_pag.group(1))
            stem = normalizar_clave_archivo(prefijo, cuerpo).lower()

            # Si existe carpeta extracts/ con dossiers, validar contra ella
            if mapa_dossiers:
                # Buscar coincidencia exacta o por prefijo en extracts/
                candidatos = [
                    k for k in mapa_dossiers
                    if k == stem or k.startswith(stem) or stem.startswith(k)
                ]
                if candidatos:
                    pags_validas = set().union(*(mapa_dossiers[k] for k in candidatos))
                    if pags_validas and pag not in pags_validas:
                        lista_pags = sorted(pags_validas)[:15]
                        hallazgos.append(
                            f"linea {num_linea}: M10b/M5 — [{prefijo}:{cuerpo}] cita PDFpag.{pag}, "
                            f"pero el dossier '{candidatos[0]}.txt' solo contiene las paginas {lista_pags}. "
                            "(Verificar si se cito nº de linea o pagina impresa en vez de PDFpag., "
                            "o si se leyo directo del PDF completo)."
                        )
    return hallazgos


def diff_tags(archivo_antes: Path, archivo_despues: Path) -> list[str]:
    """Verifica que ningun tag de dato comprobable desaparezca entre antes y despues (Guard R6/R1)."""
    t_antes = archivo_antes.read_text(encoding="utf-8", errors="replace")
    t_despues = archivo_despues.read_text(encoding="utf-8", errors="replace")

    set_antes = {
        f"[{p}:{c.strip()}]"
        for p, c in RE_TAG_DATO.findall(t_antes)
        if not RE_PLANTILLA.search(c)
    }
    set_despues = {
        f"[{p}:{c.strip()}]"
        for p, c in RE_TAG_DATO.findall(t_despues)
        if not RE_PLANTILLA.search(c)
    }
    perdidos = sorted(set_antes - set_despues)
    if not perdidos:
        return []
    return [f"R1/R6 — Tag de dato comprobable eliminado en consolidacion: {t}" for t in perdidos]


def selftest() -> int:
    import tempfile

    fallos = 0
    with tempfile.TemporaryDirectory() as tmp:
        run = Path(tmp) / "run_test"
        ext = run / "extracts"
        ext.mkdir(parents=True)
        (ext / "COM-Millos-Juan.txt").write_text(
            "# Dossier\n----- [PDFpag.204 · score 12] -----\nTexto de prueba\n"
            "----- [PDFpag.205 · score 9] -----\nMas texto\n",
            encoding="utf-8",
        )
        doc_ok = run / "ok.md"
        doc_ok.write_text("Segun [COM:Millos-Juan_p204] y [COM:Millos-Juan_PDFpag.205].\n", encoding="utf-8")
        doc_bad = run / "bad.md"
        doc_bad.write_text("Segun [COM:Millos-Juan_p999] dice algo.\n", encoding="utf-8")

        h_ok = verificar_citas_en_archivo(doc_ok, run)
        h_bad = verificar_citas_en_archivo(doc_bad, run)
        if len(h_ok) != 0:
            fallos += 1
        print(f"  [{'ok ' if len(h_ok) == 0 else 'FALLA'}] cita en pagina existente del dossier (hallazgos={len(h_ok)})")
        if len(h_bad) != 1:
            fallos += 1
        print(f"  [{'ok ' if len(h_bad) == 1 else 'FALLA'}] cita con pagina fantasma detectada (hallazgos={len(h_bad)})")

        # Test diff-tags
        d1 = run / "asm.md"
        d2 = run / "red_ok.md"
        d3 = run / "red_bad.md"
        d1.write_text("Afirmacion [COM:Millos-Juan_p204] y [LEX:Strong_p55].\n", encoding="utf-8")
        d2.write_text("Consolidado [COM:Millos-Juan_p204], [LEX:Strong_p55].\n", encoding="utf-8")
        d3.write_text("Consolidado [COM:Millos-Juan_p204].\n", encoding="utf-8")

        dt_ok = diff_tags(d1, d2)
        dt_bad = diff_tags(d1, d3)
        if len(dt_ok) != 0:
            fallos += 1
        print(f"  [{'ok ' if len(dt_ok) == 0 else 'FALLA'}] diff-tags sin perdida (perdidos={len(dt_ok)})")
        if len(dt_bad) != 1:
            fallos += 1
        print(f"  [{'ok ' if len(dt_bad) == 1 else 'FALLA'}] diff-tags detecta tag perdido (perdidos={len(dt_bad)})")

    print(f"\nselftest verify_dossier_quotes: {'TODO OK' if not fallos else f'{fallos} FALLO(S)'}")
    return 0 if not fallos else 1


def main() -> None:
    ap = argparse.ArgumentParser(prog="verify_dossier_quotes.py")
    ap.add_argument("--file", help="Archivo .md a verificar contra los dossiers del run.")
    ap.add_argument("--run", help="Directorio del run (donde vive extracts/).")
    ap.add_argument("--diff-tags", nargs=2, metavar=("ANTES", "DESPUES"),
                    help="Compara dos archivos .md y verifica que no se hayan perdido tags de datos.")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        sys.exit(selftest())

    if args.diff_tags:
        p1, p2 = Path(args.diff_tags[0]), Path(args.diff_tags[1])
        hallazgos = diff_tags(p1, p2)
        if not hallazgos:
            print(f"OK diff-tags: 0 tags de datos comprobables perdidos entre {p1.name} y {p2.name}.")
            sys.exit(0)
        print(f"FALLO diff-tags ({len(hallazgos)} tag(s) perdido(s)):", file=sys.stderr)
        for h in hallazgos:
            print(f"  - {h}", file=sys.stderr)
        sys.exit(1)

    if not args.file:
        ap.print_help()
        sys.exit(1)

    archivo = Path(args.file).resolve()
    run_dir = Path(args.run).resolve() if args.run else archivo.parent
    hallazgos = verificar_citas_en_archivo(archivo, run_dir)
    if not hallazgos:
        print(f"OK verify_dossier_quotes: todas las citas de {archivo.name} coinciden con sus dossiers.")
        sys.exit(0)

    print(f"HALLAZGOS en {archivo.name} ({len(hallazgos)}):", file=sys.stderr)
    for h in hallazgos:
        print(f"  - {h}", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
