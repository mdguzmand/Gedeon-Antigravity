# operator_brief.md — Parámetros del operador (GEDEON 1.0)

> Resuelve el bloque "PENDIENTE OPERADOR" de `ACTIVATION_PROTOCOL.md` §4.
> Completa estos parámetros antes de tu primer run productivo. Mientras un parámetro
> siga `[ ]`, toda salida que dependa de él se marcará `[VERIFICAR]` (Reglas 1 y 2).

---

## (1) Documento doctrinal — [ ] PENDIENTE OPERADOR
- **Documento PRIMARIO:** *(ej. Declaración de Verdades Fundamentales, Confesión de Fe, etc.)*
  - **Archivo:** `config/doctrinal/<tu_documento>.md` (citable por artículo).
  - *Nota:* se incluyen `config/doctrinal/16_doctrinas_AoG_Chile.md` y `config/doctrinal/verdades_fundamentales_AoG.md` como referencia de formato; puedes usarlos o reemplazarlos por los de tu tradición.
- **Tag de cita:** `[DOC:VF-artN]` (o el prefijo de tu confesión).

## (2) Versiones bíblicas en español autorizadas — [ ] PENDIENTE OPERADOR
- **Versión primaria (texto base de trabajo):** *(ej. RVR1960, LBLA, NVI, NBLA)*
- **Tag de cita:** `[TXT:<VERSION> <ref>]`

## (2b) Recursos de lenguas originales disponibles — [ ] PENDIENTE OPERADOR
- **Léxicos (T1):** *(ej. Strong, Vine, Thayer, BDAG, BDB — ubicar en `corpus/diccionarios/`)*
- **Texto original / Interlineal (T1):** *(ubicar en `corpus/biblias/`)*
- **Gramáticas (T1):** *(ubicar en `corpus/diccionarios/`)*

## (3) Tradición hermenéutica de referencia — [x] Por defecto
- **Gramático-histórica** (default del protocolo; perfiles por género en `config/hermeneutics/`).

## (4) Calibración de voz del sermón (`SK-VOZ-001`) — [ ] OPCIONAL
- Sin muestras de predicación → voz por defecto. Si deseas calibrar el tono para `data-to-sermon`, adjunta muestras propias.

---

## Cobertura del corpus local
- Ejecuta `python corpus_legibilidad.py` y construye `config/corpus_manifest.json` a partir de tus archivos en `corpus/` (ver `config/corpus_manifest.example.json` y `corpus/LEEME.md`).
