#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
context_budget_guard.py — Guard de Presupuesto de Contexto (Anti-HTTP 400 / 1M Tokens)
======================================================================================

Previene el error fatal de API:
  `HTTP 400 Bad Request: The input token count exceeds the maximum number of tokens allowed 1048576.`

Opera en dos puntos del ciclo de vida de Antigravity (configurados en `.agents/hooks.json`):

1. `PreInvocation` (`--event pre-invocation`):
   Antes de cada llamada al modelo, inspecciona el tamano real del transcript de la sesion
   activa (`transcript_full.jsonl` / `transcript.jsonl`), estima los tokens consumidos y,
   si supera los umbrales preventivos, inyecta un `ephemeralMessage` (que no se acumula en
   el historial permanente) ordenando a `GED-ORC-00`:
   - Umbral AMARILLO (45% / ~470k tokens): Prohibido leer dossiers en el host; delegar todo
     a subagentes (`invoke_subagent`) y sugerir `/compact` en el siguiente checkpoint.
   - Umbral NARANJA  (68% / ~710k tokens): Pre-compactacion obligatoria al cerrar el paso actual.
   - Umbral ROJO     (82% / ~860k tokens): Freno Anti-Crash; detiene ejecucion pesada antes
     de tocar el limite de 1,048,576 tokens y pide `/compact` inmediato.

2. `PreToolUse` (`--event pre-tool-use`):
   Antes de ejecutar `read_file` / `view_file`:
   - Bloquea (`"decision": "deny"`) la lectura directa de PDFs pesados (>250 KB) en el hilo
     principal, redirigiendo a `tools/barrido_corpus.py` o `tools/auditar_paginas_pdf.py`.
   - Bloquea (`"decision": "deny"`) la lectura completa sin rango (`StartLine`/`EndLine`) de
     archivos gigantes (>140 KB / ~38k tokens de golpe), exigiendo delegar a un subagente
     (`invoke_subagent`) o particionar con `tools/context_budget.py`.
   - Si la sesion ya esta en Zona Roja (>=82% de 1M tokens), bloquea nuevas lecturas pesadas
     para evitar que el turno reviente con HTTP 400.

Uso manual / diagnostico:
  python scripts/guards/context_budget_guard.py --status
  python scripts/guards/context_budget_guard.py --selftest

Solo stdlib.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

MAX_CONTEXT_TOKENS = 1_048_576
# Factor conservador: ~3.6 caracteres por token en JSONL con espanol, markdown,
# griego/hebreo unicode y metadatos de herramientas.
CHARS_PER_TOKEN = 3.6

UMBRAL_AMARILLO = int(MAX_CONTEXT_TOKENS * 0.45)  # ~471,859 tokens
UMBRAL_NARANJA  = int(MAX_CONTEXT_TOKENS * 0.68)  # ~713,031 tokens
UMBRAL_ROJO     = int(MAX_CONTEXT_TOKENS * 0.82)  # ~859,832 tokens

# Limites para PreToolUse (en bytes)
MAX_PDF_DIRECT_BYTES = 250 * 1024        # 250 KB para un PDF leido con read_file
MAX_SINGLE_READ_BYTES = 140 * 1024       # 140 KB (~39,000 tokens en una sola lectura)
MAX_REDZONE_READ_BYTES = 24 * 1024       # 24 KB cuando la sesion ya esta en Zona Roja
MAX_SAFE_LINE_SPAN = 550                 # Si especifica StartLine..EndLine <= 550 lineas, es lectura acotada

LOG_MAX_LINEAS = 2000

CLAVES_RUTA = {
    "targetfile", "target_file", "file_path", "filepath", "path", "file",
    "abspath", "absolutepath", "absolute_path", "uri", "filename",
}


# ---------------------------------------------------------------------------
# Utilidades de busqueda de raiz y logging
# ---------------------------------------------------------------------------
def raiz_workspace(desde: Path) -> Path | None:
    for d in [desde, *desde.parents]:
        if (d / "SOUL.md").is_file() and (d / "ACTIVATION_PROTOCOL.md").is_file():
            ultimo = d
    # Devuelve la mas externa si existe
    candidatas = [
        d for d in [desde, *desde.parents]
        if (d / "SOUL.md").is_file() and (d / "ACTIVATION_PROTOCOL.md").is_file()
    ]
    return candidatas[-1] if candidatas else None


def log_guard(raiz: Path | None, evento: str, veredicto: str, detalle: str) -> None:
    if raiz is None:
        return
    p = raiz / ".agents" / "hooks.log"
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        linea = f"{ts} [CONTEXT-GUARD:{evento}] {veredicto} {detalle}\n"
        with p.open("a", encoding="utf-8") as fh:
            fh.write(linea)
        lineas = p.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
        if len(lineas) > LOG_MAX_LINEAS:
            p.write_text("".join(lineas[-LOG_MAX_LINEAS:]), encoding="utf-8")
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Resolucion y medicion de Transcript
# ---------------------------------------------------------------------------
def resolver_transcript(payload: dict) -> Path | None:
    """Localiza el archivo transcript_full.jsonl o transcript.jsonl de la sesion activa."""
    candidatas: list[Path] = []

    tp = payload.get("transcriptPath")
    if isinstance(tp, str) and tp.strip():
        p = Path(tp.strip())
        # Preferir transcript_full.jsonl porque contiene el texto completo no truncado
        full_p = p.parent / "transcript_full.jsonl"
        candidatas.extend([full_p, p])

    conv_id = payload.get("conversationId")
    home = Path.home()
    if isinstance(conv_id, str) and conv_id.strip():
        cid = conv_id.strip()
        for app_dir in ("antigravity", "antigravity-ide", "antigravity-cli"):
            base = home / ".gemini" / app_dir / "brain" / cid / ".system_generated" / "logs"
            candidatas.append(base / "transcript_full.jsonl")
            candidatas.append(base / "transcript.jsonl")

    for c in candidatas:
        try:
            if c.is_file():
                return c
        except OSError:
            continue
    return None


def encontrar_transcript_mas_reciente() -> Path | None:
    """Busca el transcript mas reciente en ~/.gemini/antigravity/brain/ (para uso CLI)."""
    home = Path.home()
    mejor: Path | None = None
    mejor_mtime = -1.0
    for app_dir in ("antigravity", "antigravity-ide", "antigravity-cli"):
        brain = home / ".gemini" / app_dir / "brain"
        if not brain.is_dir():
            continue
        for nombre in ("transcript_full.jsonl", "transcript.jsonl"):
            for p in brain.glob(f"*/.system_generated/logs/{nombre}"):
                try:
                    mt = p.stat().st_mtime
                    if mt > mejor_mtime:
                        mejor_mtime = mt
                        mejor = p
                except OSError:
                    continue
    return mejor


def estimar_tokens_transcript(ruta_transcript: Path | None) -> dict:
    """Estima los tokens acumulados en el transcript de la conversacion."""
    if ruta_transcript is None or not ruta_transcript.is_file():
        return {
            "encontrado": False,
            "ruta": None,
            "bytes": 0,
            "pasos": 0,
            "tokens_estimados": 0,
            "porcentaje": 0.0,
            "nivel": "VERDE",
        }

    try:
        size_bytes = ruta_transcript.stat().st_size
    except OSError:
        size_bytes = 0

    # Si existe transcript_full.jsonl al lado de transcript.jsonl, usar el mayor de los dos
    try:
        alt = ruta_transcript.parent / "transcript_full.jsonl"
        if alt.is_file() and alt.stat().st_size > size_bytes:
            ruta_transcript = alt
            size_bytes = alt.stat().st_size
    except OSError:
        pass

    pasos = 0
    chars_utiles = 0
    try:
        with ruta_transcript.open("r", encoding="utf-8", errors="replace") as fh:
            for linea in fh:
                pasos += 1
                chars_utiles += len(linea)
    except OSError:
        chars_utiles = size_bytes

    # Sumamos un margen base de ~18,000 tokens por system prompt + reglas always_on + declaracion de tools
    tokens_base_sistema = 18_000
    tokens_historial = int(chars_utiles / CHARS_PER_TOKEN)
    tokens_totales = tokens_base_sistema + tokens_historial
    pct = round((tokens_totales / MAX_CONTEXT_TOKENS) * 100.0, 1)

    if tokens_totales >= UMBRAL_ROJO:
        nivel = "ROJO"
    elif tokens_totales >= UMBRAL_NARANJA:
        nivel = "NARANJA"
    elif tokens_totales >= UMBRAL_AMARILLO:
        nivel = "AMARILLO"
    else:
        nivel = "VERDE"

    return {
        "encontrado": True,
        "ruta": str(ruta_transcript),
        "bytes": size_bytes,
        "pasos": pasos,
        "tokens_estimados": tokens_totales,
        "porcentaje": pct,
        "nivel": nivel,
    }


# ---------------------------------------------------------------------------
# Logica PreInvocation
# ---------------------------------------------------------------------------
def evaluar_pre_invocation(info_tokens: dict) -> dict:
    """Devuelve el objeto JSON para stdout de PreInvocation."""
    nivel = info_tokens["nivel"]
    tok = info_tokens["tokens_estimados"]
    pct = info_tokens["porcentaje"]

    if nivel == "VERDE":
        return {}

    if nivel == "AMARILLO":
        msg = (
            f"[GEDEON CONTEXT GUARD — ALERTA AMARILLA: ~{tok:,} / {MAX_CONTEXT_TOKENS:,} tokens ({pct}%)] "
            "La ventana de contexto supero el 45%. PROTOCOLO ANTI-SATURACION ACTIVO:\n"
            "1. NO leas multiples dossiers ni archivos grandes directamente en el hilo del Orquestador.\n"
            "2. Ejecuta `python tools/context_budget.py --run <ruta_run> --fase <FX>` para proyectar el peso "
            "de la siguiente tarea y delega el trabajo pesado mediante `invoke_subagent` (cada subagente "
            "dispone de su propia ventana limpia de 1,048,576 tokens).\n"
            "3. Al llegar al proximo checkpoint (HC1-HC5), sugiere al operador ejecutar `/compact`."
        )
    elif nivel == "NARANJA":
        msg = (
            f"[GEDEON CONTEXT GUARD — ALERTA NARANJA: ~{tok:,} / {MAX_CONTEXT_TOKENS:,} tokens ({pct}%)] "
            "ATENCION: Ventana de contexto alta (>68%). Riesgo de alcanzar el limite de 1M tokens si se "
            "acumulan mas fases en este hilo.\n"
            "ACCION OBLIGATORIA:\n"
            "1. Prohibido usar `read_file` sobre archivos extensos en el hilo principal; usa exclusivamente "
            "`invoke_subagent` o scripts deterministas.\n"
            "2. Termina el paso en curso, asegura que el estado quede guardado en `runs/<slug>/` y "
            "PIDE EXPLICITAMENTE al operador que ejecute el comando `/compact` antes de iniciar la siguiente fase."
        )
    else:  # ROJO
        msg = (
            f"[GEDEON CONTEXT GUARD — FRENO ROJO ANTI-CRASH: ~{tok:,} / {MAX_CONTEXT_TOKENS:,} tokens ({pct}%)] "
            "PELIGRO INMINENTE DE ERROR HTTP 400 (limite 1,048,576 tokens).\n"
            "ORDEN INMEDIATA DE PARADA PREVENTIVA:\n"
            "1. NO lances una nueva fase ni leas archivos grandes en este turno.\n"
            "2. Confirma brevemente al operador en que archivo de `runs/<slug>/` quedo guardado el ultimo "
            "artefacto o checkpoint.\n"
            "3. Indica al operador que escriba `/compact` ahora mismo en el chat (o que continue en una "
            "nueva conversacion leyendo el estado desde `runs/<slug>/`) para evitar el corte por HTTP 400."
        )

    return {
        "injectSteps": [
            {
                "ephemeralMessage": msg
            }
        ]
    }


# ---------------------------------------------------------------------------
# Logica PreToolUse
# ---------------------------------------------------------------------------
def extraer_args_herramienta(payload: dict) -> tuple[str, dict]:
    tc = payload.get("toolCall")
    if isinstance(tc, dict):
        nombre = str(tc.get("name", "")).lower().strip()
        args = tc.get("args") if isinstance(tc.get("args"), dict) else {}
        return nombre, args
    # Fallback para esquemas alternativos
    nombre = str(payload.get("tool_name") or payload.get("name") or "").lower().strip()
    args = payload.get("tool_input") or payload.get("arguments") or {}
    if not isinstance(args, dict):
        args = {}
    return nombre, args


def buscar_ruta(obj, profundidad: int = 0) -> str | None:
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


def tiene_rango_acotado(args: dict) -> bool:
    """True si read_file especifica StartLine y EndLine con un rango <= MAX_SAFE_LINE_SPAN."""
    ini = args.get("StartLine") or args.get("start_line") or args.get("startLine")
    fin = args.get("EndLine") or args.get("end_line") or args.get("endLine")
    if isinstance(ini, int) and isinstance(fin, int) and fin >= ini:
        return (fin - ini + 1) <= MAX_SAFE_LINE_SPAN
    return False


def evaluar_pre_tool_use(payload: dict, info_tokens: dict, cwd: Path) -> dict:
    """Evalua una llamada a herramienta antes de ejecutarse y devuelve decision allow/deny."""
    nombre_tool, args = extraer_args_herramienta(payload)
    ruta_str = buscar_ruta(args) or buscar_ruta(payload)

    if not ruta_str:
        return {"decision": "allow"}

    ruta = Path(ruta_str)
    if not ruta.is_absolute():
        ruta = cwd / ruta

    if not ruta.is_file():
        return {"decision": "allow"}

    try:
        size_bytes = ruta.stat().st_size
    except OSError:
        return {"decision": "allow"}

    size_kb = round(size_bytes / 1024.0, 1)
    est_tokens_archivo = int(size_bytes / CHARS_PER_TOKEN)
    ext = ruta.suffix.lower()

    # Caso 1: Lectura directa de un PDF pesado con read_file
    if ext == ".pdf" and size_bytes > MAX_PDF_DIRECT_BYTES:
        return {
            "decision": "deny",
            "reason": (
                f"BLOQUEADO POR GEDEON CONTEXT GUARD: El PDF '{ruta.name}' pesa {size_kb} KB. "
                "Abrir PDFs del corpus directamente con `read_file` en la conversacion consume "
                "cientos de miles de tokens y provoca el error HTTP 400 (1,048,576 tokens). "
                "SOLUCION: Usa `python tools/barrido_corpus.py` o `python tools/auditar_paginas_pdf.py` "
                "para extraer unicamente las paginas relevantes en `runs/<slug>/extracts/`, o delega "
                "la consulta puntual a un subagente (`invoke_subagent`)."
            ),
        }

    # Caso 2: Sesion ya en Zona Roja (>=82% de 1M tokens) e intento de leer archivo mediano/grande
    if info_tokens["nivel"] == "ROJO" and size_bytes > MAX_REDZONE_READ_BYTES and not tiene_rango_acotado(args):
        return {
            "decision": "deny",
            "reason": (
                f"FRENO ANTI-CRASH (HTTP 400): La sesion actual ya acumula ~{info_tokens['tokens_estimados']:,} "
                f"tokens ({info_tokens['porcentaje']}% del limite de 1,048,576). Leer '{ruta.name}' "
                f"({size_kb} KB / ~{est_tokens_archivo:,} tokens) sin acotar `StartLine`/`EndLine` "
                "desbordara la ventana de contexto. Pide al operador ejecutar `/compact` o delega "
                "a un subagente con `invoke_subagent`."
            ),
        }

    # Caso 3: Archivo de texto/markdown masivo (>140 KB / ~39k tokens) leido entero sin StartLine/EndLine
    if ext in (".md", ".txt", ".json", ".jsonl") and size_bytes > MAX_SINGLE_READ_BYTES:
        if not tiene_rango_acotado(args):
            return {
                "decision": "deny",
                "reason": (
                    f"BLOQUEADO POR GEDEON CONTEXT GUARD: '{ruta.name}' pesa {size_kb} KB "
                    f"(~{est_tokens_archivo:,} tokens estimados). Leerlo completo de una sola vez "
                    "satura la memoria del Orquestador.\n"
                    "OPCIONES OBLIGATORIAS:\n"
                    "1. Si eres `GED-ORC-00`, NO leas este archivo completo: delega su procesamiento "
                    "con `invoke_subagent` (el subagente tiene ventana limpia de 1M tokens) o ejecuta "
                    "`python tools/context_budget.py` para dividir en micro-lotes.\n"
                    "2. Si necesitas inspeccionar una seccion especifica, vuelve a llamar a `read_file` "
                    "indicando `StartLine` y `EndLine` (maximo 500 lineas por lectura)."
                ),
            }

    return {"decision": "allow"}


# ---------------------------------------------------------------------------
# Selftest & CLI
# ---------------------------------------------------------------------------
def selftest() -> int:
    import tempfile

    fallos = 0
    print("=== Selftest de context_budget_guard.py ===")

    # 1. Prueba de umbrales PreInvocation
    casos_inv = [
        ({"nivel": "VERDE", "tokens_estimados": 120_000, "porcentaje": 11.4}, False, "Nivel VERDE no inyecta mensaje"),
        ({"nivel": "AMARILLO", "tokens_estimados": 500_000, "porcentaje": 47.7}, True, "Nivel AMARILLO inyecta alerta"),
        ({"nivel": "NARANJA", "tokens_estimados": 750_000, "porcentaje": 71.5}, True, "Nivel NARANJA inyecta pre-compactacion"),
        ({"nivel": "ROJO", "tokens_estimados": 900_000, "porcentaje": 85.8}, True, "Nivel ROJO inyecta freno anti-crash"),
    ]
    for info, espera_inject, desc in casos_inv:
        res = evaluar_pre_invocation(info)
        tiene = bool(res.get("injectSteps"))
        ok = tiene == espera_inject
        fallos += 0 if ok else 1
        print(f"  [{'ok ' if ok else 'FALLA'}] {desc}")

    # 2. Prueba de bloqueo PreToolUse
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        pdf_grande = tmp_dir / "comentario_pesado.pdf"
        pdf_grande.write_bytes(b"%PDF-1.5\n" + b"x" * (300 * 1024))

        md_grande = tmp_dir / "dossier_gigante.md"
        md_grande.write_text("Linea de prueba extensa\n" * 8000, encoding="utf-8")

        md_chico = tmp_dir / "F1_alcance_HC1.md"
        md_chico.write_text("# Alcance HC1\nTexto breve.\n", encoding="utf-8")

        info_verde = {"nivel": "VERDE", "tokens_estimados": 100_000, "porcentaje": 9.5}
        info_rojo = {"nivel": "ROJO", "tokens_estimados": 890_000, "porcentaje": 84.9}

        casos_tool = [
            (
                {"toolCall": {"name": "read_file", "args": {"Path": str(pdf_grande)}}},
                info_verde,
                "deny",
                "Bloquea lectura directa de PDF > 250 KB",
            ),
            (
                {"toolCall": {"name": "read_file", "args": {"Path": str(md_grande)}}},
                info_verde,
                "deny",
                "Bloquea lectura sin rango de MD > 140 KB",
            ),
            (
                {"toolCall": {"name": "read_file", "args": {"Path": str(md_grande), "StartLine": 1, "EndLine": 200}}},
                info_verde,
                "allow",
                "Permite lectura de MD > 140 KB cuando especifica StartLine..EndLine acotado",
            ),
            (
                {"toolCall": {"name": "read_file", "args": {"Path": str(md_chico)}}},
                info_verde,
                "allow",
                "Permite lectura de MD pequeno",
            ),
            (
                {"toolCall": {"name": "read_file", "args": {"Path": str(md_grande)}}},
                info_rojo,
                "deny",
                "Bloquea lectura pesada en Zona Roja",
            ),
        ]

        for payload, info, esperado, desc in casos_tool:
            res = evaluar_pre_tool_use(payload, info, tmp_dir)
            got = res.get("decision")
            ok = got == esperado
            fallos += 0 if ok else 1
            print(f"  [{'ok ' if ok else 'FALLA'}] decision={got:<5} esperado={esperado:<5} — {desc}")

    print(f"\nselftest: {'TODO OK' if not fallos else f'{fallos} FALLO(S)'}")
    return 0 if not fallos else 1


def main() -> None:
    ap = argparse.ArgumentParser(prog="context_budget_guard.py")
    ap.add_argument(
        "--event",
        choices=["pre-invocation", "pre-tool-use"],
        default="pre-invocation",
        help="Tipo de evento de hook de Antigravity",
    )
    ap.add_argument("--status", action="store_true", help="Muestra el consumo de tokens de la sesion mas reciente")
    ap.add_argument("--selftest", action="store_true", help="Ejecuta bateria de pruebas internas")
    args = ap.parse_args()

    if args.selftest:
        sys.exit(selftest())

    if args.status:
        tr = encontrar_transcript_mas_reciente()
        info = estimar_tokens_transcript(tr)
        print(json.dumps(info, indent=2, ensure_ascii=False))
        sys.exit(0)

    bruto = sys.stdin.read() if not sys.stdin.isatty() else ""
    cwd = Path(os.getcwd())
    raiz = raiz_workspace(cwd)

    if not bruto.strip():
        # Sin payload en stdin: responder con JSON valido vacio o allow
        salida = {"decision": "allow"} if args.event == "pre-tool-use" else {}
        print(json.dumps(salida))
        sys.exit(0)

    try:
        payload = json.loads(bruto)
    except json.JSONDecodeError:
        salida = {"decision": "allow"} if args.event == "pre-tool-use" else {}
        print(json.dumps(salida))
        sys.exit(0)

    ruta_tr = resolver_transcript(payload)
    info_tokens = estimar_tokens_transcript(ruta_tr)

    if args.event == "pre-invocation":
        respuesta = evaluar_pre_invocation(info_tokens)
        log_guard(
            raiz,
            "PreInvocation",
            info_tokens["nivel"],
            f"tokens~{info_tokens['tokens_estimados']} ({info_tokens['porcentaje']}%)",
        )
        print(json.dumps(respuesta, ensure_ascii=False))
        sys.exit(0)

    # pre-tool-use
    respuesta = evaluar_pre_tool_use(payload, info_tokens, cwd)
    veredicto = respuesta.get("decision", "allow").upper()
    log_guard(
        raiz,
        "PreToolUse",
        veredicto,
        f"tokens~{info_tokens['tokens_estimados']} reason={respuesta.get('reason', 'ok')[:80]}",
    )
    print(json.dumps(respuesta, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    main()
