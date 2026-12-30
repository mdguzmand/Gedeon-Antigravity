#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
context_budget.py — Pre-Evaluador y Proyectador de Peso de Tarea (GEDEON 1.0)
=============================================================================

Calcula ANTES de lanzar una fase (F1-F7) o un agente el peso en bytes y tokens
proyectados de las entradas de trabajo en `runs/<slug>/`, lo cruza con el consumo
actual de la ventana de contexto de la sesion activa (limite 1,048,576 tokens) y
emite un Plan de Despacho determinista:

  - `DIRECTO_O_SUBAGENTE_UNICO`: tarea ligera (<= 38,000 tokens de entrada y <= 5 dossiers).
  - `SUBAGENTE_AISLADO_OBLIGATORIO`: tarea mediana o sesion en >45%; prohibido procesar en Host,
    obligatorio delegar con `invoke_subagent` (que abre su propia ventana limpia de 1M tokens).
  - `MICRO_LOTES_SUBAGENTES`: tarea pesada (> 38,000 tokens de entrada o > 5 dossiers);
    divide automaticamente los archivos de `extracts/` o `working_docs/` en N lotes balanceados
    (`Lote 1`, `Lote 2`, ...) listos para despachar a subagentes.
  - `FRENO_COMPACTAR_AHORA`: la sesion del Host supera el umbral seguro para seguir acumulando
    rondas de orquestacion; ordena guardar snapshot y pedir `/compact` al operador.

Uso:
  python tools/context_budget.py --run runs/<slug> --fase F3
  python tools/context_budget.py --run runs/<slug> --fase F3 --agente GED-COM-06
  python tools/context_budget.py --run runs/<slug> --fase F7 --json
  python tools/context_budget.py --selftest

Solo stdlib.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "guards"))

try:
    from context_budget_guard import (  # type: ignore
        CHARS_PER_TOKEN,
        MAX_CONTEXT_TOKENS,
        UMBRAL_AMARILLO,
        UMBRAL_NARANJA,
        UMBRAL_ROJO,
        encontrar_transcript_mas_reciente,
        estimar_tokens_transcript,
    )
except ImportError:
    MAX_CONTEXT_TOKENS = 1_048_576
    CHARS_PER_TOKEN = 3.6
    UMBRAL_AMARILLO = int(MAX_CONTEXT_TOKENS * 0.45)
    UMBRAL_NARANJA = int(MAX_CONTEXT_TOKENS * 0.68)
    UMBRAL_ROJO = int(MAX_CONTEXT_TOKENS * 0.82)

    def encontrar_transcript_mas_reciente() -> Path | None:
        return None

    def estimar_tokens_transcript(ruta: Path | None) -> dict:
        return {
            "encontrado": False,
            "ruta": None,
            "bytes": 0,
            "pasos": 0,
            "tokens_estimados": 18_000,
            "porcentaje": 1.7,
            "nivel": "VERDE",
        }


# Limites por lote para subagentes (evita fatiga de atencion y saturacion)
DEFAULT_MAX_TOKENS_POR_LOTE = 38_000
DEFAULT_MAX_ARCHIVOS_POR_LOTE = 4

#Palabras clave en nombres de dossiers para distinguir Lexicos (T1) de Comentarios/Teologia (T2/T3)
PISTAS_LEXICO = ("strong", "vine", "trench", "lexico", "diccionario", "interlineal", "at-interlineal", "nt-interlineal")


def medir_archivo(p: Path) -> dict:
    try:
        b = p.stat().st_size
    except OSError:
        b = 0
    return {
        "nombre": p.name,
        "ruta": p.as_posix(),
        "bytes": b,
        "kb": round(b / 1024.0, 1),
        "tokens_est": max(1, int(b / CHARS_PER_TOKEN)),
    }


def recolectar_entradas_fase(run_dir: Path, fase: str, agente: str | None = None) -> list[dict]:
    """Identifica los archivos de entrada que la fase o agente necesita leer."""
    fase_u = fase.upper().strip()
    ag_u = (agente or "").upper().strip()
    archivos: list[Path] = []

    extracts_dir = run_dir / "extracts"
    working_dir = run_dir / "ssot" / "working_docs"

    def agregar_glob(base: Path, patron: str) -> None:
        if base.is_dir():
            for p in sorted(base.glob(patron)):
                if p.is_file() and p not in archivos:
                    archivos.append(p)

    if fase_u == "F1":
        agregar_glob(run_dir, "F1*.md")
        agregar_glob(run_dir, "_f1*.md")
        agregar_glob(working_dir, "f1*.md")
    elif fase_u == "F2":
        if (run_dir / "config" / "corpus_manifest.json").is_file():
            archivos.append(run_dir / "config" / "corpus_manifest.json")
        agregar_glob(run_dir, "F2*.json")
        agregar_glob(run_dir, "F2*.md")
        agregar_glob(extracts_dir, "*.md")
    elif fase_u == "F3":
        agregar_glob(run_dir, "F1*.md")
        agregar_glob(run_dir, "F2*.json")
        agregar_glob(run_dir, "F2*.md")
        if extract_files := sorted(extracts_dir.glob("*.md")) if extracts_dir.is_dir() else []:
            for p in extract_files:
                nom_low = p.name.lower()
                es_lex = any(k in nom_low for k in PISTAS_LEXICO)
                if "LEX-04" in ag_u and not es_lex:
                    continue
                if "COM-06" in ag_u and es_lex:
                    continue
                if p not in archivos:
                    archivos.append(p)
        if "COM-06" in ag_u:
            # El comparador tambien lee las salidas de los lentes 02-05
            agregar_glob(run_dir, "F3_*0[2345]*.md")
            agregar_glob(working_dir, "f3_*0[2345]*.md")
    elif fase_u == "F4":
        agregar_glob(run_dir, "F3*.md")
        agregar_glob(working_dir, "f3*.md")
    elif fase_u == "F5":
        agregar_glob(run_dir, "F4*.md")
        agregar_glob(run_dir, "*nucleo*.md")
        agregar_glob(working_dir, "f4*.md")
        agregar_glob(run_dir / "config" / "doctrinal", "*.md")
    elif fase_u == "F6":
        agregar_glob(run_dir, "F4*.md")
        agregar_glob(run_dir, "F5*.md")
        agregar_glob(working_dir, "f4*.md")
        agregar_glob(working_dir, "f5*.md")
    elif fase_u == "F7":
        for pref in ("F4*", "F5*", "F6*", "F7*"):
            agregar_glob(run_dir, f"{pref}.md")
            agregar_glob(working_dir, f"{pref.lower()}.md")
    else:
        # Si no especifica fase, mide todo extracts/ y working_docs/
        agregar_glob(extracts_dir, "*.md")
        agregar_glob(working_dir, "*.md")
        agregar_glob(run_dir, "F*.md")

    return [medir_archivo(p) for p in archivos]


def armar_micro_lotes(
    items: list[dict],
    max_tokens_lote: int = DEFAULT_MAX_TOKENS_POR_LOTE,
    max_archivos_lote: int = DEFAULT_MAX_ARCHIVOS_POR_LOTE,
) -> list[dict]:
    """Agrupa archivos en micro-lotes sin superar max_tokens_lote ni max_archivos_lote."""
    lotes: list[dict] = []
    actual_archivos: list[dict] = []
    actual_tokens = 0

    for it in items:
        t = it["tokens_est"]
        if actual_archivos and (
            actual_tokens + t > max_tokens_lote or len(actual_archivos) >= max_archivos_lote
        ):
            lotes.append(
                {
                    "lote": len(lotes) + 1,
                    "num_archivos": len(actual_archivos),
                    "tokens_entrada_est": actual_tokens,
                    "archivos": [a["nombre"] for a in actual_archivos],
                    "rutas": [a["ruta"] for a in actual_archivos],
                }
            )
            actual_archivos = []
            actual_tokens = 0

        actual_archivos.append(it)
        actual_tokens += t

    if actual_archivos:
        lotes.append(
            {
                "lote": len(lotes) + 1,
                "num_archivos": len(actual_archivos),
                "tokens_entrada_est": actual_tokens,
                "archivos": [a["nombre"] for a in actual_archivos],
                "rutas": [a["ruta"] for a in actual_archivos],
            }
        )

    return lotes


def proyectar_presupuesto(
    run_dir: Path,
    fase: str = "F3",
    agente: str | None = None,
    max_tokens_lote: int = DEFAULT_MAX_TOKENS_POR_LOTE,
    max_archivos_lote: int = DEFAULT_MAX_ARCHIVOS_POR_LOTE,
    info_sesion: dict | None = None,
) -> dict:
    if info_sesion is None:
        tr = encontrar_transcript_mas_reciente()
        info_sesion = estimar_tokens_transcript(tr)

    entradas = recolectar_entradas_fase(run_dir, fase, agente)
    tokens_entrada_total = sum(x["tokens_est"] for x in entradas)
    # Proyeccion de salida + razonamiento interno (~1.6x de la entrada o minimo 8,000 tokens)
    tokens_proceso_est = max(8_000, int(tokens_entrada_total * 1.6))

    tokens_sesion = info_sesion["tokens_estimados"]
    tokens_si_corre_en_host = tokens_sesion + tokens_entrada_total + tokens_proceso_est
    pct_si_corre_en_host = round((tokens_si_corre_en_host / MAX_CONTEXT_TOKENS) * 100.0, 1)

    # Costo en el Host si delega a subagentes (~3,500 tokens por subagente entre prompt y resumen)
    lotes = armar_micro_lotes(entradas, max_tokens_lote, max_archivos_lote)
    num_lotes = max(1, len(lotes))
    costo_host_delegado = num_lotes * 3_500
    tokens_si_delega = tokens_sesion + costo_host_delegado
    pct_si_delega = round((tokens_si_delega / MAX_CONTEXT_TOKENS) * 100.0, 1)

    # Decision de estrategia
    if tokens_sesion >= UMBRAL_ROJO or tokens_si_delega >= UMBRAL_ROJO:
        estrategia = "FRENO_COMPACTAR_AHORA"
        instruccion = (
            "ALTO: La sesion del Orquestador esta demasiado cerca del limite de 1,048,576 tokens. "
            "Guarda el estado actual en `runs/<slug>/` y pide al operador ejecutar `/compact` "
            "antes de despachar esta fase."
        )
    elif len(entradas) > max_archivos_lote or tokens_entrada_total > max_tokens_lote:
        estrategia = "MICRO_LOTES_SUBAGENTES"
        instruccion = (
            f"Peso proyectado alto ({tokens_entrada_total:,} tokens de entrada en {len(entradas)} archivos). "
            f"PROHIBIDO procesar en el Host o en un solo turno. Despacha {len(lotes)} micro-lotes "
            "usando `invoke_subagent` segun la tabla `lotes`."
        )
    elif tokens_entrada_total > 15_000 or tokens_sesion >= UMBRAL_AMARILLO or fase.upper() in ("F2", "F3", "F4", "F5", "F6", "F7"):
        estrategia = "SUBAGENTE_AISLADO_OBLIGATORIO"
        instruccion = (
            f"Delega esta tarea con `invoke_subagent` (1 lote de {len(entradas)} archivo(s), "
            f"~{tokens_entrada_total:,} tokens). El subagente usara su propia ventana limpia de 1M tokens "
            f"y el Host solo sumara ~3,500 tokens."
        )
    else:
        estrategia = "DIRECTO_O_SUBAGENTE_UNICO"
        instruccion = "Tarea liviana; puede ejecutarse en 1 subagente sin particionar."

    recomendar_compact = tokens_sesion >= UMBRAL_AMARILLO or tokens_si_delega >= UMBRAL_NARANJA

    return {
        "run": str(run_dir),
        "fase": fase.upper(),
        "agente": agente or "TODOS_FASE",
        "sesion_actual": {
            "tokens_estimados": tokens_sesion,
            "porcentaje": info_sesion["porcentaje"],
            "nivel": info_sesion["nivel"],
            "limite_maximo": MAX_CONTEXT_TOKENS,
        },
        "proyeccion_tarea": {
            "num_archivos_entrada": len(entradas),
            "tokens_entrada_total": tokens_entrada_total,
            "tokens_proceso_estimados": tokens_proceso_est,
            "tokens_host_si_ejecuta_directo": tokens_si_corre_en_host,
            "pct_host_si_ejecuta_directo": pct_si_corre_en_host,
            "tokens_host_si_delega_subagentes": tokens_si_delega,
            "pct_host_si_delega_subagentes": pct_si_delega,
        },
        "decision": {
            "estrategia": estrategia,
            "recomendar_compact_en_checkpoint": recomendar_compact,
            "num_lotes_recomendados": len(lotes),
            "instruccion_orquestador": instruccion,
        },
        "lotes": lotes,
    }


def imprimir_reporte_humano(rep: dict) -> None:
    s = rep["sesion_actual"]
    p = rep["proyeccion_tarea"]
    d = rep["decision"]

    print("=" * 74)
    print(f"GEDEON CONTEXT BUDGET — Pre-Evaluacion de Fase {rep['fase']} ({rep['agente']})")
    print("=" * 74)
    print(
        f"  Sesion activa (Host):  ~{s['tokens_estimados']:,} / {s['limite_maximo']:,} tokens "
        f"({s['porcentaje']}%) [{s['nivel']}]"
    )
    print(
        f"  Peso entradas ({p['num_archivos_entrada']} arch.): ~{p['tokens_entrada_total']:,} tokens "
        f"(+ ~{p['tokens_proceso_estimados']:,} tokens de elaboracion)"
    )
    print(
        f"  Impacto si corre en Host:      ~{p['tokens_host_si_ejecuta_directo']:,} tokens "
        f"({p['pct_host_si_ejecuta_directo']}%)"
    )
    print(
        f"  Impacto si delega (Subagentes): ~{p['tokens_host_si_delega_subagentes']:,} tokens "
        f"({p['pct_host_si_delega_subagentes']}%)"
    )
    print("-" * 74)
    print(f"  ESTRATEGIA: {d['estrategia']}")
    print(f"  ACCION:     {d['instruccion_orquestador']}")
    if d["recomendar_compact_en_checkpoint"]:
        print("  AVISO /compact: Recomendar al operador ejecutar `/compact` en el proximo checkpoint.")
    if rep["lotes"]:
        print("-" * 74)
        print(f"  PLAN DE MICRO-LOTES ({len(rep['lotes'])} lote(s)):")
        for l in rep["lotes"]:
            lista = ", ".join(l["archivos"])
            print(
                f"    - Lote {l['lote']} ({l['num_archivos']} arch., ~{l['tokens_entrada_est']:,} tok): {lista}"
            )
    print("=" * 74)


def selftest() -> int:
    import tempfile

    fallos = 0
    print("=== Selftest de tools/context_budget.py ===")
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = Path(tmp) / "runs" / "test-efesios"
        ext = run_dir / "extracts"
        ext.mkdir(parents=True)

        # Sembrar 9 dossiers de comentarios (~60 KB cada uno -> ~16,600 tokens c/u)
        for i in range(1, 10):
            (ext / f"comentario_{i:02d}.md").write_text("Cita textual extensa " * 3000, encoding="utf-8")

        # 1. Sesion verde + 9 dossiers pesados -> debe elegir MICRO_LOTES_SUBAGENTES
        sesion_verde = {"tokens_estimados": 100_000, "porcentaje": 9.5, "nivel": "VERDE"}
        r1 = proyectar_presupuesto(run_dir, "F3", "GED-COM-06", info_sesion=sesion_verde)
        ok1 = r1["decision"]["estrategia"] == "MICRO_LOTES_SUBAGENTES" and len(r1["lotes"]) >= 3
        fallos += 0 if ok1 else 1
        print(
            f"  [{'ok ' if ok1 else 'FALLA'}] 9 dossiers pesados -> {r1['decision']['estrategia']} "
            f"({len(r1['lotes'])} lotes)"
        )

        # 2. Sesion en zona roja -> debe elegir FRENO_COMPACTAR_AHORA
        sesion_roja = {"tokens_estimados": 880_000, "porcentaje": 83.9, "nivel": "ROJO"}
        r2 = proyectar_presupuesto(run_dir, "F3", "GED-COM-06", info_sesion=sesion_roja)
        ok2 = r2["decision"]["estrategia"] == "FRENO_COMPACTAR_AHORA"
        fallos += 0 if ok2 else 1
        print(f"  [{'ok ' if ok2 else 'FALLA'}] Sesion en 880k tokens -> {r2['decision']['estrategia']}")

    print(f"\nselftest: {'TODO OK' if not fallos else f'{fallos} FALLO(S)'}")
    return 0 if not fallos else 1


def main() -> None:
    ap = argparse.ArgumentParser(
        prog="context_budget.py",
        description="Pre-evalua y proyecta el peso en tokens de una fase de GEDEON y genera micro-lotes.",
    )
    ap.add_argument("--run", default=".", help="Ruta del directorio del run (p. ej. runs/efesios-2)")
    ap.add_argument("--fase", default="F3", help="Fase a evaluar (F1..F7)")
    ap.add_argument("--agente", default=None, help="Agente especifico (p. ej. GED-COM-06, GED-LEX-04)")
    ap.add_argument(
        "--max-tokens-lote",
        type=int,
        default=DEFAULT_MAX_TOKENS_POR_LOTE,
        help=f"Maximo de tokens de entrada por micro-lote (default: {DEFAULT_MAX_TOKENS_POR_LOTE})",
    )
    ap.add_argument(
        "--max-archivos-lote",
        type=int,
        default=DEFAULT_MAX_ARCHIVOS_POR_LOTE,
        help=f"Maximo de archivos por micro-lote (default: {DEFAULT_MAX_ARCHIVOS_POR_LOTE})",
    )
    ap.add_argument("--json", action="store_true", help="Imprime salida en formato JSON")
    ap.add_argument("--selftest", action="store_true", help="Corre bateria de pruebas internas")
    args = ap.parse_args()

    if args.selftest:
        sys.exit(selftest())

    run_dir = Path(args.run).resolve()
    rep = proyectar_presupuesto(
        run_dir=run_dir,
        fase=args.fase,
        agente=args.agente,
        max_tokens_lote=args.max_tokens_lote,
        max_archivos_lote=args.max_archivos_lote,
    )
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
    else:
        imprimir_reporte_humano(rep)


if __name__ == "__main__":
    main()
