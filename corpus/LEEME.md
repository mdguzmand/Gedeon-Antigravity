# corpus/ — La biblioteca de GEDEON

Aquí vive **toda** la literatura de referencia. Es **una sola biblioteca compartida** por todos los
estudios (no se carga de cero cada vez).

## Cómo agregar material
1. Deja **todos** los archivos (PDF, Word, lo que sea) dentro de `_entrada/`.
2. Avísame y los reviso uno por uno, los ordeno en su categoría y los anoto en el inventario
   (`config/corpus_manifest.json`) con su autor, año y cómo se cita.
3. Los PDF **escaneados** (imagen) los paso por OCR para que se puedan buscar.

## Las categorías (para barrer rápido)

| Carpeta | Qué va aquí | Nivel de autoridad |
|---|---|---|
| `biblias/` | Texto original (griego/hebreo) y versiones en español | El texto que se estudia |
| `diccionarios/` | Léxicos (Strong, Vine), gramáticas, diccionarios bíblicos | Nivel 1 — referencia dura (dato comprobable) |
| `comentarios/` | Comentarios bíblicos | Nivel 2 — interpretación de expertos |
| `analisis-culturales/` | Trasfondo histórico, cultural y social | Nivel 2 — contexto |
| `teologia/` | Teología sistemática y bíblica, doctrina, hermenéutica | Nivel 2 — interpretación de expertos |
| `apologetica/` | Defensa de la fe, sectas, fe y ciencia | Nivel 2 — argumentación |
| `historia-de-la-iglesia/` | Historia, patrística, biografías | Nivel 2 — contexto histórico |
| `vida-cristiana/` | Devocionales, discipulado, crecimiento espiritual | Nivel 3 — aplicación (no fija significado) |
| `consejeria/` | Consejería bíblica, matrimonio, familia, emociones | Nivel 3 — aplicación |
| `ministerio-y-liderazgo/` | Liderazgo pastoral, ministerio, misiones | Nivel 3 — aplicación |
| `predicacion/` | Homilética, bosquejos, ilustraciones | Nivel 3 — aplicación |
| `ninos/` | Material infantil | Nivel 3 — aplicación |
| `_entrada/` | Zona de descarga temporal (se vacía al clasificar) | — |
| `_duplicados/` | Archivos repetidos apartados (no se indexan) | — |
| `_ocr/` | Texto recuperado por OCR de PDF escaneados | — |

> **Ojo con el Nivel 3:** un devocional o un libro de liderazgo se puede citar, pero **nunca fija el
> significado de un texto bíblico**. Eso solo lo hacen el Nivel 1 (dato) y el Nivel 2 (interpretación
> de expertos). Mezclarlos es el error que el sistema está diseñado para no cometer.

> **Regla 1:** GEDEON solo cita lo que está en esta biblioteca. Nada se inventa. Si no puedo confirmar el
> autor o el año de un archivo, lo marco `[VERIFICAR]` y te pregunto.
