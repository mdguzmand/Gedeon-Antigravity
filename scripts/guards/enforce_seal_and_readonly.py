#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
enforce_seal_and_readonly.py — candado forense PreToolUse para GEDEON 1.0 en Antigravity
=========================================================================================

Encadena por SOFTWARE dos reglas que en Claude Code dependian de la disciplina del agente:

  1. **Master READ-ONLY** (ACTIVATION_PROTOCOL §1). El master `GEDEON-1.0/` no se edita
     durante un estudio: todo ocurre en el clon `runs/<slug>/`. Un intento de escritura en
     el master es un error de procedencia y se bloquea.
  2. **Sellado tras HC2** (SOUL, Regla 6). Una vez sellado el nucleo, el dato comprobable es
     de solo lectura: la interpretacion se discute, el dato no. Se bloquea toda escritura
     sobre los artefactos de F1-F4 del run sellado.

Como lo invoca Antigravity: como hook `PreToolUse` con el payload de la llamada en stdin.
Un exit code != 0 bloquea la accion del agente y le devuelve stderr como restriccion.

    PERMITE -> exit 0
    BLOQUEA -> exit 1 + motivo por stderr

Como se detecta el sellado (cualquiera de las dos vias basta):
  (a) sentinel: existe `<run>/.hc2_sealed`  (lo crea el operador o GED-STM-00 al aprobar HC2)
  (b) TOOL-DB:  `gedeon_memory.is_frozen(<run>/gedeon_memory_<slug>.db, "<slug>")` devuelve True

ADVERTENCIA DE PLATAFORMA: el esquema exacto del payload de hooks de Antigravity no esta
verificado en este handoff. El guard busca la ruta objetivo en varias claves habituales y,
si no la encuentra, PERMITE y deja constancia en el log (fallar cerrado bloquearia todo el
trabajo legitimo). Por eso, antes de confiar en el candado:

    python scripts/guards/enforce_seal_and_readonly.py --selftest     # valida la logica
    # y despues confirma en .agents/hooks.log que la plataforma lo invoca de verdad.

Solo stdlib.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# Claves donde los distintos arneses suelen poner la ruta objetivo de una escritura.
CLAVES_RUTA = {
    "targetfile", "target_file", "file_path", "filepath", "path", "file",
    "abspath", "absolutepath", "absolute_path", "uri", "filename",
}

# Artefactos de F1-F4: el dato comprobable que se sella en HC2.
# Se comparan en minuscula contra el nombre del archivo y su ruta relativa al run.
PREFIJOS_SELLADOS = ("f1_", "f2_", "f3_", "f4_", "_f1_", "_f2_", "_f3_", "_f4_")
NOMBRES_SELLADOS = ("nucleo", "hc1_decision", "hc2_decision", "ssot/working_docs/f1",
                    "ssot/working_docs/f2", "ssot/working_docs/f3", "ssot/working_docs/f4")

LOG_MAX_LINEAS = 2000


# ---------------------------------------------------------------------------
def marcadores(d: Path) -> bool:
    """Marcador de una raiz GEDEON: SOUL.md junto a ACTIVATION_PROTOCOL.md."""
    return (d / "SOUL.md").is_file() and (d / "ACTIVATION_PROTOCOL.md").is_file()


def raices(desde: Path) -> list[Path]:
    """Todas las raices GEDEON sobre una ruta, de la mas cercana a la mas lejana.

    Son VARIAS, y ahi esta el detalle que importa: `new_run.py` clona el master entero
    dentro de `runs/<slug>/`, asi que un working doc del run tiene marcador en dos niveles
    (el run y el master). Quedarse con el primero toma el RUN por master y bloquea todo el
    trabajo legitimo del estudio.
    """
    return [d for d in [desde, *desde.parents] if marcadores(d)]


def raiz_workspace(desde: Path) -> Path | None:
    """La raiz mas EXTERNA: el master de verdad. Se usa para ubicar el log del hook."""
    todas = raices(desde)
    return todas[-1] if todas else None


def localizar(ruta: Path) -> tuple[str, Path | None, str, Path | None]:
    """Clasifica la ruta objetivo: ('run'|'master'|'fuera', dir_del_run, slug, raiz)."""
    env = os.environ.get("GEDEON_RUN_ROOT")
    if env:
        # Escape explicito para el caso en que el run se abra SUELTO, fuera de un
        # directorio `runs/` (p. ej. al extraer solo la carpeta del estudio).
        run_dir = Path(env).expanduser().resolve()
        try:
            ruta.resolve().relative_to(run_dir)
        except (ValueError, OSError):
            pass
        else:
            return "run", run_dir, run_dir.name, run_dir.parent

    candidatas = raices(ruta.parent)
    if not candidatas:
        return "fuera", None, "", None
    for a in candidatas:
        info = run_de(ruta, a)
        if info:
            return "run", info[0], info[1], a
    cercana = candidatas[0]
    if cercana.parent.name == "runs":
        # El workspace abierto ES el run (lo que propone la guia de migracion).
        return "run", cercana, cercana.name, cercana.parent.parent
    return "master", None, "", cercana


def buscar_ruta(obj, profundidad: int = 0):
    """Primera cadena con pinta de ruta bajo una clave conocida, a cualquier profundidad."""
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


def run_de(ruta: Path, raiz: Path) -> tuple[Path, str] | None:
    """Si la ruta cae dentro de <raiz>/runs/<slug>/..., devuelve (dir_del_run, slug)."""
    try:
        rel = ruta.resolve().relative_to(raiz.resolve())
    except (ValueError, OSError):
        return None
    partes = rel.parts
    if len(partes) >= 2 and partes[0] == "runs":
        return raiz / "runs" / partes[1], partes[1]
    return None


def esta_sellado(run_dir: Path, slug: str) -> tuple[bool, str]:
    if (run_dir / ".hc2_sealed").is_file():
        return True, "sentinel .hc2_sealed"
    db = run_dir / f"gedeon_memory_{slug}.db"
    if db.is_file():
        try:
            sys.path.insert(0, str(run_dir))
            import gedeon_memory  # noqa: PLC0415  (import tardio a proposito: el guard corre sin el)
            if gedeon_memory.is_frozen(str(db), slug):
                return True, f"TOOL-DB frozen=1 en {db.name}"
        except Exception as e:  # el guard nunca revienta por culpa de la DB
            return False, f"no pude consultar TOOL-DB ({type(e).__name__})"
    return False, "no sellado"


def es_artefacto_sellado(ruta: Path, run_dir: Path) -> bool:
    nombre = ruta.name.lower()
    if nombre.startswith(PREFIJOS_SELLADOS):
        return True
    try:
        rel = ruta.resolve().relative_to(run_dir.resolve()).as_posix().lower()
    except (ValueError, OSError):
        rel = nombre
    return any(n in rel for n in NOMBRES_SELLADOS)


def log(raiz: Path | None, veredicto: str, detalle: str) -> None:
    if raiz is None:
        return
    p = raiz / ".agents" / "hooks.log"
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        linea = f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {veredicto} {detalle}\n"
        with p.open("a", encoding="utf-8") as fh:
            fh.write(linea)
        lineas = p.read_text(encoding="utf-8").splitlines(keepends=True)
        if len(lineas) > LOG_MAX_LINEAS:
            p.write_text("".join(lineas[-LOG_MAX_LINEAS:]), encoding="utf-8")
    except OSError:
        pass


# ---------------------------------------------------------------------------
def decidir(ruta_str: str, cwd: Path) -> tuple[int, str, Path | None]:
    """(exit_code, mensaje, raiz_workspace). exit 0 permite; 1 bloquea."""
    ruta = Path(ruta_str)
    if not ruta.is_absolute():
        ruta = cwd / ruta
    # Se clasifica SUBIENDO DESDE LA RUTA OBJETIVO, nunca desde el cwd: un archivo que no
    # pertenece a ningun workspace GEDEON no es asunto de este candado, y usar el cwd como
    # respaldo lo haria bloquear escrituras ajenas al proyecto.
    clase, run_dir, slug, raiz = localizar(ruta)

    if clase == "fuera":
        return 0, f"PERMITE (fuera de un workspace GEDEON): {ruta}", None

    if clase == "master":
        if os.environ.get("GEDEON_ALLOW_MASTER_EDIT") == "1" or (raiz and (raiz / ".allow_master_edit").is_file()):
            return 0, f"PERMITE (master en modo edicion/mantenimiento): {ruta}", raiz
        return (
            1,
            "ERROR DE PROCEDENCIA: el master GEDEON-1.0 es READ-ONLY durante un estudio.\n"
            f"  Ruta rechazada: {ruta}\n"
            f"  Master:         {raiz}\n"
            "  Clona con `python new_run.py \"<pasaje o tema>\"` y trabaja SIEMPRE en runs/<slug>/.\n"
            "  Si abriste un run SUELTO, fuera de un directorio runs/, exporta\n"
            "  GEDEON_RUN_ROOT con la ruta de ese run.\n"
            "  (ACTIVATION_PROTOCOL.md §1)",
            raiz,
        )

    sellado, via = esta_sellado(run_dir, slug)
    if sellado and es_artefacto_sellado(ruta, run_dir):
        return (
            1,
            "VIOLACION DE LA REGLA 6: el dato comprobable quedo SELLADO tras HC2 (solo lectura).\n"
            f"  Ruta rechazada: {ruta}\n"
            f"  Run sellado:    {slug}  [{via}]\n"
            "  La interpretacion se discute; el dato no. Para re-abrir, el OPERADOR debe\n"
            "  ordenar re-exegesis explicitamente y retirar el sello del run\n"
            f"  (borrar {run_dir / '.hc2_sealed'} y/o reabrir en TOOL-DB).\n"
            "  (SOUL.md, Regla 6)",
            raiz,
        )
    return 0, f"PERMITE: {ruta} (run {slug}, {via})", raiz


def selftest() -> int:
    """Valida la logica del guard con payloads sinteticos, sin depender de Antigravity."""
    import tempfile

    fallos = 0
    def sembrar_master(d: Path) -> None:
        """Marca un directorio como raiz GEDEON, igual que lo hace el clon de new_run.py."""
        d.mkdir(parents=True, exist_ok=True)
        (d / "SOUL.md").write_text("x", encoding="utf-8")
        (d / "ACTIVATION_PROTOCOL.md").write_text("x", encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmp:
        raiz = Path(tmp) / "GEDEON-1.0"
        sembrar_master(raiz)
        # new_run.py clona el master COMPLETO dentro del run: los marcadores quedan en los
        # dos niveles, y ese es justo el caso que hay que probar.
        for slug in ("juan-21", "abierto"):
            sembrar_master(raiz / "runs" / slug)
        (raiz / "runs" / "juan-21" / "ssot" / "working_docs").mkdir(parents=True)
        (raiz / "runs" / "juan-21" / ".hc2_sealed").write_text("HC2 aprobado", encoding="utf-8")
        # un run SUELTO, fuera de todo master: tmp/suelta/runs/solo/
        sembrar_master(Path(tmp) / "suelta" / "runs" / "solo")

        casos = [
            # (ruta,                                              exit esperado, etiqueta)
            (raiz / "SOUL.md",                                     1, "master read-only"),
            (raiz / "agents" / "GED-SYN-07" / "IDENTITY.md",        1, "master read-only (agente)"),
            (raiz / "runs" / "juan-21" / "F3_F4_nucleo.md",         1, "sellado: nucleo F4"),
            (raiz / "runs" / "juan-21" / "_f2_pericopas.json",      1, "sellado: artefacto F2"),
            (raiz / "runs" / "juan-21" / "F6_sermon.md",            0, "sellado pero F6 es interpretacion"),
            (raiz / "runs" / "juan-21" / "ssot" / "working_docs" / "f5_neuma.md", 0, "sellado pero F5"),
            (raiz / "runs" / "abierto" / "F3_lex.md",               0, "run sin sellar (con marcador clonado)"),
            (raiz / "runs" / "abierto" / "F4_nucleo.md",            0, "run sin sellar: F4 aun editable"),
            (Path(tmp) / "suelta" / "runs" / "solo" / "F3_lex.md",  0, "run suelto fuera de un master"),
            (Path(tmp) / "otra-cosa" / "x.md",                      0, "fuera del workspace"),
        ]
        for ruta, esperado, etiqueta in casos:
            code, msg, _ = decidir(str(ruta), raiz)
            ok = code == esperado
            fallos += 0 if ok else 1
            print(f"  [{'ok ' if ok else 'FALLA'}] exit={code} esperado={esperado}  {etiqueta}")
            if not ok:
                print(f"        -> {msg.splitlines()[0]}")

        # Las mismas decisiones con rutas RELATIVAS, que es como llegan en un payload real.
        print("  --- rutas relativas (cwd = raiz del master) ---")
        relativos = [
            ("SOUL.md",                               1, "master read-only"),
            ("runs/abierto/F3_lex.md",                0, "run sin sellar"),
            ("runs/juan-21/F3_F4_nucleo.md",          1, "sellado: nucleo F4"),
            ("runs/juan-21/F7_entregable.md",         0, "sellado pero F7"),
        ]
        for rel, esperado, etiqueta in relativos:
            code, msg, _ = decidir(rel, raiz)
            ok = code == esperado
            fallos += 0 if ok else 1
            print(f"  [{'ok ' if ok else 'FALLA'}] exit={code} esperado={esperado}  {rel:<32} {etiqueta}")

        # el buscador de rutas debe sobrevivir a esquemas de payload distintos
        payloads = [
            {"TargetFile": "a.md"},
            {"tool_input": {"file_path": "a.md"}},
            {"params": [{"path": "a.md"}]},
            {"arguments": {"args": {"AbsolutePath": "a.md"}}},
        ]
        for p in payloads:
            encontrada = buscar_ruta(p)
            ok = encontrada == "a.md"
            fallos += 0 if ok else 1
            print(f"  [{'ok ' if ok else 'FALLA'}] payload {json.dumps(p)[:46]:<46} -> {encontrada}")

    print(f"\nselftest: {'TODO OK' if not fallos else f'{fallos} FALLO(S)'}")
    return 0 if not fallos else 1


# ---------------------------------------------------------------------------
def main() -> None:
    if "--selftest" in sys.argv:
        sys.exit(selftest())

    bruto = sys.stdin.read() if not sys.stdin.isatty() else ""
    cwd = Path(os.getcwd())
    raiz = raiz_workspace(cwd)

    if not bruto.strip():
        log(raiz, "SIN-PAYLOAD", "stdin vacio; se permite por defecto")
        print(json.dumps({"decision": "allow"}))
        sys.exit(0)
    try:
        payload = json.loads(bruto)
    except json.JSONDecodeError:
        log(raiz, "PAYLOAD-NO-JSON", bruto[:160].replace("\n", " "))
        print(json.dumps({"decision": "allow"}))
        sys.exit(0)

    ruta_str = buscar_ruta(payload)
    if not ruta_str:
        log(raiz, "SIN-RUTA", f"claves={list(payload)[:8]}")
        print(json.dumps({"decision": "allow"}))
        sys.exit(0)

    code, msg, raiz2 = decidir(ruta_str, cwd)
    log(raiz2 or raiz, "BLOQUEA" if code else "PERMITE", msg.splitlines()[0])
    if code:
        print(msg, file=sys.stderr)
        print(json.dumps({"decision": "deny", "reason": msg}, ensure_ascii=False))
    else:
        print(json.dumps({"decision": "allow"}))
    sys.exit(0)


if __name__ == "__main__":
    main()
