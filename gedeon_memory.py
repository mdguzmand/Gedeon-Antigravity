#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gedeon_memory.py — Capa de memoria/SSOT de GEDEON 1.0 (scaffolding, solo stdlib).

==============================================================================
MODELO DE DOS CAPAS
==============================================================================
GEDEON separa de forma TAJANTE dos clases de informacion, y esa separacion se
materializa aqui en DOS TABLAS distintas:

1) DATO COMPROBABLE  -> tabla `substrate`
   Es el DATO: texto biblico original y versiones provistas, morfologia/parsing,
   entradas lexicas (Strong/Vine), referencias cruzadas y citas textuales (palabra por palabra) de
   comentarios. Cada fila lleva su procedencia (tag_tipo en
   TXT/MOR/LEX/XREF/COM), su fuente y su tier (T1 primario/factico,
   T2 secundario/interpretativo, T3 homiletico/devocional).
   Regimen ARCHON: cero invencion. En este modulo NO se precarga ninguna fila;
   el contenido lo aporta el operador a traves del corpus provisto.

2) INTERPRETACION  -> tabla `claims`
   Es la INTERPRETACION: conclusiones exegeticas, sintesis teologica,
   neumatologia, aplicacion, homiletica. NO es "hecho". Cada `claim` CITA el
   dato comprobable (campo `apunta_a_tags`) y DECLARA su movimiento hermeneutico
   (campo `movimiento_hermeneutico`). La interpretacion se razona y se traza,
   pero nunca se confunde con el dato.

==============================================================================
REGLA DEL SELLADO (Regla Inquebrantable 6)
==============================================================================
Tras el checkpoint humano HC2 (Nucleo exegetico — GATE CRITICO) el DATO COMPROBABLE se
SELLA: el dato comprobable no se modifica mas. La interpretacion (`claims`)
puede seguir discutiendose; el dato comprobable no.

Implementacion del sellado:
  - `freeze_substrate(run_id)` marca frozen=1 en todas las filas de datos comprobables del
    run y deja constancia (HC2 aprobado) si se desea.
  - `is_frozen(run_id)` indica si el run ya esta sellado.
  - GUARD: `add_substrate(...)` (y cualquier alta/modificacion de datos comprobables) lanza
    `FrozenSubstrateError` si el run ya esta sellado.

ALCANCE DE ESTE ARCHIVO
  Solo esquema (CREATE TABLE IF NOT EXISTS) + funciones de acceso. Es
  arquitectura, NO exegesis ni datos. No contiene contenido teologico ni lexico.

USO
  python gedeon_memory.py init --db runs/ejemplo/gedeon_memory_ejemplo.db
"""

import os
import sys
import sqlite3
import argparse
from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# Excepciones
# ---------------------------------------------------------------------------
class FrozenSubstrateError(Exception):
    """Se intento modificar los datos comprobables de un run ya sellado tras HC2."""
    pass


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------
def _ahora():
    """Marca de tiempo ISO 8601 en UTC (texto), para columnas `*_en`."""
    return datetime.now(timezone.utc).isoformat()


def _connect(db_path):
    """Abre conexion sqlite3 con claves foraneas activadas y row_factory util."""
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON;")
    return con


# ---------------------------------------------------------------------------
# Esquema
# ---------------------------------------------------------------------------
def init_db(db_path):
    """Crea (idempotente) el esquema SSOT de GEDEON en `db_path`.

    Crea el directorio contenedor si hace falta. Usa CREATE TABLE IF NOT EXISTS,
    de modo que llamarla sobre una base existente no destruye datos.
    """
    carpeta = os.path.dirname(os.path.abspath(db_path))
    if carpeta:
        os.makedirs(carpeta, exist_ok=True)

    con = _connect(db_path)
    try:
        cur = con.cursor()

        # --- runs: un estudio = un run (SSOT por estudio) -------------------
        # entrada_tipo: A pasaje/pericopa | B tema/enfoque | C transcripcion de clase | D sermon (finalizado o en proceso)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS runs (
            run_id        TEXT PRIMARY KEY,           -- identificador del estudio
            nombre        TEXT,                       -- nombre legible del run
            entrada_tipo  TEXT CHECK (entrada_tipo IN ('A','B','C','D')),
            pasaje_o_tema TEXT,                       -- pasaje (A), tema (B), ref. de clase (C) o sermon (D)
            estado        TEXT,                       -- estado libre del pipeline
            creado_en     TEXT                        -- timestamp ISO UTC
        );
        """)

        # --- substrate: DATO COMPROBABLE (capa 1, SELLABLE) (tabla 'substrate', los datos comprobables) -----------
        # tag_tipo: TXT texto | MOR morfologia | LEX lexico | XREF referencia | COM comentario textual
        # tier: T1 primario/factico | T2 secundario/interpretativo | T3 homiletico/devocional
        cur.execute("""
        CREATE TABLE IF NOT EXISTS substrate (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id    TEXT NOT NULL,
            tag_tipo  TEXT CHECK (tag_tipo IN ('TXT','MOR','LEX','XREF','COM')),
            tag_ref   TEXT,                           -- p.ej. Rom8.28_GK, G26_strong
            contenido TEXT,                           -- dato textual / parsing / definicion
            fuente    TEXT,                           -- procedencia (obra, edicion, pagina)
            tier      TEXT CHECK (tier IN ('T1','T2','T3')),
            frozen    INTEGER NOT NULL DEFAULT 0,     -- 1 = sellado tras HC2
            creado_en TEXT,
            FOREIGN KEY (run_id) REFERENCES runs (run_id)
        );
        """)

        # --- citations: citas textuales de comentarios (procedencia + tier) --
        cur.execute("""
        CREATE TABLE IF NOT EXISTS citations (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id   TEXT NOT NULL,
            autor    TEXT,
            anio     TEXT,
            pagina   TEXT,
            tier     TEXT CHECK (tier IN ('T1','T2','T3')),
            verbatim TEXT,                            -- cita literal, sin parafrasear
            fuente   TEXT,
            FOREIGN KEY (run_id) REFERENCES runs (run_id)
        );
        """)

        # --- lexicon_cache: cache lexica por base (no es contenido precargado)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS lexicon_cache (
            strong           TEXT,                    -- numero Strong (ref. del operador)
            lema             TEXT,
            idioma           TEXT,                    -- griego / hebreo / arameo
            definicion_fuente TEXT,                   -- definicion citada de su fuente
            fuente           TEXT
        );
        """)

        # --- xref_cache: cache de referencias cruzadas ----------------------
        cur.execute("""
        CREATE TABLE IF NOT EXISTS xref_cache (
            origen  TEXT,                             -- p.ej. Rom8.28
            destino TEXT,                             -- p.ej. Ef1.11
            nota    TEXT
        );
        """)

        # --- claims: INTERPRETACION (capa 2, NO es dato) -----
        # tipo: por defecto 'INT' (afirmacion interpretativa).
        # apunta_a_tags DEBE referenciar uno o mas tags del dato comprobable (Regla 3).
        cur.execute("""
        CREATE TABLE IF NOT EXISTS claims (
            id                     INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id                 TEXT NOT NULL,
            texto                  TEXT,              -- la afirmacion interpretativa
            tipo                   TEXT DEFAULT 'INT',
            apunta_a_tags          TEXT,              -- tags de datos comprobables citados
            movimiento_hermeneutico TEXT,            -- movimiento declarado
            fase                   TEXT,              -- F3..F7
            FOREIGN KEY (run_id) REFERENCES runs (run_id)
        );
        """)

        # --- checkpoints: gates humanos HC1..HC5 ----------------------------
        cur.execute("""
        CREATE TABLE IF NOT EXISTS checkpoints (
            run_id     TEXT NOT NULL,
            hc         TEXT CHECK (hc IN ('HC1','HC2','HC3','HC4','HC5')),
            estado     TEXT CHECK (estado IN ('pendiente','aprobado','ajustar')),
            decidido_en TEXT,
            PRIMARY KEY (run_id, hc),
            FOREIGN KEY (run_id) REFERENCES runs (run_id)
        );
        """)

        # --- snapshots: instantaneas por fase (auditoria / rollback) --------
        cur.execute("""
        CREATE TABLE IF NOT EXISTS snapshots (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id    TEXT NOT NULL,
            fase      TEXT,                           -- F1..F7
            blob      TEXT,                           -- contenido serializado
            creado_en TEXT,
            FOREIGN KEY (run_id) REFERENCES runs (run_id)
        );
        """)

        con.commit()
    finally:
        con.close()
    return db_path


# ---------------------------------------------------------------------------
# runs
# ---------------------------------------------------------------------------
def add_run(db_path, run_id, nombre=None, entrada_tipo=None,
            pasaje_o_tema=None, estado="F1"):
    """Registra un run nuevo (un estudio). entrada_tipo en {A,B,C,D}."""
    con = _connect(db_path)
    try:
        con.execute(
            "INSERT INTO runs (run_id, nombre, entrada_tipo, pasaje_o_tema, "
            "estado, creado_en) VALUES (?,?,?,?,?,?)",
            (run_id, nombre, entrada_tipo, pasaje_o_tema, estado, _ahora()),
        )
        con.commit()
    finally:
        con.close()
    return run_id


# ---------------------------------------------------------------------------
# substrate (capa 1) — con GUARD de sellado
# ---------------------------------------------------------------------------
def add_substrate(db_path, run_id, tag_tipo, tag_ref, contenido,
                  fuente=None, tier=None):
    """Agrega una fila de DATO COMPROBABLE.

    GUARD: si el run ya esta sellado (HC2), lanza FrozenSubstrateError.
    El dato comprobable no se altera tras el sellado; la interpretacion se discute,
    el dato no.
    """
    if is_frozen(db_path, run_id):
        raise FrozenSubstrateError(
            "Datos sellados tras HC2 (solo lectura); la interpretacion se discute, "
            "el dato no."
        )
    con = _connect(db_path)
    try:
        con.execute(
            "INSERT INTO substrate (run_id, tag_tipo, tag_ref, contenido, "
            "fuente, tier, frozen, creado_en) VALUES (?,?,?,?,?,?,0,?)",
            (run_id, tag_tipo, tag_ref, contenido, fuente, tier, _ahora()),
        )
        con.commit()
    finally:
        con.close()


def get_substrate(db_path, run_id, tag_tipo=None, tier=None):
    """Devuelve filas de datos comprobables del run, filtrando opcionalmente por
    tag_tipo y/o tier. Retorna lista de sqlite3.Row."""
    con = _connect(db_path)
    try:
        q = "SELECT * FROM substrate WHERE run_id = ?"
        args = [run_id]
        if tag_tipo is not None:
            q += " AND tag_tipo = ?"
            args.append(tag_tipo)
        if tier is not None:
            q += " AND tier = ?"
            args.append(tier)
        q += " ORDER BY id"
        return con.execute(q, args).fetchall()
    finally:
        con.close()


def freeze_substrate(db_path, run_id):
    """Sella los datos comprobables del run (marca frozen=1). Se invoca al aprobar HC2.

    Tras esto, add_substrate lanzara FrozenSubstrateError para ese run.
    Devuelve el numero de filas afectadas.
    """
    con = _connect(db_path)
    try:
        cur = con.execute(
            "UPDATE substrate SET frozen = 1 WHERE run_id = ?", (run_id,)
        )
        con.commit()
        return cur.rowcount
    finally:
        con.close()


def is_frozen(db_path, run_id):
    """True si el run tiene al menos una fila de datos comprobables sellada (frozen=1).

    Convencion: el sellado opera sobre todos los datos comprobables del run de forma
    atomica (freeze_substrate), de modo que la presencia de cualquier fila
    sellada implica que el run esta sellado.
    """
    con = _connect(db_path)
    try:
        row = con.execute(
            "SELECT COUNT(*) AS n FROM substrate "
            "WHERE run_id = ? AND frozen = 1",
            (run_id,),
        ).fetchone()
        return bool(row and row["n"] > 0)
    finally:
        con.close()


# ---------------------------------------------------------------------------
# citations (capa 1 — citas textuales de comentarios)
# ---------------------------------------------------------------------------
def add_citation(db_path, run_id, autor=None, anio=None, pagina=None,
                 tier=None, verbatim=None, fuente=None):
    """Agrega una cita textual de comentario (procedencia + tier).

    GUARD: las citas son datos comprobables; si el run esta sellado, se rechaza.
    """
    if is_frozen(db_path, run_id):
        raise FrozenSubstrateError(
            "Datos sellados tras HC2 (solo lectura); la interpretacion se discute, "
            "el dato no."
        )
    con = _connect(db_path)
    try:
        con.execute(
            "INSERT INTO citations (run_id, autor, anio, pagina, tier, "
            "verbatim, fuente) VALUES (?,?,?,?,?,?,?)",
            (run_id, autor, anio, pagina, tier, verbatim, fuente),
        )
        con.commit()
    finally:
        con.close()


# ---------------------------------------------------------------------------
# claims (capa 2 — interpretacion; NO afectada por el sellado)
# ---------------------------------------------------------------------------
def add_claim(db_path, run_id, texto, apunta_a_tags=None,
              movimiento_hermeneutico=None, fase=None, tipo="INT"):
    """Agrega una afirmacion de la INTERPRETACION.

    Por Regla 3, una claim DEBE citar su dato comprobable (apunta_a_tags) y declarar
    su movimiento hermeneutico. Aqui no se fuerza a nivel de esquema para no
    bloquear el scaffolding, pero el redactor debe poblarlos.
    La interpretacion se puede agregar/discutir AUN con los datos comprobables sellados.
    """
    con = _connect(db_path)
    try:
        con.execute(
            "INSERT INTO claims (run_id, texto, tipo, apunta_a_tags, "
            "movimiento_hermeneutico, fase) VALUES (?,?,?,?,?,?)",
            (run_id, texto, tipo, apunta_a_tags, movimiento_hermeneutico, fase),
        )
        con.commit()
    finally:
        con.close()


# ---------------------------------------------------------------------------
# checkpoints (HC1..HC5)
# ---------------------------------------------------------------------------
def set_checkpoint(db_path, run_id, hc, estado):
    """Fija/actualiza el estado de un checkpoint humano (HC1..HC5).

    estado en {pendiente, aprobado, ajustar}. Hace upsert por (run_id, hc).
    Nota: la aprobacion de HC2 NO sella por si sola los datos comprobables; el sellado
    es una accion explicita via freeze_substrate (mantener separados el gate
    humano y la operacion de datos).
    """
    con = _connect(db_path)
    try:
        con.execute(
            "INSERT INTO checkpoints (run_id, hc, estado, decidido_en) "
            "VALUES (?,?,?,?) "
            "ON CONFLICT(run_id, hc) DO UPDATE SET "
            "estado = excluded.estado, decidido_en = excluded.decidido_en",
            (run_id, hc, estado, _ahora()),
        )
        con.commit()
    finally:
        con.close()


# ---------------------------------------------------------------------------
# snapshots
# ---------------------------------------------------------------------------
def snapshot(db_path, run_id, fase, blob):
    """Guarda una instantanea serializada del run en una fase dada (F1..F7)."""
    con = _connect(db_path)
    try:
        con.execute(
            "INSERT INTO snapshots (run_id, fase, blob, creado_en) "
            "VALUES (?,?,?,?)",
            (run_id, fase, blob, _ahora()),
        )
        con.commit()
    finally:
        con.close()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _resolve_run_and_db(run_arg=None, db_arg=None):
    """Resuelve (run_dir, run_id, db_path) desde --run o --db."""
    from pathlib import Path
    if run_arg:
        p = Path(run_arg)
        if not p.exists() and (Path("runs") / run_arg).exists():
            p = Path("runs") / run_arg
        run_dir = p.resolve()
        run_id = run_dir.name
        db_path = Path(db_arg).resolve() if db_arg else (run_dir / f"gedeon_memory_{run_id}.db")
        return run_dir, run_id, str(db_path)
    if db_arg:
        db_p = Path(db_arg).resolve()
        run_dir = db_p.parent
        run_id = run_dir.name
        return run_dir, run_id, str(db_p)
    raise ValueError("Se requiere --run <ruta_o_slug> o --db <archivo.db>")


def _build_parser():
    parser = argparse.ArgumentParser(
        prog="gedeon_memory",
        description="Capa de memoria/SSOT de GEDEON 1.0 (dos capas + sellado).",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p_init = sub.add_parser("init", help="Crea el esquema SSOT en la base.")
    p_init.add_argument("--db", required=True, help="Ruta del archivo SQLite.")

    p_seal = sub.add_parser("seal-hc2", help="Sella el dato comprobable tras aprobar HC2 (Regla 6).")
    p_seal.add_argument("--run", help="Ruta o slug del run (ej. runs/juan-21-15-17).")
    p_seal.add_argument("--db", help="Ruta explicita del archivo SQLite (opcional si se da --run).")

    p_reopen = sub.add_parser("reopen-hc2", help="Reabre HC2 (solo por orden explicita de Re-exegesis del operador).")
    p_reopen.add_argument("--run", help="Ruta o slug del run.")
    p_reopen.add_argument("--db", help="Ruta explicita del archivo SQLite.")

    p_status = sub.add_parser("status", help="Consulta el estado de sellado y conteo del run.")
    p_status.add_argument("--run", help="Ruta o slug del run.")
    p_status.add_argument("--db", help="Ruta explicita del archivo SQLite.")

    return parser


def main(argv=None):
    from pathlib import Path
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.comando == "init":
        ruta = init_db(args.db)
        print("Base GEDEON inicializada en: {}".format(ruta))
        return 0

    run_dir, run_id, db_path = _resolve_run_and_db(getattr(args, "run", None), getattr(args, "db", None))
    sentinel = Path(run_dir) / ".hc2_sealed"

    if args.comando == "seal-hc2":
        init_db(db_path)
        con = _connect(db_path)
        try:
            row = con.execute("SELECT run_id FROM runs WHERE run_id = ?", (run_id,)).fetchone()
            if not row:
                con.execute(
                    "INSERT INTO runs (run_id, nombre, estado, creado_en) VALUES (?,?,?,?)",
                    (run_id, run_id, "F4_HC2_SELLADO", _ahora()),
                )
            else:
                con.execute("UPDATE runs SET estado = ? WHERE run_id = ?", ("F4_HC2_SELLADO", run_id))
            # Garantiza al menos una fila centinela en substrate para que is_frozen() devuelva True
            cnt = con.execute("SELECT COUNT(*) AS n FROM substrate WHERE run_id = ?", (run_id,)).fetchone()["n"]
            if cnt == 0:
                con.execute(
                    "INSERT INTO substrate (run_id, tag_tipo, tag_ref, contenido, fuente, tier, frozen, creado_en) "
                    "VALUES (?,?,?,?,?,?,1,?)",
                    (run_id, "TXT", "HC2_SEAL", "Nucleo exegetico sellado en HC2", "GED-STM-00", "T1", _ahora()),
                )
            con.commit()
        finally:
            con.close()
        n = freeze_substrate(db_path, run_id)
        set_checkpoint(db_path, run_id, "HC2", "aprobado")
        sentinel.write_text(f"HC2 aprobado y sellado en {_ahora()} (run={run_id})\n", encoding="utf-8")
        print(f"SELLADO HC2 COMPLETADO: run='{run_id}' | filas substrate frozen=1: {n} | sentinel: {sentinel}")
        return 0

    if args.comando == "reopen-hc2":
        if Path(db_path).is_file():
            con = _connect(db_path)
            try:
                con.execute("UPDATE substrate SET frozen = 0 WHERE run_id = ?", (run_id,))
                con.execute("UPDATE runs SET estado = ? WHERE run_id = ?", ("F4_REABIERTA", run_id))
                con.commit()
            finally:
                con.close()
            set_checkpoint(db_path, run_id, "HC2", "ajustar")
        if sentinel.is_file():
            sentinel.unlink()
        print(f"HC2 REABIERTO para Re-exegesis: run='{run_id}'")
        return 0

    if args.comando == "status":
        sealed_file = sentinel.is_file()
        frozen_db = is_frozen(db_path, run_id) if Path(db_path).is_file() else False
        print(f"Run: {run_id} ({run_dir})")
        print(f"  Sentinel .hc2_sealed : {'SI' if sealed_file else 'NO'}")
        print(f"  DB frozen=1          : {'SI' if frozen_db else 'NO'} ({db_path})")
        print(f"  ESTADO EFECTIVO      : {'SELLADO (solo lectura F1-F4)' if (sealed_file or frozen_db) else 'ABIERTO'}")
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
