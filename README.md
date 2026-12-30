# GEDEON 1.0 — Enjambre de Estudio Teológico

**GEDEON 1.0** es un sistema multi-agente (18 agentes especializados, 16 skills y 5 pipelines) diseñado para realizar estudio teológico, exegético y homilético riguroso y trazable, optimizado para **Google Antigravity** (`.agents/`).

> **Principio rector:** *Significado antes que significancia; exégesis antes que aplicación. El dato comprobable se sella y no se altera; la interpretación se discute y siempre cita su dato.*

---

## Arquitectura del Enjambre

- **Modelo de dos capas:** separa estrictamente el **dato comprobable** (`[TXT]`, `[MOR]`, `[LEX]`, `[XREF]`, `[COM]`) —sellado tras el checkpoint `HC2`— de la **interpretación** (`[INT]`, neumatología, contraste doctrinal, aplicación y homilética).
- **11 Reglas Inquebrantables (`SOUL.md`):** cero invención de datos, trazabilidad obligatoria, separación de procedencia, guardia anti-falacia etimológica y exposición de lecturas alternativas legítimas.
- **5 Pipelines de salida (`PIPELINES.md`):**
  1. `data-to-class` — Clase docente (objetivos, progresión didáctica, preguntas y hand-out).
  2. `data-to-report` — Informe exegético completo con citas APA 7 y exportación a PDF editorial.
  3. `data-to-sermon` — Sermón predicable (idea central, bosquejo derivado del texto, ilustraciones marcadas y llamado).
  4. `data-to-devocional` — Devocional formativo accesible con exportación a PDF editorial.
  5. `evaluacion-sermon` — Evaluación integral de sermón bajo Contextualización Justa (Paso 1) + Sermón Corregido (Paso 2).
- **4 Rutas de entrada:** `A` (pasaje/perícopa), `B` (tema), `C` (transcripción de clase) y `D` (sermón finalizado o en proceso).
- **Verificación obligatoria (`GED-VER-13`):** checklist `M1–M11` + hooks automáticos en `.agents/hooks.json`.

Consulta [index.html](index.html) o [GEDEON_1.0_Arquitectura.pdf](GEDEON_1.0_Arquitectura.pdf) para la vista visual completa.

---

## Estructura del Repositorio

```text
GEDEON-1.0/
├── .agents/                  # Integración lista para Antigravity (agentes, reglas, skills, hooks)
├── agents/                   # Identidades canónicas de los 18 agentes (GED-*/IDENTITY.md)
├── skills/                   # Skills canónicas (SK-*/SKILL.md)
├── config/
│   ├── doctrinal/            # Documentos confesionales de referencia (reemplazables por el operador)
│   ├── hermeneutics/         # Perfiles hermenéuticos por género literario (7 géneros)
│   ├── corpus_manifest.example.json
│   └── operator_brief.md     # Plantilla de parámetros del operador
├── corpus/                   # Biblioteca local del operador (excluida de Git; ver corpus/LEEME.md)
├── runs/                     # Clones aislados por estudio creados con new_run.py (excluidos de Git)
├── output/                   # Entregables finales generados (excluidos de Git)
├── scripts/                  # Portador a Antigravity y guards de integridad/contexto/sellado
├── tools/                    # Utilidades de barrido, presupuesto de contexto y generación de PDF
├── SOUL.md                   # Documento constitucional (11 Reglas Inquebrantables)
├── AGENTS.md                 # Registro maestro del enjambre y grafo de handoffs
├── ACTIVATION_PROTOCOL.md    # Protocolo de arranque y checkpoints HC1–HC5
├── PROVENANCE_RULES.md       # Sistema de procedencia y tiers T1–T4
└── new_run.py                # Clonador de runs (el master es READ-ONLY)
```

---

## Puesta en Marcha Rápida

### 1. Instalar dependencias de Python

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
# Opcional, para generación de PDFs editoriales con Playwright:
playwright install chromium
```

### 2. Configurar tus parámetros de operador

Edita `config/operator_brief.md` para definir:
1. Tu documento doctrinal de referencia en `config/doctrinal/`.
2. Tus versiones bíblicas autorizadas.
3. Tus recursos de lenguas originales disponibles.
4. Tu tradición hermenéutica y (opcional) muestras de voz para sermones.

### 3. Cargar tu biblioteca local (`corpus/`)

Este repositorio **no incluye obras con derechos de autor** (Biblias, comentarios ni léxicos). Para usar GEDEON con tu propia biblioteca:

1. Coloca tus archivos PDF en las subcarpetas de `corpus/` (o en `corpus/_entrada/`). Consulta `corpus/LEEME.md`.
2. Revisa la legibilidad de tus PDFs (detecta texto vs. escaneados):
   ```bash
   python corpus_legibilidad.py
   ```
3. Genera tu manifiesto local `config/corpus_manifest.json` (ver `prompt_indexar_corpus.txt` y `corpus_build_manifest.py`).

### 4. Iniciar tu primer estudio (Run)

El master es **READ-ONLY**. Cada estudio corre en un clon aislado:

```bash
python new_run.py "Romanos 8:28-30"
```

O simplemente abre el workspace en Antigravity y escribe **`hola gedeon`** para desplegar el menú interactivo de entradas, pipelines y modo de checkpoints (`Manual` o `Automático`).

---

## Regenerar `.agents/` tras editar documentos canónicos

Si modificas `SOUL.md`, `AGENTS.md`, `agents/` o `skills/`, sincroniza la carpeta `.agents/` con:

```bash
python scripts/port_to_antigravity.py
```

---

## Licencia y Uso Responsable

El framework y los scripts de GEDEON 1.0 se distribuyen sin material bibliográfico protegido por derechos de autor. Cada usuario es responsable de aportar y licenciar legítimamente su propia biblioteca en `corpus/`.
