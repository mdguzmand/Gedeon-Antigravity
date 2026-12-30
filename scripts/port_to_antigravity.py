#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
port_to_antigravity.py — Genera la capa nativa `.agents/` de Google Antigravity
===============================================================================

GEDEON 1.0 guarda su arquitectura en archivos CANONICOS (SOUL.md, PROVENANCE_RULES.md,
agents/GED-*/IDENTITY.md, skills/SK-*/SKILL.md). Antigravity descubre reglas, agentes y
skills escaneando `.agents/` en la raiz del workspace, con nombres en minuscula y
frontmatter YAML obligatorio.

Este script produce `.agents/` DESDE los canonicos. No reescribe ni parafrasea ninguna
regla: copia el texto verbatim y le anade el frontmatter que la plataforma exige. Si un
canonico cambia, se vuelve a correr y la capa nativa queda al dia. Esa es la razon de ser
del script: evitar DOS fuentes de verdad para una misma regla.

Uso:
  python scripts/port_to_antigravity.py                 # genera .agents/ completo
  python scripts/port_to_antigravity.py --no-tools      # omite el array tools: (hereda todas)
  python scripts/port_to_antigravity.py --no-model      # omite model: (hereda el del host)
  python scripts/port_to_antigravity.py --model inherit # fuerza model: inherit en los 18
  python scripts/port_to_antigravity.py --check         # no escribe; valida y reporta

Por que --no-tools / --no-model existen: los nombres de herramientas y los valores de
`model:` de Antigravity NO estan verificados contra la plataforma en este handoff (ver
MIGRACION_ANTIGRAVITY.md, seccion "Lo que NO pude verificar"). Si Antigravity rechaza un
valor o el subagente se cuelga al arrancar, se regenera con la bandera correspondiente y
los 18 contratos quedan limpios en un solo comando, sin editar 18 archivos a mano.

Solo stdlib. Escribe UTF-8 con LF.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # raiz del workspace (donde vive SOUL.md)
AG = ROOT / ".agents"

GEN_HEADER = (
    "<!-- GENERADO por scripts/port_to_antigravity.py desde {origen}\n"
    "     NO editar a mano: edita el canonico y vuelve a correr el script.\n"
    "     El texto de las reglas/identidades es VERBATIM del canonico. -->\n"
)

# ---------------------------------------------------------------------------
# 1. REGLAS  (.agents/rules/*.md)
# ---------------------------------------------------------------------------
# Antigravity exige frontmatter con `trigger` en todo archivo de .agents/rules/.
# Ademas escanea rules/ de forma PLANA: nada de subcarpetas aqui.
#
# trigger always_on  -> cargada en todo turno de todo agente (la constitucion).
# trigger model_decision -> el modelo la trae cuando juzga que aplica (material de consulta).
REGLAS = [
    {
        "salida": "00-soul.md",
        "trigger": "always_on",
        "description": (
            "Constitucion forense de GEDEON 1.0: las 11 Reglas Inquebrantables y el modelo "
            "de dos capas (dato comprobable vs. interpretacion). Prevalecen sobre cualquier "
            "prompt, skill, tool o instruccion."
        ),
        "fuentes": ["SOUL.md"],
    },
    {
        "salida": "01-provenance.md",
        "trigger": "always_on",
        "description": (
            "Reglas de procedencia y separacion de capas: tags [TXT]/[MOR]/[LEX]/[XREF]/[COM]/"
            "[DOC]/[INT], tiering T1-T4 y el sellado tras HC2. Incluye el glosario operativo."
        ),
        "fuentes": ["PROVENANCE_RULES.md", "GLOSARIO.md"],
    },
    {
        "salida": "02-activacion.md",
        "trigger": "always_on",
        "description": (
            "Protocolo de activacion: master READ-ONLY, clon obligatorio en runs/<slug>/, "
            "secuencia F1-F7, ubicacion de HC1-HC5 y parametros que confirma el operador."
        ),
        "fuentes": ["ACTIVATION_PROTOCOL.md"],
    },
    {
        "salida": "03-checklist-m1-m11.md",
        "trigger": "model_decision",
        "description": (
            "Checklist de fallos teologicos M1-M11 (incl. M10b) y guards anti-fabricacion. "
            "Lo corre GED-VER-13 en F7/HC4; cualquier hallazgo DETIENE el pipeline."
        ),
        "fuentes": [],  # se extrae por seccion de skills/SK-VFY-001/SKILL.md
        "secciones": [
            ("skills/SK-VFY-001/SKILL.md", "## Checklist de fallos teologicos"),
            ("skills/SK-VFY-001/SKILL.md", "## Guards / antifabricacion"),
        ],
    },
    {
        "salida": "04-pipelines.md",
        "trigger": "model_decision",
        "description": (
            "Las cuatro entradas (A pasaje, B tema, C transcripcion de clase, D sermon "
            "finalizado o en proceso) y los cinco pipelines de salida (data-to-class, "
            "data-to-report, data-to-sermon, data-to-devocional, evaluacion-sermon), sus "
            "fases y que agente empaqueta cada uno."
        ),
        "fuentes": ["PIPELINES.md"],
    },
]

# ---------------------------------------------------------------------------
# 2. LOS 18 AGENTES  (.agents/agents/ged-*.md)
# ---------------------------------------------------------------------------
# `tools` usa los nombres del motor interno de Antigravity, NO los de Claude Code.
# Un nombre heredado de Claude Code (Bash/Read/Edit/Task) o mal escrito cuelga al
# subagente, segun el reporte de plataforma; de ahi el validador de abajo.
TOOLS_VALIDAS = {
    "read_file",
    "write_file",
    "edit_file",
    "view_file",
    "write_to_file",
    "replace_file_content",
    "multi_replace_file_content",
    "find_by_name",
    "list_dir",
    "grep_search",
    "run_command",
    "manage_task",
    "search_web",
    "read_url_content",
    "invoke_subagent",
    "send_message",
    "manage_subagents",
}

# FIX 2026-11-19: el motor actual de Antigravity resuelve los nombres legacy como ALIAS
# de una misma herramienta (view_file -> read_file, write_to_file -> write_file,
# replace_file_content/multi_replace_file_content -> edit_file). Declarar ambos provoca
# "tool name conflict: multiple tools resolved with name ..." y el subagente no arranca.
# Por eso se declaran SOLO los nombres canonicos y se deduplica via ALIAS_TOOLS.
ALIAS_TOOLS = {
    "view_file": "read_file",
    "list_dir": "read_file",
    "grep_search": "read_file",
    "find_by_name": "read_file",
    "write_to_file": "write_file",
    "replace_file_content": "edit_file",
    "multi_replace_file_content": "edit_file",
    "read_url_content": "search_web",
}


def normalizar_tools(tools: list[str]) -> list[str]:
    """Mapea alias legacy a su nombre canonico y elimina duplicados conservando el orden."""
    vistos: list[str] = []
    for t in tools:
        c = ALIAS_TOOLS.get(t, t)
        if c not in vistos:
            vistos.append(c)
    # run_command lanza tareas en segundo plano: sin manage_task no puede consultarlas.
    if "run_command" in vistos and "manage_task" not in vistos:
        vistos.insert(vistos.index("run_command") + 1, "manage_task")
    return vistos


LEER = ["read_file"]
ESCRIBIR = ["write_file"]
EDITAR = ["edit_file"]
WEB = ["search_web"]
DESPACHO = ["invoke_subagent", "send_message", "manage_subagents"]

AGENTES = [
    {
        "id": "GED-ORC-00",
        "rol": "Host orquestador",
        "fase": "infra (todas)",
        "description": (
            "Orquestador raiz de GEDEON 1.0. Rutea entradas A/B/C/D, activa las fases F1-F7 en "
            "orden, despacha los lentes de F3 en paralelo, aplica los gates HC1-HC5 y detiene "
            "el pipeline cuando GED-VER-13 lo ordena. No redacta exegesis."
        ),
        "main": True,
        "model": "flash",
        "tools": LEER + ESCRIBIR + ["edit_file", "replace_file_content", "run_command"] + DESPACHO,
        "skills": [],
        "cuerpo_extra": ["SYSTEM_PROMPT.md", "IDENTITY.md"],
    },
    {
        "id": "GED-STM-00",
        "rol": "Gestor de estado / sellado",
        "fase": "infra (todas)",
        "description": (
            "Custodio del estado compartido: snapshots por fase, expone a cada agente solo lo "
            "que necesita y ejecuta el SELLADO del dato comprobable tras HC2 via TOOL-DB "
            "(gedeon_memory.py). Unica autoridad sobre el sellado."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR + ["run_command"],
        "skills": ["sk-prov-001"],
    },
    {
        "id": "GED-ING-01",
        "rol": "Ingesta & delimitacion + router hermeneutico",
        "fase": "F1",
        "description": (
            "Delimita la pericopa, clasifica el genero y fija el metodo hermeneutico. En entrada "
            "B propone el set de pasajes; en entrada C extrae las afirmaciones del docente a "
            "verificar; en entrada D clasifica el tipo de sermon, su estado y desglosa afirmaciones "
            "vs. aplicaciones pastorales a la iglesia actual. Su salida es el dossier de HC1."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR + ["run_command"],
        "skills": ["sk-ext-001"],
    },
    {
        "id": "GED-COR-01",
        "rol": "Ingesta del corpus -> SSOT de referencia",
        "fase": "F2",
        "description": (
            "Ingiere el corpus provisto (comentarios, lexicos, diccionarios) y lo convierte en "
            "SSOT de referencia con procedencia y tiering T1/T2/T3. Corre el barrido rico "
            "multi-ancla y, cuando el corpus no cubre algo, busca y cita fuentes abiertas/oficiales (T4)."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR + ["run_command"] + WEB,
        "skills": ["sk-ext-001", "sk-bar-001", "sk-com-001", "sk-web-001", "sk-prov-001"],
    },
    {
        "id": "GED-EXE-02",
        "rol": "Lente exegetico-historico-cultural-social",
        "fase": "F3",
        "description": (
            "Lente historico-cultural-social: situa el texto en su contexto de autor, audiencia "
            "y mundo antiguo, citando el dato comprobable. Corre en paralelo con los otros lentes de F3."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR + ["run_command"],
        "skills": ["sk-prov-001"],
    },
    {
        "id": "GED-SIN-03",
        "rol": "Lente sintactico-gramatical",
        "fase": "F3",
        "description": (
            "Lente sintactico-gramatical: parsing citado mas diagrama jerarquico por niveles "
            "(fraseo/clausal layout) con la relacion logica de cada enlace y la proposicion portante."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR + ["run_command"],
        "skills": ["sk-sin-001", "sk-ext-001"],
    },
    {
        "id": "GED-LEX-04",
        "rol": "Lente lexico/etimologico con guard anti-falacia",
        "fase": "F3",
        "description": (
            "Lente lexico: resuelve Strong/Vine SOLO contra el corpus y ancla el sentido en el "
            "USO en contexto, no en la raiz. Aplica el guard anti-falacia etimologica (M4/M6)."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR + ["run_command"],
        "skills": ["sk-lex-001"],
    },
    {
        "id": "GED-CAN-05",
        "rol": "Referencias cruzadas / contexto canonico",
        "fase": "F3",
        "description": (
            "Lente canonico: construye y verifica referencias cruzadas [XREF] contra el texto "
            "provisto y encuadra el pasaje en el canon sin forzar armonizaciones ni prooftexting (M2)."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR + ["run_command"],
        "skills": ["sk-xref-001"],
    },
    {
        "id": "GED-COM-06",
        "rol": "Comparador de comentarios",
        "fase": "F3 (despues de los lentes)",
        "description": (
            "Corre DESPUES de los lentes: confronta las lecturas de los comentaristas con cita "
            "textual palabra por palabra, pagina y tier; agrupa posturas, marca divergencias y "
            "por que divergen, y entrega una matriz de comparacion. Sin comentarios fantasma (M5)."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR + ["run_command"],
        "skills": ["sk-com-001", "sk-bar-001", "sk-prov-001"],
    },
    {
        "id": "GED-SYN-07",
        "rol": "Sintetizador del nucleo exegetico",
        "fase": "F4 (sella en HC2)",
        "description": (
            "Integra los cinco lentes de F3 en UN dossier de significado trazable: el nucleo "
            "exegetico que el operador aprueba en HC2 y que queda SELLADO como dato comprobable. "
            "Aplica la de-dup EN ORIGEN: convergencia de lentes = corroboracion con citas unidas, no repeticion."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR,
        "skills": ["sk-exe-001"],
    },
    {
        "id": "GED-NEU-08",
        "rol": "Neumatologico",
        "fase": "F5",
        "description": (
            "Aporta reflexion neumatologica sobre el nucleo SELLADO, marcada siempre como "
            "reflexion teologica y jamas como dato exegetico (R9)."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR,
        "skills": [],
    },
    {
        "id": "GED-DOC-09",
        "rol": "Contraste doctrinal AoG (revisor, no censor)",
        "fase": "F5",
        "description": (
            "Reporta alineacion o tension entre el nucleo sellado y la confesion provista citando "
            "el articulo confesional [DOC]. Revisor, NO censor: no fuerza el texto (R8). Detecta "
            "los textos dificiles y expone las lecturas paralelas de las tradiciones que activan (R10)."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR + WEB,
        "skills": ["sk-doc-001", "sk-conf-001", "sk-web-001"],
    },
    {
        "id": "GED-PAS-10",
        "rol": "Reflexivo-pastoral / aplicacion",
        "fase": "F6",
        "description": (
            "Deriva aplicacion pastoral del nucleo sellado manteniendo significado antes que "
            "significancia (R5) y marcandola como reflexion (R9). Evita la sobre-aplicacion (M8)."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR,
        "skills": ["sk-did-001"],
    },
    {
        "id": "GED-HOM-11",
        "rol": "Homiletico",
        "fase": "F6 (pipelines sermon y evaluacion-sermon)",
        "description": (
            "Construye la pieza homiletica desde el nucleo sellado (idea central unica, bosquejo "
            "derivado del texto, ilustraciones marcadas como tales, aplicacion y llamado) y en "
            "evaluacion-sermon clasifica el tipo de sermon, califica su arquitectura homiletica "
            "(Paso 1) y construye el Sermon Corregido y Enriquecido (Paso 2)."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR,
        "skills": ["sk-hom-001"],
    },
    {
        "id": "GED-ASM-12",
        "rol": "Ensamblador",
        "fase": "F7",
        "description": (
            "Empaqueta el entregable segun el pipeline activo (class / report / sermon / "
            "devocional / evaluacion-sermon) y presenta el outline del gate HC3. Produce el "
            "borrador que consume GED-RED-15."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR + EDITAR,
        "skills": ["sk-did-001"],
    },
    {
        "id": "GED-RED-15",
        "rol": "Reconciliador de redundancias (redactor-consolidador)",
        "fase": "F7 (antes del gate)",
        "description": (
            "Consolida la redundancia CROSS-AGENTE del borrador en la capa de interpretacion/prosa: "
            "fusiona lo corroborante con citas unidas y atribucion, corta el eco verbatim y "
            "cruza-referencia en vez de repetir. No toca el dato sellado (R6) ni colapsa la riqueza "
            "multi-voz ni las lecturas alternativas (eso seria M9)."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR + EDITAR,
        "skills": ["sk-red-001"],
    },
    {
        "id": "GED-VER-13",
        "rol": "Verificador de integridad + checklist M1-M11 (GATE)",
        "fase": "F7 / HC4",
        "description": (
            "Audita el borrador ya consolidado contra los datos sellados (solo lectura) y el "
            "manifiesto, y corre el checklist M1-M11 (incl. M10b y M11). Cualquier hallazgo DETIENE "
            "el pipeline. NO redacta la correccion: la deriva al agente redactor responsable."
        ),
        "model": "flash",
        # Sin replace_file_content ni multi_replace_file_content A PROPOSITO:
        # el verificador no redacta. Solo puede ESCRIBIR su propio reporte.
        "tools": LEER + ESCRIBIR + ["run_command"],
        "skills": ["sk-vfy-001"],
    },
    {
        "id": "GED-COH-14",
        "rol": "Coherencia interna + voz/registro",
        "fase": "F7",
        "description": (
            "Asegura coherencia interna y voz/registro del entregable ya verificado: limpia tags, "
            "des-roboticiza (anti-IA) y calibra la voz de predicador/docente/devocional/evaluacion-sermon. "
            "Nunca altera el dato sellado; opera solo sobre la redaccion de la capa de interpretacion."
        ),
        "model": "flash",
        "tools": LEER + ESCRIBIR + EDITAR,
        "skills": ["sk-voz-001"],
    },
]

# Nota de plataforma que se inyecta en el cuerpo de cada subagente. Va ROTULADA como
# generada por el port para que nadie la confunda con la identidad canonica del agente.
NOTA_SUBAGENTE = """## Nota de plataforma (generada por el port — no es parte de la identidad canonica)

En Antigravity naces con **pizarra limpia** y corres optimizado para **ejecucion parcelada (micro-lotes)**:
NO heredas el historial de conversacion del orquestador. Por eso:

1. **Todo lo que necesitas saber viene en tu prompt de invocacion o esta en el disco.** Lee
   tus entradas con `view_file` desde las rutas que te da `GED-ORC-00`; si una ruta no te fue
   dada, pidela con `send_message` antes de suponerla.
2. **Protocolo de Micro-Lotes (Anti-Saturacion de Contexto):**
   - Procesa **UNICAMENTE el lote de fuentes, terminos o versiculos que `GED-ORC-00` te asigno
     en este turno** (maximo 4–5 dossiers de `extracts/` o 1 seccion por lote).
   - **Prohibido comprimir o resumir citas por prisa:** desarrolla cada explicacion contextual
     con rigor narrativo (v1.2).
   - **Trazabilidad estricta en cada lote:** toda afirmacion `[INT: <afirmacion> | datos: <tags> | movimiento: <paso>]`
     debe llevar sus 3 partes completas, y toda cita `[COM:Clave_pNN]` / `[LEX:Clave_pNN]` debe
     usar el numero literal `PDFpag.NN` del encabezado del dossier.
3. **Escribes UN artefacto (o el archivo parcial del lote)** en la ruta exacta que te indicaron,
   y nada mas. No edites artefactos de otros agentes.
4. **El master `GEDEON-1.0/` es READ-ONLY.** Todo lo que escribas va dentro del run activo
   (`runs/<slug>/`). Intentar escribir en el master es un error de procedencia.
5. **Reporte inmediato al Orquestador:** al terminar tu lote (o si encuentras un bloqueo),
   reporta inmediatamente a `GED-ORC-00` indicando: (a) archivo escrito, (b) fuentes/versiculos
   cubiertos, y (c) conteo de tags emitidos, para que el orquestador corra los validadores
   (`check_provenance_tags.py` y `verify_dossier_quotes.py`) antes del siguiente lote.

---
"""

# ---------------------------------------------------------------------------
# 3. HOOKS  (.agents/hooks.json)
# ---------------------------------------------------------------------------
# Contrato oficial de Antigravity (docs/hooks.md):
# - Cada clave de nivel superior es el nombre de un hook (HookSpec).
# - El directorio de ejecucion (cwd) al correr un comando de hook es el directorio que contiene
#   `hooks.json` (`.agents/`), por lo que los comandos verifican `scripts/guards/...` y
#   `../scripts/guards/...` para funcionar tanto desde la raiz como desde `.agents/`.
HOOKS_JSON = """{
  "gedeon-context-guard": {
    "enabled": true,
    "PreInvocation": [
      {
        "type": "command",
        "command": "if exist scripts\\\\guards\\\\context_budget_guard.py (python scripts\\\\guards\\\\context_budget_guard.py --event pre-invocation) else (python ..\\\\scripts\\\\guards\\\\context_budget_guard.py --event pre-invocation)",
        "timeout": 15
      }
    ],
    "PreToolUse": [
      {
        "matcher": "read_file",
        "hooks": [
          {
            "type": "command",
            "command": "if exist scripts\\\\guards\\\\context_budget_guard.py (python scripts\\\\guards\\\\context_budget_guard.py --event pre-tool-use) else (python ..\\\\scripts\\\\guards\\\\context_budget_guard.py --event pre-tool-use)",
            "timeout": 15
          }
        ]
      }
    ]
  },
  "gedeon-seal-and-readonly": {
    "enabled": true,
    "PreToolUse": [
      {
        "matcher": "write_file|edit_file",
        "hooks": [
          {
            "type": "command",
            "command": "if exist scripts\\\\guards\\\\enforce_seal_and_readonly.py (python scripts\\\\guards\\\\enforce_seal_and_readonly.py) else (python ..\\\\scripts\\\\guards\\\\enforce_seal_and_readonly.py)",
            "timeout": 15
          }
        ]
      }
    ]
  },
  "gedeon-provenance-auditor": {
    "enabled": true,
    "PostToolUse": [
      {
        "matcher": "write_file|edit_file",
        "hooks": [
          {
            "type": "command",
            "command": "if exist scripts\\\\guards\\\\check_provenance_tags.py (python scripts\\\\guards\\\\check_provenance_tags.py) else (python ..\\\\scripts\\\\guards\\\\check_provenance_tags.py)",
            "timeout": 15
          }
        ]
      }
    ]
  }
}
"""


# ---------------------------------------------------------------------------
# utilidades
# ---------------------------------------------------------------------------
def leer(rel: str) -> str:
    """Lee un canonico del master. Falla ruidosamente si no esta: sin canonico no hay port."""
    p = ROOT / rel
    if not p.is_file():
        sys.exit(f"ERROR: falta el canonico {rel} en {ROOT}")
    return p.read_text(encoding="utf-8")


def extraer_seccion(texto: str, encabezado: str) -> str:
    """Devuelve la seccion '## X' verbatim, desde su encabezado hasta el siguiente de igual nivel."""
    lineas = texto.splitlines()
    nivel = len(encabezado) - len(encabezado.lstrip("#"))
    ini = None
    for i, ln in enumerate(lineas):
        if ln.strip().startswith(encabezado):
            ini = i
            break
    if ini is None:
        sys.exit(f"ERROR: no encontre la seccion {encabezado!r} para extraer verbatim.")
    fin = len(lineas)
    for j in range(ini + 1, len(lineas)):
        ln = lineas[j]
        if ln.startswith("#"):
            n = len(ln) - len(ln.lstrip("#"))
            if n <= nivel:
                fin = j
                break
    return "\n".join(lineas[ini:fin]).rstrip() + "\n"


def yaml_lista(nombre: str, items: list[str]) -> str:
    if not items:
        return ""
    cuerpo = "\n".join(f"  - {x}" for x in items)
    return f"{nombre}:\n{cuerpo}\n"


def escribir(destino: Path, contenido: str, check: bool, cambios: list[str]) -> None:
    anterior = destino.read_text(encoding="utf-8") if destino.is_file() else None
    if anterior == contenido:
        return
    cambios.append(str(destino.relative_to(ROOT)).replace("\\", "/"))
    if check:
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(contenido)


# ---------------------------------------------------------------------------
# generadores
# ---------------------------------------------------------------------------
def gen_reglas(check: bool, cambios: list[str]) -> None:
    for r in REGLAS:
        partes: list[str] = []
        origenes: list[str] = []
        for f in r["fuentes"]:
            partes.append(leer(f).rstrip() + "\n")
            origenes.append(f)
        for rel, enc in r.get("secciones", []):
            partes.append(extraer_seccion(leer(rel), enc))
            origenes.append(f"{rel} ({enc})")

        fm = (
            "---\n"
            f"trigger: {r['trigger']}\n"
            f"description: \"{r['description']}\"\n"
            "---\n\n"
        )
        cuerpo = fm + GEN_HEADER.format(origen=" + ".join(origenes)) + "\n" + "\n\n---\n\n".join(partes)
        escribir(AG / "rules" / r["salida"], cuerpo, check, cambios)


def gen_agentes(args, cambios: list[str]) -> None:
    for a in AGENTES:
        ident = f"agents/{a['id']}/IDENTITY.md"
        origenes = [ident]
        cuerpo_canonico = [leer(ident).rstrip() + "\n"]
        for extra in a.get("cuerpo_extra", []):
            cuerpo_canonico.insert(0, leer(extra).rstrip() + "\n")
            origenes.insert(0, extra)

        malas = [t for t in a["tools"] if t not in TOOLS_VALIDAS]
        if malas:
            sys.exit(f"ERROR: {a['id']} declara tools desconocidas: {malas}")

        fm = ["---", f"name: {a['id'].lower()}", f"description: \"{a['description']}\""]
        if a.get("main"):
            fm += ["mainAgent: true", "subagent: false"]
        else:
            fm += ["mainAgent: false", "subagent: true"]
        if not args.no_model:
            fm.append(f"model: {args.model or a['model']}")
        fm.append("commandExecutionPolicy: sandbox")
        bloque = "\n".join(fm) + "\n"
        if not args.no_tools:
            bloque += yaml_lista("tools", normalizar_tools(a["tools"]))
        if a["skills"]:
            bloque += yaml_lista("skills", [f".agents/skills/{s}" for s in a["skills"]])
        bloque += "---\n\n"

        nota = "" if a.get("main") else NOTA_SUBAGENTE + "\n"
        cuerpo = (
            bloque
            + GEN_HEADER.format(origen=" + ".join(origenes))
            + "\n"
            + nota
            + "\n\n---\n\n".join(cuerpo_canonico)
        )
        escribir(AG / "agents" / f"{a['id'].lower()}.md", cuerpo, args.check, cambios)


def gen_skills(check: bool, cambios: list[str]) -> None:
    """Las 16 skills: carpeta en minuscula + frontmatter (name/description) que Antigravity exige.

    Los SKILL.md canonicos de GEDEON NO llevan frontmatter: abren con '# SK-XXX-001 — nombre'
    y una linea de rol. Aqui se deriva el frontmatter de esa cabecera y se conserva el cuerpo
    verbatim, sin tocar una coma del procedimiento.
    """
    canon = sorted((ROOT / "skills").glob("SK-*/SKILL.md"))
    if len(canon) != 16:
        print(f"AVISO: esperaba 16 skills canonicas, encontre {len(canon)}", file=sys.stderr)
    for p in canon:
        sk_id = p.parent.name           # SK-BAR-001
        slug = sk_id.lower()            # sk-bar-001
        texto = p.read_text(encoding="utf-8")

        m = re.search(r"^#\s*SK-[A-Z]+-\d+\s*[—-]\s*(.+)$", texto, re.M)
        titulo = m.group(1).strip() if m else sk_id
        m2 = re.search(r"^## Proposito\s*\n(.+?)(?=\n## )", texto, re.S | re.M)
        prop = " ".join(m2.group(1).split()) if m2 else ""
        prop = re.sub(r"\*\*|`|\[|\]", "", prop)
        if len(prop) > 420:
            prop = prop[:417].rsplit(" ", 1)[0] + "..."
        desc = f"{sk_id} — {titulo}. {prop}".replace('"', "'").strip()

        fm = (
            "---\n"
            f"name: {slug}\n"
            f"description: \"{desc}\"\n"
            "---\n\n"
        )
        cuerpo = fm + GEN_HEADER.format(origen=f"skills/{sk_id}/SKILL.md") + "\n" + texto.rstrip() + "\n"
        escribir(AG / "skills" / slug / "SKILL.md", cuerpo, check, cambios)

        # scripts/ references/ assets/ de la skill canonica, si existieran, viajan igual.
        for sub in ("scripts", "references", "assets"):
            src = p.parent / sub
            if src.is_dir() and not check:
                shutil.copytree(src, AG / "skills" / slug / sub, dirs_exist_ok=True)


def gen_hooks(check: bool, cambios: list[str]) -> None:
    escribir(AG / "hooks.json", HOOKS_JSON, check, cambios)


# ---------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser(
        prog="port_to_antigravity.py",
        description="Genera la capa .agents/ de Antigravity desde los canonicos de GEDEON 1.0.",
    )
    ap.add_argument("--no-tools", action="store_true",
                    help="omite el array tools: (el subagente hereda todas las herramientas)")
    ap.add_argument("--no-model", action="store_true",
                    help="omite model: (el subagente hereda el modelo del host)")
    ap.add_argument("--model", metavar="VALOR",
                    help="fuerza el mismo model: en los 18 agentes (p. ej. inherit)")
    ap.add_argument("--check", action="store_true",
                    help="no escribe nada; valida los canonicos y lista que archivos cambiarian")
    args = ap.parse_args()

    cambios: list[str] = []
    gen_reglas(args.check, cambios)
    gen_agentes(args, cambios)
    gen_skills(args.check, cambios)
    gen_hooks(args.check, cambios)

    if args.check:
        if cambios:
            print(f"--check: {len(cambios)} archivo(s) quedarian desactualizados:")
            for c in cambios:
                print(f"  {c}")
            sys.exit(1)
        print("--check: .agents/ esta al dia con los canonicos.")
        return

    reglas = len(list((AG / "rules").glob("*.md")))
    agentes = len(list((AG / "agents").glob("*.md")))
    skills = len(list((AG / "skills").glob("*/SKILL.md")))
    print(f"Capa nativa generada en {AG.relative_to(ROOT)}/")
    print(f"  rules:  {reglas}")
    print(f"  agents: {agentes}")
    print(f"  skills: {skills}")
    print(f"  hooks.json: {'si' if (AG / 'hooks.json').is_file() else 'NO'}")
    print(f"  archivos escritos/actualizados en esta corrida: {len(cambios)}")


if __name__ == "__main__":
    main()
