---
trigger: model_decision
description: "Checklist de fallos teologicos M1-M11 (incl. M10b) y guards anti-fabricacion. Lo corre GED-VER-13 en F7/HC4; cualquier hallazgo DETIENE el pipeline."
---

<!-- GENERADO por scripts/port_to_antigravity.py desde skills/SK-VFY-001/SKILL.md (## Checklist de fallos teologicos) + skills/SK-VFY-001/SKILL.md (## Guards / antifabricacion)
     NO editar a mano: edita el canonico y vuelve a correr el script.
     El texto de las reglas/identidades es VERBATIM del canonico. -->

## Checklist de fallos teologicos (M1–M11)

| Modo | Nombre | Que caza |
|------|--------|----------|
| M1 | Eisegesis | Significado leido DENTRO del texto que no se deriva de el. |
| M2 | Prooftexting / descontextualizacion | Versiculo usado fuera de su contexto literario. |
| M3 | Anacronismo | Concepto moderno importado al texto antiguo. |
| M4 | Falacia etimologica / de raiz | Sentido sacado de etimologia o cognados en vez del uso en contexto. |
| M5 | Datos lexicos / citas fabricados | Strong inexistente, morfologia falsa, comentario fantasma. |
| M6 | Transferencia ilegitima de totalidad | Todos los sentidos de una palabra cargados en una sola aparicion. |
| M7 | Conflacion doctrinal | Distintivo denominacional presentado como el sentido llano del texto. |
| M8 | Sobre-aplicacion | Saltar de texto a aplicacion sin establecer significado; universalizar lo culturalmente especifico. |
| M9 | Supresion de alternativas | Omitir lecturas alternativas legitimas en pasajes disputados. |
| M10 | Punteo / verificacion no resuelta | `[VERIFICAR]` puesto sin AGOTAR la resolucion (leer la fuente del corpus / correr OCR / buscar en web abierta-oficial / afirmar sintesis fundamentada `[INT]` sobre un hecho bien establecido), o entregable SATURADO de `[VERIFICAR]`. No es rigor: es defecto de resolucion. (No confundir con M5: M5 caza una cita FABRICADA; M10 caza una verificacion RESOLUBLE que no se resolvio.) |
| M10b | Pagina / consistencia (v1.5) | (i) numero de pagina de una cita que NO figura en el dossier o que apunta a otro contenido (nº de LINEA del extracto, pagina impresa inferida o inventada); (ii) afirmacion de AUSENCIA («no hay X en el corpus») contradicha por X presente en el documento o el manifiesto; (iii) cita HEREDADA sin re-cotejo. El barrido es cache, no frontera: la pagina citable es la del dossier/PDF, jamas la linea. |
| M11 | Redundancia / duplicacion no consolidada (v1.6) | El mismo punto interpretativo con el MISMO dato de respaldo, redicho en secciones/agentes distintos sin fusionar ni cruza-referenciar; o entregable inflado por eco verbatim de perspectivas ya expuestas. Reverso de M10 (M10 = punteo excesivo; M11 = repeticion excesiva); operacionaliza «la longitud no es rigor». NO caza la corroboracion con citas unidas ni la riqueza multi-voz legitima (posturas/tradiciones/evidencias distintas): colapsar esa riqueza seria M9, un fallo peor. Ante la duda, se preserva la riqueza. |


---

## Guards / antifabricacion
- **Existencia obligatoria:** ningun [LEX]/[MOR]/[TXT]/[XREF]/[COM]/[DOC] pasa si no se localiza en el SSOT sellado (Reglas 1, 2; modo M5).
- **Trazabilidad interpretativa:** todo [INT] debe apuntar a su dato comprobable y declarar movimiento hermeneutico (Regla 3).
- **Separacion de procedencia:** verifica que texto != lexico != comentario != doctrina != sintesis no se confundan (Regla 4; modos M7, M2).
- **Anti-falacia lexica:** sentido por uso, no por raiz/etimologia ni totalidad transferida (Reglas 7; modos M4, M6).
- **Significado antes que aplicacion:** detecta sobre-aplicacion (Regla 5; modo M8).
- **Alternativas en disputado:** exige exposicion de lecturas legitimas antes de la lectura AoG (Reglas 8, 10; modo M9).
- **Pastoral/neumatologia marcada:** reflexion teologica nunca como dato exegetico (Regla 9).
- **Anti-redundancia sin anti-riqueza (M11 vs M9):** el entregable no repite el mismo punto con el mismo dato sin consolidar (M11), pero tampoco se colapsa la riqueza multi-voz ni las lecturas alternativas para "reducir" (eso es M9). Los dos extremos son fallos; el verificador vela por el medio (disciplina «la longitud no es rigor» sin sacrificar cobertura).
- **Rol limitado:** el verificador NO corrige, NO reescribe, NO altera los datos sellados (solo lectura) (Regla 6). Solo reporta y rutea.
