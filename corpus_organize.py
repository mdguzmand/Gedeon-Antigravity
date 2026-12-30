#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Organiza la biblioteca corpus/ de GEDEON.

Dos operaciones:
  1) DEDUP por hash (sha256): dentro de archivos de igual tamaño, confirma duplicados
     byte-identicos y borra los sobrantes conservando UNA copia (la de ruta mas profunda).
  2) REUBICACION en 4 categorias (minusculas), preservando las series como subcarpetas:
        biblias/  comentarios/  diccionarios/  analisis-culturales/
     Reglas (segun decision del operador): gramaticas -> diccionarios;
     hermeneutica/predicacion/teologia -> comentarios; trasfondo/antecedentes -> analisis-culturales.

Uso:
  python corpus_organize.py           # SIMULACION (dry-run): no cambia nada, escribe el plan
  python corpus_organize.py --apply   # ejecuta de verdad
"""
import sys, hashlib, unicodedata, shutil
from pathlib import Path
from collections import defaultdict

CORPUS = Path(__file__).resolve().parent / "corpus"
APPLY = "--apply" in sys.argv
PLAN = CORPUS.parent / "corpus_organize_plan.txt"

WRAPPERS = {"comentarios", "biblias de estudio", "corpus", "diversos comentarios"}
SERIES_MAP = {
    "comentario-andamio": "andamio", "andamio": "andamio",
    "comentario-nvi": "nvi", "nvi": "nvi",
    "comentario-zondervan": "zondervan", "zondervan": "zondervan",
    "comentario-al-texto-hebreo-keil-delitzsch": "keil-delitzsch",
    "comentarios-samuel-perez-millos-pagan": "millos",
    "comentarios-wiersbe-w-warren": "wiersbe",
    "comentarios-macarthur": "macarthur",
    "comentarios-nigtc": "nigtc",
    "comentarios-swindoll": "swindoll",
    "baker": "baker", "beacon": "beacon",
    "biblia-comentada-por-los-padres-de-la-iglesia": "padres-de-la-iglesia",
    "biblioteca-teologica-ed-vida": "biblioteca-teologica-vida",
}


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    out = "".join(c if c.isalnum() else "-" for c in s)
    while "--" in out:
        out = out.replace("--", "-")
    return out.strip("-")


def sha256(p, buf=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(buf), b""):
            h.update(chunk)
    return h.hexdigest()


def categorize(p):
    rel = str(p.relative_to(CORPUS)).lower()
    reln = rel.replace("_", " ").replace("-", " ")  # normaliza separadores para keywords
    name = p.name.lower()
    parent = p.parent.name.lower()

    if any(k in reln for k in ["diccionario", "gramatica", "curso de griego", "wallace",
                               "lexico", "concordancia", "holm@n", "holman"]):
        cat = "diccionarios"
    elif "padres de la iglesia" in reln:
        cat = "comentarios"
    elif (parent == "biblias de estudio" or name.startswith("biblia")
          or "biblia de estudio" in reln
          or "interlineal" in reln or "septuaginta" in reln or "nbla" in name):
        cat = "biblias"
    elif any(k in reln for k in ["contexto cultural", "antecedentes",
                                 "trasfondo", "mesopotamia", "arqueolog"]):
        cat = "analisis-culturales"
    else:
        cat = "comentarios"

    # serie: override por nombre de archivo, luego por carpeta padre
    series = None
    if "keil" in name:
        series = "keil-delitzsch"
    elif "millos" in name:
        series = "millos"
    elif "wiersbe" in name:
        series = "wiersbe"
    elif "macarthur" in name:
        series = "macarthur"
    elif parent not in WRAPPERS and p.parent != CORPUS:
        ps = slug(parent)
        series = SERIES_MAP.get(ps, ps)

    if series == "zondervan":
        cat = "analisis-culturales"
    if series == "padres-de-la-iglesia":
        cat = "comentarios"

    dest = (CORPUS / cat / series / p.name) if series else (CORPUS / cat / p.name)
    return cat, series, dest


def main():
    files = [p for p in CORPUS.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf"]

    # ---- 1) dedup por tamaño -> hash ----
    by_size = defaultdict(list)
    for p in files:
        by_size[p.stat().st_size].append(p)

    to_delete = []   # (borrar, conservar)
    for size, group in by_size.items():
        if len(group) < 2:
            continue
        by_hash = defaultdict(list)
        for p in group:
            by_hash[sha256(p)].append(p)
        for gp in by_hash.values():
            if len(gp) < 2:
                continue
            gp.sort(key=lambda x: (len(x.parts), len(x.name), str(x)), reverse=True)
            for d in gp[1:]:
                to_delete.append((d, gp[0]))

    del_set = {d for d, _ in to_delete}
    remaining = [p for p in files if p not in del_set]

    # ---- posibles duplicados (mismo nombre base, distinto tamaño) ----
    by_base = defaultdict(list)
    for p in remaining:
        base = slug(p.stem.replace("(1)", ""))
        by_base[base].append(p)
    posibles = {b: ps for b, ps in by_base.items()
                if len({pp.stat().st_size for pp in ps}) > 1 and len(ps) > 1}

    # ---- 2) plan de movimientos ----
    moves = []
    cat_counts = defaultdict(int)
    for p in remaining:
        cat, series, dest = categorize(p)
        cat_counts[cat] += 1
        if dest.resolve() != p.resolve():
            moves.append((p, dest))

    # ---- escribir plan ----
    space = sum(d.stat().st_size for d, _ in to_delete)
    with open(PLAN, "w", encoding="utf-8") as f:
        f.write("=== DUPLICADOS A BORRAR (idénticos por hash) ===\n")
        for d, k in sorted(to_delete, key=lambda x: str(x[0])):
            f.write("BORRAR : %s\n  keep : %s\n" % (d.relative_to(CORPUS), k.relative_to(CORPUS)))
        f.write("\n=== POSIBLES DUPLICADOS (mismo nombre, distinto tamaño — NO se borran) ===\n")
        for b, ps in sorted(posibles.items()):
            f.write("* %s\n" % b)
            for pp in ps:
                f.write("    %8.1f MB  %s\n" % (pp.stat().st_size / 1e6, pp.relative_to(CORPUS)))
        f.write("\n=== MOVIMIENTOS ===\n")
        for s, d in sorted(moves, key=lambda x: str(x[1])):
            f.write("%s\n   -> %s\n" % (s.relative_to(CORPUS), d.relative_to(CORPUS)))

    # ---- resumen ----
    print("MODO:", "APPLY (ejecutando)" if APPLY else "DRY-RUN (simulación)")
    print("Archivos .pdf totales :", len(files))
    print("Duplicados a borrar   :", len(to_delete), "(%.2f GB)" % (space / 1e9))
    print("Posibles dups (revisar):", len(posibles))
    print("Movimientos planificados:", len(moves))
    print("Conteo por categoría  :", dict(cat_counts))
    print("Plan completo escrito en:", PLAN)

    if not APPLY:
        print("\n(SIMULACIÓN — no se cambió nada. Re-ejecuta con --apply para aplicar.)")
        return

    # ---- aplicar ----
    for d, _ in to_delete:
        d.unlink()
    for s, d in moves:
        d.parent.mkdir(parents=True, exist_ok=True)
        if d.exists():
            d = d.with_name(d.stem + "__dup" + d.suffix)
        shutil.move(str(s), str(d))
    # limpiar carpetas vacías
    for _ in range(6):
        for p in sorted(CORPUS.rglob("*"), key=lambda x: len(x.parts), reverse=True):
            if p.is_dir() and not any(p.iterdir()):
                p.rmdir()
    print("APLICADO: %d borrados, %d movidos." % (len(to_delete), len(moves)))


if __name__ == "__main__":
    main()
