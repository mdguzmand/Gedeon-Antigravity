# MIGRACION_ANTIGRAVITY.md — auditoría de la guía de Gemini y decisiones del port

Este documento responde a la *Guía Técnica de Migración y Handoff* que preparó Gemini, punto
por punto, con el repositorio delante. Tiene cuatro partes: lo que la guía acertó, lo que
corregí, lo que la guía afirma sobre la plataforma y yo no pude comprobar, y las
contradicciones que encontré dentro del propio master y que te toca resolver a ti.

**Alcance de la verificación.** Comprobé todo lo que se puede comprobar leyendo
`D:\GEDEON-1.0`: conteos, nombres de archivo, esquema de la base, patrones de exclusión,
contenido de las reglas. No tengo acceso a una instalación de Google Antigravity, así que
ninguna afirmación de la guía sobre el formato de sus archivos de configuración, los nombres
de sus herramientas internas o el esquema de sus hooks está verificada aquí. La sección 3
las lista una por una con su plan de contingencia.

---

## 1. Lo que la guía acertó

| Afirmación de la guía | Comprobado contra |
|---|---|
| 18 agentes | `agents/` tiene 18 carpetas, cada una con su `IDENTITY.md` |
| 16 skills | `skills/SK-*/SKILL.md` devuelve 16 archivos |
| 7 tools | `TOOLS.md` §1: TOOL-COR, TOOL-LEX, TOOL-MOR, TOOL-XREF, TOOL-DB, TOOL-IO, TOOL-WEB |
| 5 compuertas humanas HC1–HC5 | `ACTIVATION_PROTOCOL.md` §2 y `AGENTS.md` §5 |
| 1.480 obras | `config/corpus_manifest.json`, `manifest_version` 1.2, `total` 1480 |
| 662.112 páginas | suma del campo `paginas` de las 1.480 entradas |
| 100 obras escaneadas y 2 con error | `legibilidad`: texto 1369, escaneado 100, texto-ocr 5, mixto 4, error 2 |
| ~12,8 GB de corpus | suma del campo `mb`: 12.791 MB |
| Master READ-ONLY, estudio en un clon `runs/<slug>/` | `ACTIVATION_PROTOCOL.md` §1 y `new_run.py` |
| Sellado del dato comprobable tras HC2 | `gedeon_memory.py`: columna `substrate.frozen`, `freeze_substrate()`, `is_frozen()` y el guard `FrozenSubstrateError` en `add_substrate()` y `add_citation()` |
| Columna forense de dos capas | `SOUL.md` y `PROVENANCE_RULES.md` §1 |
| El verificador no redacta | `AGENTS.md` §1 y `skills/SK-VFY-001/SKILL.md` |

La lectura de fondo de la guía también es correcta: el riesgo de la plataforma es la
autonomía del agente, y la respuesta es encadenar por software lo que en Claude Code
dependía de la disciplina del agente. Los dos candados que propone (master inmutable y
dato sellado) son los dos que importan, y los implementé.

---

## 2. Correcciones a la guía

### 2.1 El CLI de sellado que la guía invoca no existe

La guía pide al operador `python gedeon_memory.py --seal-hc2` (§8) y al hook consultar
`hc2_sealed = 1` en SQLite (§6.2). Ninguna de las dos cosas existe:

- El parser de `gedeon_memory.py` (`_build_parser`) expone **un solo subcomando: `init`**.
  No hay `--seal-hc2` ni `--reopen-hc2`.
- La columna se llama `substrate.frozen`, no `hc2_sealed`, y vive en la tabla `substrate`,
  por fila de dato comprobable. El sellado se ejecuta desde Python con
  `freeze_substrate(db_path, run_id)` y se consulta con `is_frozen(db_path, run_id)`.
- El módulo advierte además algo que la guía pasa por alto: aprobar HC2 con
  `set_checkpoint()` **no sella por sí solo**. Son dos actos distintos.

**Qué hice.** El candado `scripts/guards/enforce_seal_and_readonly.py` consulta
`is_frozen()` por import tardío, y acepta como alternativa un sentinela `.hc2_sealed` en la
carpeta del run, para que el sello funcione también donde la base del run no esté creada.

**Qué queda pendiente.** Si quieres el one-liner del operador que promete la guía, hay que
añadir los subcomandos `seal-hc2` y `reopen-hc2` al CLI de `gedeon_memory.py`. Es media
hora de trabajo y no lo hice: cambia una pieza del master, y eso es decisión tuya.

### 2.2 La memoria raíz ya está en el formato de Antigravity

La guía abre con la fila `CLAUDE.md → AGENTS.md` como primer trabajo de migración. El master
**no tiene `CLAUDE.md`**: su memoria raíz es `AGENTS.md`, el mismo nombre que Antigravity
descubre. Esa conversión cuesta cero. (El `CLAUDE.md` que existe es el global tuyo en
`~/.claude`, ajeno al proyecto, y se queda donde está.)

### 2.3 AGENTS.md no es un archivo para fusionar

La guía propone (§2.1) que `AGENTS.md` sea la fusión de `SYSTEM_PROMPT.md` + `IDENTITY.md` +
`PIPELINES.md`. `AGENTS.md` ya existe y ya tiene dueño: es el registro del enjambre, con el
roster de los 18, el mapa de fases, el grafo de handoff y la ubicación de los checkpoints.
Fusionar los otros tres encima lo destruiría.

**Reparto que usé:**

| Canónico | Destino en Antigravity |
|---|---|
| `AGENTS.md` | se queda tal cual como memoria raíz del workspace |
| `SYSTEM_PROMPT.md` + `IDENTITY.md` | cuerpo de `.agents/agents/ged-orc-00.md` (el host) |
| `PIPELINES.md` | `.agents/rules/04-pipelines.md`, `trigger: model_decision` |

### 2.4 Las 16 skills no tienen frontmatter que renombrar

La guía (§5) habla solo de pasar `SK-BAR-001` a minúsculas en el campo `name:`. Los 16
`SKILL.md` del master **no tienen YAML**: abren con `# SK-BAR-001 — barrido-rico-de-corpus`
y una línea de rol en blockquote. El frontmatter hay que crearlo, no renombrarlo.

El port lo deriva de esa cabecera: `name` del id en minúsculas, `description` del título más
el primer párrafo de `## Proposito`, recortado. El cuerpo viaja verbatim.

### 2.5 new_run.py no necesita el cambio que pide la guía

La guía (§2.2) pide actualizar `new_run.py` para que copie o enlace `.agents/` dentro de cada
clon. Sus `IGNORE_PATTERNS` excluyen `runs`, `corpus`, `.git`, `__pycache__`, `*.pyc`,
`*.db`, `.pytest_cache`, `.mypy_cache` y `.cache`. `.agents` no está en esa lista, de modo
que `shutil.copytree` ya se la lleva. Con el master en la raíz del workspace (ver 2.6), cada
run clonado nace con su propia capa nativa y su propio `hooks.json`. Cero cambios.

### 2.6 La estructura de directorios del port difiere de la de la guía

La guía (§2.1) dibuja el workspace en `runs/<estudio_activo>/`, con `config/` y `ssot/`
dentro del run y los working docs en `ssot/working_docs/`. Dos problemas:

1. Los 16 runs que ya existen guardan sus working docs **planos en la raíz del run**, con
   nombres `F1_*`, `F3_*`, `_f1_*`, `_f2_*`. Ningún run usa `ssot/working_docs/`.
   Reestructurar rompería los 16 runs y los scripts que los leen.
2. Si el workspace es el run, el master deja de estar en la raíz y `new_run.py` pierde el
   punto de partida.

**Lo que hice:** el paquete es el master, con `.agents/` en su raíz. Abres
`GEDEON-1.0/` como workspace, corres `new_run.py` y el clon hereda la capa nativa. El
candado de sellado entiende las dos formas (plana y `ssot/working_docs/`), así que si algún
día mueves los working docs, sigue funcionando.

### 2.7 Las 11 Reglas que la guía redacta son un resumen

La guía entrega en §3 un `00-soul.md` escrito de nuevo. Comparado con `SOUL.md`, ese resumen
pierde las tres enmiendas que más trabajo imponen aguas abajo:

- **v1.2:** GEDEON puede buscar y citar fuentes de acceso abierto u oficiales (`[WEB]`/`[OFI]`,
  tier T4) con URL y fecha, para reducir `[VERIFICAR]`.
- **v1.4:** `[VERIFICAR]` es último recurso y no reflejo. Antes hay que agotar la resolución:
  leer la fuente del corpus, correr OCR, buscar en web abierta u oficial, o afirmar una
  síntesis fundamentada `[INT]` cuando el hecho está bien establecido. Un entregable saturado
  de `[VERIFICAR]` es el defecto M10.
- **v1.5:** el barrido es CACHÉ y el manifiesto es la FRONTERA. Ningún lente puede concluir
  «no existe en el corpus» mirando solo el dossier. La página de una cita es la del dossier o
  la del PDF, jamás el número de línea del extracto. Una cita heredada está sin verificar
  hasta re-cotejarla.

El port copia `SOUL.md` **verbatim** y le pone encima el frontmatter que la plataforma pide.
El resumen de la guía sirve para leer; no para gobernar el enjambre.

### 2.8 Los nombres de modelo de la guía no están vigentes

La guía (§9) recomienda «Claude Opus 4.6 / Sonnet 4.6» y «Gemini 3.5/3.7 Flash o Pro». La
familia Claude vigente es **Claude 5**: Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.1. «Opus
4.6» no es un modelo. Del lado Gemini no puedo decirte cuál es la versión vigente dentro de
Antigravity: eso se lee en su propio selector de modelos.

La estrategia de la guía sí se sostiene, y vale la pena: ventana grande y velocidad para la
ingesta (`GED-COR-01`, `GED-CAN-05`), razonamiento fino para exégesis y síntesis
(`SIN-03`, `LEX-04`, `COM-06`, `SYN-07`, `RED-15`), y **verificación cruzada de proveedor**
en `GED-VER-13`: si los redactores corren sobre una familia, el verificador corre sobre la
otra. Un verificador de otra familia caza puntos ciegos que el redactor no ve.

El port escribe `model: pro` o `model: flash` según esa estrategia. Si Antigravity rechaza
esos alias, se regenera en un comando:

```bash
python scripts/port_to_antigravity.py --no-model     # o --model inherit
```

---

## 3. Lo que no pude verificar

Todo lo de esta sección viene de la guía, no del repositorio. Lo porté tal como lo describe
porque es la mejor información disponible, y cada fila trae su salida si resulta falsa.

| Afirmación de la guía | Dónde impacta | Contingencia si es falsa |
|---|---|---|
| Antigravity descubre `.agents/` en la raíz del workspace | todo el port | mover la carpeta al nombre real; el generador acepta un cambio de constante |
| `rules/` se escanea plano y los subdirectorios se registran en `.agents/rules.json` | 5 archivos de reglas | ya están planos, así que no hay nada que cambiar |
| Las reglas exigen frontmatter con `trigger` (`always_on`, `model_decision`) | 5 archivos de reglas | ajustar la clave en `REGLAS` y regenerar |
| Los agentes usan `mainAgent`, `subagent`, `commandExecutionPolicy`, `skills:` | 18 contratos | ajustar en `AGENTES` y regenerar |
| Los nombres de herramienta son `view_file`, `write_to_file`, `run_command`, etc. | 18 contratos | `--no-tools` deja que cada subagente herede todas |
| **Un nombre de herramienta mal escrito cuelga al subagente** | 18 contratos | el generador valida contra `TOOLS_VALIDAS` y aborta antes de escribir |
| `model:` acepta `pro`, `flash`, `inherit` | 18 contratos | `--no-model` o `--model inherit` |
| `hooks.json` con `PreToolUse`/`PostToolUse` y `matcher` por nombre de herramienta | los 2 candados | sin hooks, los candados corren a mano o desde `GED-STM-00` con `run_command` |
| Un `exit != 0` en `PreToolUse` bloquea la escritura y devuelve `stderr` al agente | el candado de sellado | si no bloquea, R6 vuelve a depender de la disciplina del agente, y el gate de F7 es la única red |
| El payload del hook llega por `stdin` como JSON | los 2 candados | el guard busca la ruta en 12 claves distintas y la registra en `.agents/hooks.log`; añade la clave real a `CLAVES_RUTA` |
| Los hooks corren con el workspace como cwd | rutas en `hooks.json` | poner rutas absolutas en `hooks.json` |
| Compactación automática cerca de los 135.000 tokens | riesgo M5/M10b | la arquitectura ya traspasa todo por archivo; la nota de plataforma en cada subagente lo prohíbe explícitamente |
| `invoke_subagent`, `send_message`, `manage_subagents` y `Workspace: "share"` | paralelismo de F3 | correr los cuatro lentes en serie; el resultado es el mismo, más lento |
| Modo Planning con Artifacts y `/plan approve` para las compuertas | HC1–HC5 | las compuertas siguen funcionando como hoy: el agente escribe el dossier y espera tu decisión por escrito |
| Ventana de 1M de tokens en los modelos asignados | `COR-01`, `COM-06` | leer por partes desde disco, que es lo que ya hacen |
| Entrada multimodal nativa para páginas escaneadas | las 100 obras escaneadas | sigue vigente OCR, con el límite que ya conoces: el Tesseract instalado solo trae datos `eng` |

**Cómo comprobar los candados el primer día.** Los dos guards traen selftest, y los dos
pasan en este paquete:

```bash
python scripts/guards/enforce_seal_and_readonly.py --selftest
python scripts/guards/check_provenance_tags.py --selftest
```

Eso valida la lógica. Que Antigravity los **invoque** es otra cosa, y se comprueba en
`.agents/hooks.log`: el candado escribe una línea por cada llamada, con su veredicto. Si tras
una sesión de escrituras el log está vacío, la plataforma no está llamando al hook y el
candado es decorativo. Compruébalo antes de confiar en él.

---

## 4. Contradicciones dentro del master

Estas no son fallas de la guía: ya estaban en el master, y el port las hereda. No las resolví
porque cada una es una decisión de arquitectura, y el operador caza errores de categoría
mejor que yo. En las cuatro primeras el port tomó la **unión** de ambas listas, para que
ningún agente pierda acceso a una skill que podría necesitar.

| # | Pieza | `SKILLS_REGISTRY.md` dice | El `SKILL.md` dice | Qué puso el port |
|---|---|---|---|---|
| A | SK-PROV-001 | la ejecuta `GED-STM-00` | la ejecutan `COR-01`, `EXE-02`, `COM-06` (transversal) | unión: STM-00, COR-01, EXE-02, COM-06 |
| B | SK-EXT-001 | la ejecuta `GED-COR-01` | la ejecutan `ING-01`, `SIN-03` | unión: COR-01, ING-01, SIN-03 |
| C | SK-COM-001 | «comparacion-critica-de-comentarios», la ejecuta `COM-06` | titulada «ingesta-y-cita-de-comentarios», la ejecutan `COR-01`, `COM-06` | unión: COR-01, COM-06 |
| D | SK-DID-001 | la ejecuta `GED-ASM-12` | la ejecutan `ASM-12`, `PAS-10` | unión: ASM-12, PAS-10 |

En C hay además un desacuerdo de **nombre**: el registro la llama comparación crítica y el
archivo la llama ingesta y cita. Son dos funciones distintas, y «una función por agente» es
el primer principio del enjambre. Vale la pena mirarlo.

**E. La ubicación de HC3 aparece en tres lugares distintos.** Esta es la más importante,
porque determina el orden de ejecución:

| Fuente | Dónde pone HC3 |
|---|---|
| `AGENTS.md` §5 (grafo de handoff) | después de F6, tras `GED-HOM-11` |
| `ACTIVATION_PROTOCOL.md` §2 (paso 6) | inmediatamente después de HC2, **antes** de F5 |
| La guía de Gemini §8 | «tras F5» |

Las tres son incompatibles. `ACTIVATION_PROTOCOL` además pone a `GED-ASM-12` armando el
outline en el paso 6, mientras `AGENTS.md` lo lista como agente de F7. Porté los dos
documentos verbatim y no elegí: elige tú y arregla el canónico que sobre.

---

## 5. Propuestas de la guía que no implementé

**Servidor MCP (`gedeon_mcp_server.py`, guía §6.3).** No lo escribí y tampoco incluí
`mcp_config.json`: un config que apunta a un script inexistente rompe el arranque del
entorno, y eso es peor que no tenerlo. La idea es buena y es el siguiente trabajo natural,
porque elimina de raíz el modo M10b. La interfaz que debería exponer, según la guía:

- `tool_cor_search(query, tier_filter, categoria, abrir_pdf_completo=False)`, devolviendo
  siempre `tier`, `legibilidad` y el **número de página real del PDF**.
- `tool_db_get_seal_status()` y `tool_db_register_snapshot(fase, hash)`.

Con `is_frozen()` y el manifiesto ya en su sitio, el servidor es un envoltorio delgado sobre
código que existe.

**Ruta multimodal para las 100 obras escaneadas (guía §7.3).** Renderizar la página con
`PyMuPDF.get_pixmap()` y pasarla como imagen al lente es una buena idea, y resuelve los tres
interlineales hebreos que hoy no son citables. Es ingeniería nueva, fuera del alcance de un
handoff. Queda como primer candidato después del test de aceptación.

**Reestructuración a `ssot/working_docs/`.** Ver 2.6.

---

## 6. Test de aceptación

La guía cierra con un test (§10.6) y es el correcto: un pasaje narrativo y uno de epístola,
por las tres salidas, confirmando que el sello aguanta, que M1–M11 da `PASA` y que ninguna
afirmación `[INT]` queda sin ancla. Dos añadidos antes de correrlo:

1. **Primero el `--check` del generador.** `python scripts/port_to_antigravity.py --check`
   sale con 0 cuando `.agents/` está al día con los canónicos. Si alguien editó un archivo
   generado a mano, ese comando lo delata.
2. **Después un run corto de verdad, con el log del hook abierto.** Un solo pasaje por
   `data-to-report`, mirando `.agents/hooks.log`. El objetivo de ese primer run es
   comprobar la plataforma, no producir un entregable: que el hook se invoque, que un intento
   de escribir en el master se rechace, y que tras sellar HC2 un intento de editar el núcleo
   también se rechace.

El run que quedó detenido en HC2 en esta máquina
(`runs/consolidacion-de-nuevos-convertidos-clase-pastoral/`) sirve como banco de pruebas del
auditor de procedencia: sus 51 documentos de trabajo pasan con un solo hallazgo, que es de
formato. Está descrito en `HANDOFF.md`.
