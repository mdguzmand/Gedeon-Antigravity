#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_provenance_tags.py — auditor PostToolUse de procedencia para GEDEON 1.0 en Antigravity
=============================================================================================

Revisa el archivo .md que un agente acaba de escribir y avisa de tres cosas que el
verificador (GED-VER-13 / SK-VFY-001) castigaria mas tarde en F7:

  A. `[INT: ...]` SIN `datos:` -> interpretacion sin ancla al dato comprobable.
     Es la Regla 3 y el modo de fallo M1 (eisegesis).
  B. cita de fuente SIN pagina (`[COM:Autor]` en vez de `[COM:Autor_p93]`) -> modo M10b.
     La pagina citable es la del dossier/PDF; jamas el numero de linea del extracto.
  C. saturacion de `[VERIFICAR]` -> modo M10. Un entregable saturado es un DEFECTO de
     resolucion, no rigor.

ES UN AVISO, NO UN GATE. Sale con 0 salvo que se invoque con `--strict`, y por una razon
de arquitectura: el gate de procedencia es GED-VER-13 sobre el borrador TERMINADO. Un
borrador a medias legitimamente tiene tags sin cerrar, y bloquear cada escritura intermedia
convertiria al hook en un redactor — exactamente lo que la arquitectura prohibe
("el verificador no redacta"). El hook adelanta la senal; el veredicto sigue siendo de F7.

Uso:
  (como hook PostToolUse: recibe el payload por stdin)
  python scripts/guards/check_provenance_tags.py --file runs/x/F3_lex.md    # manual
  python scripts/guards/check_provenance_tags.py --file ... --strict        # exit 1 si hay hallazgos
  python scripts/guards/check_provenance_tags.py --selftest

Solo stdlib.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Prefijos de procedencia de GEDEON. OJO: la lista completa importa — un gate que
# desconoce un prefijo no lo reprueba, lo hace DESAPARECER del recuento (bug detectado
# en el run de consolidacion con el prefijo MIN).
PREFIJOS_FUENTE = ("COM", "LEX", "BIB", "MIN", "TEO", "DIC", "WEB", "OFI")
PREFIJOS_DATO = ("TXT", "MOR", "XREF", "DOC") + PREFIJOS_FUENTE

# Solo se audita una INSTANCIA de tag, no la MENCION del tag. `[INT]` a secas, en una
# tabla de convenciones o en prosa ("cada afirmacion va como [INT]"), no es una afirmacion
# sin ancla: es el nombre del tag. La instancia real siempre lleva dos puntos: `[INT: ...]`.
# Se admite UN nivel de corchetes anidados, porque el ancla real vive dentro del tag:
# `[INT: ... | datos: [TXT:Ef2:13] | movimiento: ...]`. Sin el anidamiento, la expresion
# cerraba en el primer `]` interno y daba por no-anclada una afirmacion que SI lo estaba.
RE_INT = re.compile(r"\[INT:(?:[^\[\]]|\[[^\[\]]*\])*\]", re.S)

# Las plantillas de la seccion de convenciones de cada working doc
# (`[INT: … | datos: … ]`, `[INT: afirmacion | datos | movimiento]`, `[LEX:Strong/Vine_pNN]`)
# describen el FORMATO: no afirman ni citan nada.
# `_?p{1,2}N{2,3}` cubre el marcador de pagina en blanco (`_pNN`, `_ppNNN`): ahi la `N`
# va pegada a la `p`, asi que `\bNN\b` no la ve.
RE_PLANTILLA = re.compile(
    r"…|\.\.\.|_?p{1,2}N{2,3}|\bNN+\b|\bXX\b|<[^>]{1,20}>|\|\s*datos\s*\|"
)

# El auditor mira WORKING DOCS, no la constitucion ni las plantillas. Los canonicos
# MENCIONAN los tags y la palabra [VERIFICAR] para definirlos: auditarlos produce puro
# ruido (y, peor, acusa a SOUL.md de saturacion de [VERIFICAR]).
CANONICOS = {
    "soul.md", "system_prompt.md", "identity.md", "pipelines.md", "provenance_rules.md",
    "glosario.md", "agents.md", "skills_registry.md", "tools.md", "activation_protocol.md",
    "skill.md", "readme.md", "handoff.md", "migracion_antigravity.md",
    "manifiesto_reglas_y_areas.md", "parche_pipeline_devocional.md",
    "parche_pipeline_evaluacion_sermon.md", "parche_modo_hc_y_menu.md",
}
DIRS_EXCLUIDOS = ("/.agents/", "/agents/", "/skills/", "/config/", "/scripts/")
RE_FUENTE = re.compile(r"\[(" + "|".join(PREFIJOS_FUENTE) + r"):([^\]]+)\]")
# El marcador de pagina puede venir pegado a un guion bajo (`_p93`, `_pag. 1180`), por lo
# que NO sirve `\b` como frontera: el guion bajo es caracter de palabra y la anula. Se usa
# un lookbehind de "no letra" para aceptar tanto `_p93` como ` pag. 1180`.
RE_PAGINA = re.compile(
    r"((?<![a-zA-Z])p{1,2}\.?\s?\d|(?<![a-zA-Z])p[aá]g\.?\s?\d|PDFpag\.?\s?\d)", re.I
)
RE_VERIFICAR = re.compile(r"\[VERIFICAR\]")

CLAVES_RUTA = {
    "targetfile", "target_file", "file_path", "filepath", "path", "file",
    "abspath", "absolutepath", "absolute_path", "filename",
}


def buscar_ruta(obj, profundidad: int = 0):
    if profundidad > 8:
        return None
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and k.lower().replace("-", "_") in CLAVES_RUTA:
                if isinstance(v, str) and v.strip():
                    return v.strip()
        for v in obj.values():
            r = buscar_ruta(v, profundidad + 1)
            if r:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = buscar_ruta(v, profundidad + 1)
            if r:
                return r
    return None


def omitir(p: Path) -> bool:
    """True si el archivo es canonico, plantilla o scaffolding: no es un working doc."""
    nombre = p.name.lower()
    if nombre in CANONICOS:
        return True
    if "plantilla" in nombre or nombre.endswith(".v1.md"):
        return True
    ruta = "/" + p.as_posix().lower().strip("/") + "/"
    return any(d in ruta for d in DIRS_EXCLUIDOS)


def auditar(texto: str) -> list[str]:
    hallazgos: list[str] = []
    lineas = texto.splitlines()

    # A. [INT] sin ancla
    for i, ln in enumerate(lineas, 1):
        for tag in RE_INT.findall(ln):
            if RE_PLANTILLA.search(tag):
                continue  # plantilla de la seccion de convenciones, no una afirmacion
            if "datos:" not in tag:
                hallazgos.append(
                    f"linea {i}: M1/R3 — [INT] sin `datos:` que lo ancle -> {tag[:90]}"
                )

    # B. cita de fuente sin pagina
    for i, ln in enumerate(lineas, 1):
        for prefijo, cuerpo in RE_FUENTE.findall(ln):
            if prefijo in ("WEB", "OFI"):
                continue  # web/oficial se ancla con URL + fecha, no con pagina
            if RE_PLANTILLA.search(cuerpo):
                continue  # plantilla del formato de cita
            if not RE_PAGINA.search(cuerpo):
                hallazgos.append(
                    f"linea {i}: M10b — cita [{prefijo}:{cuerpo[:50]}] sin pagina del dossier/PDF"
                )

    # C. saturacion de [VERIFICAR]
    # Dos condiciones, no una: la proporcion sola delata documentos CORTOS con dos punteos
    # legitimos. Se exige volumen absoluto ademas de densidad.
    n = len(RE_VERIFICAR.findall(texto))
    utiles = max(1, len([ln for ln in lineas if ln.strip()]))
    if n >= 25 or (n >= 8 and n / utiles > 0.05):
        hallazgos.append(
            f"documento: M10 — {n} [VERIFICAR] en {utiles} lineas utiles. "
            "Antes de puntear hay que AGOTAR la resolucion (leer el PDF completo, OCR, "
            "web abierta/oficial, o sintesis fundamentada [INT]). Saturar es defecto, no rigor."
        )
    return hallazgos


def selftest() -> int:
    casos = [
        ("[INT: Pablo contrasta lejos/cerca | datos: [TXT:Ef2:13] | movimiento: lexico-contextual]", 0),
        ("[INT: el texto ensena X]", 1),
        ("Segun [COM:Millos-Galatas_p204] la clausula...", 0),
        ("Segun [COM:Millos-Galatas] la clausula...", 1),
        ("[MIN:Leeman-MembresiaIglesia_p93] funda la membresia", 0),
        ("[MIN:Leeman-MembresiaIglesia] funda la membresia", 1),
        ("[LEX:Strong-G5046_pag. 1180] teleios", 0),
        ("[WEB:https://ejemplo.org/x (2026-10-23)] postura oficial", 0),
        # corchetes anidados: el ancla vive DENTRO del tag
        ("[INT: 3:18 es [NEGATIVO-POSITIVO] | datos: [MOR:aor-pas] | movimiento: sintactico]", 0),
        # la seccion de convenciones de todo working doc: menciones y plantillas, no citas
        ("Cada afirmacion va como [INT: … | datos: … | movimiento: …]", 0),
        ("Formato: [INT: afirmacion | datos | movimiento]", 0),
        ("Convencion: los lexicos se citan [LEX:Strong/Strong-Conc/Vine_pNN]", 0),
        ("el tag [INT] apunta siempre a un dato comprobable", 0),
        # saturacion: 2 punteos en un doc corto NO es saturacion; 30 si
        ("linea util\n" * 36 + "[VERIFICAR] a\n[VERIFICAR] b", 0),
        ("\n".join(["[VERIFICAR] dato ausente"] * 30), 1),
    ]
    fallos = 0
    for texto, esperado in casos:
        got = len(auditar(texto))
        ok = (got > 0) == (esperado > 0)
        fallos += 0 if ok else 1
        etiqueta = texto.splitlines()[0][:62]
        print(f"  [{'ok ' if ok else 'FALLA'}] hallazgos={got} esperado{'>0' if esperado else '=0'}  {etiqueta}")

    print("  --- alcance (que archivos NO se auditan) ---")
    alcance = [
        ("runs/x/SOUL.md", True), ("runs/x/F3_lex04.md", False),
        ("runs/x/_f1_hc1_plantilla.md", True), ("GEDEON-1.0/skills/SK-BAR-001/SKILL.md", True),
        ("runs/x/F1_alcance_HC1.v1.md", True), ("runs/x/output/sermon.md", False),
    ]
    for rel, esperado in alcance:
        got = omitir(Path(rel))
        ok = got == esperado
        fallos += 0 if ok else 1
        print(f"  [{'ok ' if ok else 'FALLA'}] omitir={got!s:<5} esperado={esperado!s:<5} {rel}")

    print(f"\nselftest: {'TODO OK' if not fallos else f'{fallos} FALLO(S)'}")
    return 0 if not fallos else 1


def main() -> None:
    ap = argparse.ArgumentParser(prog="check_provenance_tags.py")
    ap.add_argument("--file", help="archivo a auditar (si no, se lee la ruta del payload en stdin)")
    ap.add_argument("--strict", action="store_true", help="exit 1 si hay hallazgos (por defecto solo avisa)")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        sys.exit(selftest())

    ruta_str = args.file
    es_hook = not bool(args.file)
    if not ruta_str:
        bruto = sys.stdin.read() if not sys.stdin.isatty() else ""
        if not bruto.strip():
            if es_hook:
                print("{}")
            sys.exit(0)
        try:
            ruta_str = buscar_ruta(json.loads(bruto))
        except json.JSONDecodeError:
            if es_hook:
                print("{}")
            sys.exit(0)
    if not ruta_str:
        if es_hook:
            print("{}")
        sys.exit(0)

    p = Path(ruta_str)
    if p.suffix.lower() not in (".md", ".markdown", ".txt"):
        if es_hook:
            print("{}")
        sys.exit(0)
    if omitir(p):
        if es_hook:
            print("{}")
        sys.exit(0)
    try:
        texto = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        if es_hook:
            print("{}")
        sys.exit(0)

    hallazgos = auditar(texto)
    if not hallazgos:
        if es_hook:
            print("{}")
        sys.exit(0)

    print(f"AVISO de procedencia en {p} ({len(hallazgos)} hallazgo(s)):", file=sys.stderr)
    for h in hallazgos[:40]:
        print(f"  - {h}", file=sys.stderr)
    if len(hallazgos) > 40:
        print(f"  ... y {len(hallazgos) - 40} mas", file=sys.stderr)
    print("  (aviso temprano; el gate formal es GED-VER-13 / SK-VFY-001 en F7)", file=sys.stderr)
    if es_hook:
        print("{}")
    sys.exit(1 if args.strict else 0)


if __name__ == "__main__":
    main()
