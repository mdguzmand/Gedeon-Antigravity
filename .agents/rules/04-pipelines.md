---
trigger: model_decision
description: "Las cuatro entradas (A pasaje, B tema, C transcripcion de clase, D sermon finalizado o en proceso) y los cinco pipelines de salida (data-to-class, data-to-report, data-to-sermon, data-to-devocional, evaluacion-sermon), sus fases y que agente empaqueta cada uno."
---

<!-- GENERADO por scripts/port_to_antigravity.py desde PIPELINES.md
     NO editar a mano: edita el canonico y vuelve a correr el script.
     El texto de las reglas/identidades es VERBATIM del canonico. -->

# GEDEON 1.0 — PIPELINES Y FASES

Documento operativo del flujo de trabajo. Describe las **7 fases**, las **4 entradas**,
las **5 salidas**, los **5 checkpoints humanos** y el **GATE de SELLADO** en HC2.

> Idioma de trabajo: espanol. Las lenguas originales son dato citado.
> Este documento es arquitectura; no contiene exegesis ni datos lexicos.

---

## 1. Diagrama de las 7 fases

```
                                 ENTRADA
        ┌──────────────────┬────────┴────────┬──────────────────┐
     A (pasaje)         B (tema)     C (transcripcion)     D (sermon)
        └──────────────────┴────────┬────────┴──────────────────┘
                                    │
                                    ▼
    ┌────────────────────────────────────────────────────────────────┐
    │ F1  Ingesta & Delimitacion                                      │
    │     delimitar pericopa · clasificar genero · fijar metodo       │
    │     (en D: clasificar tipo de sermon + extraer afirmaciones)    │
    └────────────────────────────────────────────────────────────────┘
                                    │
                               ◆ HC1  Alcance y pasaje  (Aprobar/Ajustar)
                                    │
                                    ▼
    ┌────────────────────────────────────────────────────────────────┐
    │ F2  Ingesta de Corpus                                           │
    │     comentarios/lexicos provistos -> SSOT de referencia         │
    │     (procedencia + tiering T1/T2/T3)                            │
    └────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
    ┌────────────────────────────────────────────────────────────────┐
    │ F3  Exegesis — lentes en PARALELO sobre TEXTO BASE FIJO         │
    │     · contexto (historico-cultural-social)                     │
    │     · sintaxis/gramatica                                        │
    │     · lexico/etimologia (guard anti-falacia: uso>raiz)          │
    │     · canon/referencias cruzadas                                │
    │     · comparador de comentarios (corre DESPUES)                 │
    └────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
    ┌────────────────────────────────────────────────────────────────┐
    │ F4  Nucleo & SELLADO                                            │
    │     sintesis del "significado" -> DATO COMPROBABLE              │
    └────────────────────────────────────────────────────────────────┘
                                    │
                           ◆◆ HC2  Nucleo exegetico  (GATE CRITICO)
                               SELLA EL DATO COMPROBABLE  (Aprobar/Re-exegesis)
                                    │
                                    ▼
    ┌────────────────────────────────────────────────────────────────┐
    │ F5  Reflexion teologica                                         │
    │     · neumatologia (marcada como reflexion)                     │
    │     · contraste doctrinal AoG (alineacion/tension)              │
    └────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
    ┌────────────────────────────────────────────────────────────────┐
    │ F6  Empaque por pipeline                                        │
    │     pastoral/aplicacion + ramificacion:                        │
    │     ( class | report | sermon | devocional | evaluacion-sermon )│
    └────────────────────────────────────────────────────────────────┘
                                    │
                               ◆ HC3  Estructura (outline)  (Aprobar/Modificar)
                                    │
                                    ▼
    ┌────────────────────────────────────────────────────────────────┐
    │ F7  Ensamble & Verificacion                                    │
    │     ensamblador · reconciliador de redundancias                │
    │     · checklist de fallos (M1–M11, GATE)                       │
    │     · coherencia + voz/registro                                │
    └────────────────────────────────────────────────────────────────┘
                                    │
                               ◆ HC4  Revision  (Aprobar/Corregir)
                                    │
                               ◆ HC5  Entregable (Entregar/Revisar)
                                    │
                                    ▼
                                ENTREGABLE
     (clase | informe | sermon | devocional | evaluacion-sermon [Paso 1 + Paso 2])
```

Leyenda: `◆` checkpoint humano · `◆◆` gate critico de sellado.

---

## 2. Las cuatro ENTRADAS

### Entrada A — Pasaje / pericopa
El operador entrega un pasaje o rango de versiculos. F1 delimita la pericopa, clasifica el
genero y fija el metodo hermeneutico. Es la ruta directa.

### Entrada B — Tema / enfoque
El operador entrega un tema. En **HC1 GEDEON PROPONE** el set de pasajes candidatos
(con su genero y delimitacion); el operador aprueba o ajusta el set. A partir de ahi sigue
el flujo normal.

### Entrada C — Transcripcion de clase (RUTA INVERSA DOCENTE)
El operador entrega la transcripcion de una clase ya dictada. En vez de partir del texto,
GEDEON parte de lo que el docente **ya afirmo**:
1. **Extraer** las afirmaciones y los pasajes invocados por el docente.
2. **Verificar** cada afirmacion contra texto / lexico / canon (dato comprobable).
3. **Cazar errores** — aplica el mismo checklist de fallos (M1–M11, incl. M10b).
4. **Reestructurar** la salida sobre el nucleo exegetico corregido.

La entrada C alimenta el **mismo nucleo** (F4) y el **mismo panel** de revision (F7) que
A y B; la diferencia es solo el punto de partida. En HC1, la entrada C presenta ademas la
reestructuracion propuesta y la lista de afirmaciones a verificar.

### Entrada D — Sermon finalizado o en proceso (RUTA INVERSA HOMILETICO-EXEGETICA)
El operador entrega un **sermon finalizado** (manuscrito, predicacion redactada o transcripcion de pulpito) o un **sermon en proceso** (bosquejo desarrollado o borrador). En F1 (`GED-ING-01`), GEDEON ejecuta cuatro acciones de ingesta:
1. **Identificar el tipo de sermon y su estado:** clasifica tecnicamente el sermon (expositivo, textual, tematico, narrativo, biografico, apologetico/doctrinal, evangelistico o de ocasion) e identifica si esta *finalizado* o *en proceso*.
2. **Delimitar la(s) pericopa(s) base y textos secundarios:** ubica los pasajes invocados en su contexto literario real (`[TXT]`), clasifica su genero y fija el metodo hermeneutico.
3. **Extraer las afirmaciones exegeticas, culturales, sociales, linguisticas, teologicas, doctrinales y neumatologicas** hechas en el sermon para auditarlas contra el corpus en F2–F5.
4. **Distinguir entre significado exegetico y contextualizacion pastoral legitima (Principio de Contextualizacion Justa):** separa las afirmaciones sobre lo que el texto biblico dijo en su origen de las aplicaciones contemporaneas del pastor a la historia actual de la iglesia local.

En **HC1**, la entrada D presenta la clasificacion preliminar del sermon, la pericopa delimitada y el desglose de afirmaciones a evaluar. Se conecta de forma natural con el pipeline de salida **`evaluacion-sermon`**.

---

## 3. Las cinco SALIDAS

Las cinco ramifican del **nucleo exegetico SELLADO** (post-HC2). El empaque ocurre en F6.

| Pipeline | Incluye |
|---|---|
| **data-to-class** | objetivos de aprendizaje · progresion didactica · preguntas de discusion · hand-out · **citacion en el texto estilo APA 7.a edicion + lista de Referencias Bibliograficas al final + PDF editorial** |
| **data-to-report** | dossier exegetico completo · aparato de citas · lecturas alternativas · "mostrando el trabajo" · **citacion en el texto estilo APA 7.a edicion + lista de Referencias Bibliograficas al final + PDF editorial** |
| **data-to-sermon** | idea central (big idea) · bosquejo homiletico · ilustraciones (marcadas como tales) · aplicacion · llamado/apelacion · voz de predicador (anti-IA, opcionalmente calibrada con muestras del operador) |
| **data-to-devocional** | estudio formativo-devocional breve (**3–5 hojas / ~1.500–2.500 palabras**) · diseñado para **nuevos convertidos** que buscan aprender teologia seria de manera clara, comprensible y edificante · solida base exegetica, historica, cultural y social · tarjetas de **"Tesoros del Idioma Original"** (griego/hebreo transliterado + Strong/Vine explicado sin tecnicismos) · sintesis teologica/doctrinal accesible · **ministracion al corazon y fortalecimiento de la fe** (ejes Vertical y Horizontal + pausa de reflexion y oracion guiada) · **citacion fluida estilo APA 7.a edicion + Referencias Bibliograficas + PDF editorial (`tools/generar_pdf_devocional.py`)** |
| **evaluacion-sermon** | **Flujo en Dos Pasos** (con estandar visual y rigor de `data-to-report`, citas **APA 7.a edicion**, Referencias Bibliograficas y **PDF editorial** via `tools/generar_pdf_evaluacion_sermon.py`):<br>**· Paso 1 (Informe de Evaluacion Integral del Sermon):** identifica que **tipo de sermon** es; evalua el sermon por areas segun los agentes del enjambre (**exegetica/contextual, historico-cultural-social, linguistica-sintactica-lexica, canonica y comentarios, teologica y doctrinal, neumatologica, estructura homiletica y contextualizacion pastoral**); asigna una **nota cuantitativa y cualitativa por seccion** y una **nota final general ponderada** (escala 1.0–7.0 y 0–100%), bajo la regla de **Contextualizacion Justa** (aplicar contextos biblicos a la historia actual de la iglesia es sano y legitimo; lo incorrecto que se sanciona es forzar o torcer la Escritura para beneficio del sermon).<br>**· Paso 2 (Ofrecimiento del Sermon Corregido):** una vez entregada la nota, ofrece como segundo paso entregar el **sermon corregido y enriquecido** en un formato editorial atractivo (similar a `data-to-report`), preservando la esencia y aplicaciones legitimas del pastor pero corrigiendo toda torsion escritural y potenciandolo con el nucleo sellado. |

---

## 4. Checkpoints humanos (HC1–HC5)

| HC | Fase | Que se revisa | Decision |
|---|---|---|---|
| **HC1** | tras F1 | Alcance y pasaje: pericopa/versiculos propuestos, genero, metodo. (Entrada B: set de pasajes. Entrada C: reestructuracion + afirmaciones a verificar. Entrada D: tipo de sermon identificado + pericopa base + mapa de afirmaciones vs. aplicaciones pastorales.) | Aprobar / Ajustar |
| **HC2** | tras F4 | **Nucleo exegetico (GATE CRITICO):** dossier de significado (contexto, sintaxis, lexico, canon, comparacion de comentarios). **SELLA EL DATO COMPROBABLE.** | Aprobar / Re-exegesis |
| **HC3** | tras F6 | Estructura: outline de la salida (clase/informe/sermon/devocional/evaluacion-sermon). | Aprobar / Modificar |
| **HC4** | en F7 | Revision: coherencia + contraste doctrinal + checklist de fallos + reporte de tension (y en `evaluacion-sermon`, validacion de la rubrica de notas y de la Contextualizacion Justa). | Aprobar / Corregir |
| **HC5** | salida F7 | Entregable: documento final. (En `evaluacion-sermon`: entrega la Evaluacion Calificada [Paso 1] y ofrece inmediatamente generar el Sermon Corregido [Paso 2].) | Entregar / Revisar / Generar Paso 2 |

---

## 5. Mapa fase -> agentes

| Fase | Agentes |
|---|---|
| (orquestacion/estado, todas) | GED-ORC-00 (host) · GED-STM-00 (estado/snapshots) |
| **F1** Ingesta & Delimitacion | GED-ING-01 (delimitacion + router hermeneutico genero->metodo; en D clasifica el tipo de sermon y extrae afirmaciones/aplicaciones) |
| **F2** Ingesta de Corpus | GED-COR-01 (SSOT de referencia, procedencia+tiering) |
| **F3** Exegesis (lentes ∥) | GED-EXE-02 (contexto) · GED-SIN-03 (sintaxis) · GED-LEX-04 (lexico, guard anti-falacia) · GED-CAN-05 (canon/refs) · GED-COM-06 (comparador, corre DESPUES de los lentes) |
| **F4** Nucleo & SELLADO | GED-SYN-07 (sintetizador del nucleo; se sella en HC2) |
| **F5** Reflexion teologica | GED-NEU-08 (neumatologico) · GED-DOC-09 (contraste doctrinal AoG, revisor NO censor) |
| **F6** Empaque | GED-PAS-10 (pastoral/aplicacion + contextualizacion justa) · GED-HOM-11 (homiletico, en `data-to-sermon` y `evaluacion-sermon`) |
| **F7** Ensamble & Verificacion | GED-ASM-12 (ensamblador) · GED-RED-15 (reconciliador de redundancias, redactor-consolidador) · GED-VER-13 (verificador + checklist, GATE) · GED-COH-14 (coherencia + voz) |

---

## 6. El GATE de SELLADO en HC2 (Regla Inquebrantable 6)

**Que se sella y que sigue discutible.**

### Se SELLA en HC2 — el DATO COMPROBABLE
Tras la aprobacion de HC2 no se altera:
- texto biblico (original + versiones provistas),
- morfologia / parsing,
- lexico (Strong / Vine),
- referencias cruzadas,
- citas textuales (palabra por palabra) de comentarios.

Regimen ARCHON: cero invencion. **El dato no se discute; se cita.**

### Sigue DISCUTIBLE despues de HC2 — la INTERPRETACION
- conclusiones exegeticas, sintesis teologica,
- neumatologia (F5),
- contraste doctrinal (F5),
- aplicacion / pastoral (F6),
- homiletica (F6).

Razonada y trazable; **NO es "hecho"**. Cada afirmacion cita su dato comprobable
(`[TXT]`/`[MOR]`/`[LEX]`/`[XREF]`/`[COM]`) y declara su movimiento hermeneutico (`[INT]`).

### Matiz importante: texto base fijo vs. nucleo sellado
No confundir dos cosas distintas:

1. **Texto base FIJO (entra a F3):** la pericopa + versiones + morfologia provista. Los
   lentes de F3 **operan sobre este material ya fijo** — no lo inventan ni lo alteran; lo
   leen, lo parsean y lo citan. Este insumo es estable desde F2/F3.

2. **NUCLEO exegetico SELLADO (sale de F4):** la **sintesis del significado** producida
   por los lentes. Esto **recien se sella en HC2** (al cierre de F4), no antes. Hasta HC2
   las conclusiones de los lentes son revisables; el operador puede ordenar **Re-exegesis**.

En una linea: **el texto base se trabaja fijo desde F3; el significado se sella en HC2.**
Despues del sello, la interpretacion se discute aguas abajo (F5–F7); el dato comprobable, no.

---

## 7. Capacidades v1.1–v1.3 — donde entran en el flujo

Cuatro mejoras de profundidad, ancladas a fases concretas y adaptadas a cada salida.

**En F3 (Exegesis):**
- **Sintaxis por niveles** (`GED-SIN-03` + `SK-SIN-001`): ademas del parsing, un **diagrama jerarquico por niveles** (clausula principal -> subordinadas -> conectores -> relacion logica).
- **Profundidad historico-cultural** (`GED-EXE-02`): **quienes** eran los destinatarios, la **ocasion** del libro y el **contexto del capitulo**, con fuentes de trasfondo del corpus; `[VERIFICAR]` lo no soportado.
- **Comparacion critica** (`GED-COM-06` + `SK-COM-001`): una **matriz** + convergencias/**divergencias** + **por que** divergen + **evaluacion**, no una lista.

**En F5 (Reflexion teologica):**
- **Conflicto doctrinal + lecturas paralelas** (`GED-DOC-09` + `SK-CONF-001`): detecta el texto dificil del pasaje, expone las **lecturas paralelas por tradicion** (mesianica, adventista, reformada, luterana, dispensacional...) con su razon, y explica desde el corpus; `[VERIFICAR]` lo sin fuente. No impone postura.

**Adaptacion por pipeline (F6):**

| Pipeline | Comparacion critica | Historico-cultural | Sintaxis por niveles | Conflicto + lecturas paralelas |
|---|---|---|---|---|
| **data-to-report** | matriz + evaluacion completa | seccion de trasfondo completa | diagrama completo | dossier de tradiciones con razon y fuente |
| **data-to-class** | tabla simplificada de posturas | trasfondo didactico | diagrama simplificado | **el conflicto como pregunta de discusion** |
| **data-to-sermon** | la lectura mejor apoyada + por que | una pincelada viva del trasfondo | (interno; no se muestra) | **manejo pastoral** del conflicto, honesto |
| **data-to-devocional** | sintesis clara y calida de las voces principales que iluminan el texto | ventana narrativa vivida al mundo biblico (sin jerga academica) | explicacion sencilla del flujo y corazon del versiculo (sin arbol tecnico) | **aclaracion formativa y pastoral** de dudas frecuentes, que afirma la fe |
| **evaluacion-sermon** | contrasta la lectura del sermon con la matriz de comentaristas del corpus (califica precision y amplitud) | evalua fidelidad al mundo antiguo vs. anacronismos, respetando la aplicacion pastoral legitima a la iglesia actual | evalua si el bosquejo del sermon honra la proposicion portante y las relaciones logicas de la clausula | audita el manejo doctrinal y teologico del sermon sin forzar el texto |

**Fuentes abiertas y oficiales (v1.2):** en F2/F5, GEDEON puede recuperar y citar fuentes de **acceso abierto** y **sitios oficiales** de iglesias (`TOOL-WEB` / `SK-WEB-001`; tags `[WEB]`/`[OFI]`, tier T4) para **reducir `[VERIFICAR]`** y fundamentar las lecturas paralelas por tradicion con la postura oficial de cada iglesia. Siempre con URL + fecha; nunca se inventa; solo acceso abierto/oficial.

**Estilo de `report`, `class`, `devocional` y `evaluacion-sermon` (v1.2 / v1.8 / v1.9):** NARRATIVO, PEDAGOGICO, EJECUTIVO — prosa que ensena y fluye, como a un alumno, sin diluir la procedencia ni el rigor. En **`devocional`**, ademas, el registro es **cercano, calido y formativo-pastoral**, calibrado para **nuevos convertidos** (3–5 hojas): explica cada concepto teologico y cada palabra en griego/hebreo en lenguaje sencillo y cotidiano, buscando tanto ensenar teologia seria como ministrar al corazon y fortalecer la fe. En **`evaluacion-sermon`**, el registro es **constructivo, pastoralmente empatico y academicamente riguroso** (en Paso 1 evalua con justicia, claridad y respaldo APA 7; en Paso 2 entrega el sermon corregido en un formato editorial atractivo estilo `data-to-report`).

**Refuerzos v1.3 — donde entran:**
- **Aplicacion (F6, `GED-PAS-10`):** la seccion de aplicacion responde la **intencion autorial** hacia los destinatarios originales (¿que buscaba el autor cambiar/animar en su diario vivir?) y se ordena en dos ejes — **VERTICAL** (relacion con Dios) y **HORIZONTAL** (vida cotidiana/humana). **No se fuerza** donde el texto no la da. `report`/`class` la desarrollan narrativamente; `sermon` la integra al llamado; `devocional` la desarrolla como **ministracion al corazon** (ejes Vertical y Horizontal + preguntas de reflexion personal + oracion guiada final anclada al texto); `evaluacion-sermon` evalua la aplicacion del predicador bajo el **Principio de Contextualizacion Justa** (valorando positivamente que el pastor conecte el principio biblico con la historia y realidad actual de su iglesia, y penalizando solo cuando se tuerce o fuerza la Escritura para beneficio del sermon).
- **Sintaxis por niveles (F3, `SK-SIN-001`):** el diagrama usa el metodo *phrasing / sentence-flow* + la **taxonomia de relaciones** de bracketing/arcing y marca la **proposicion portante** y el flujo del argumento.
- **Comparacion GENEROSA (F3, `GED-COM-06`):** amplitud de voces (>=3–4 posturas cuando el corpus lo permite, no la pareja minima), con discusion narrativa.
- **Barrido rico (F2/F3, `SK-BAR-001`):** materia prima **multi-ancla** (bloque de discusion + contexto, no la linea suelta del versiculo) — para que la comparacion y la exegesis sean ricas, no superficiales.

**Refuerzo v1.4 — resolver, no puntear (`[VERIFICAR]` = ultimo recurso, M10):** en F3 (contexto/lexico) y F5 (tradiciones), antes de marcar `[VERIFICAR]` se AGOTA la resolucion — leer la **introduccion** del comentario (trasfondo de destinatarios/ocasion) y los **lexicos** (Strong/Vine; OCR si escaneado), **fetchear** abierto/oficial para las posturas de las tradiciones (la web basta), y **afirmar con sintesis `[INT]`** los hechos bien establecidos. F7 (`SK-VFY-001`) marca como **defecto** el entregable saturado de `[VERIFICAR]`. Sigue prohibido inventar cita/texto (R1).

**Refuerzo v1.5 — F7 es gate de entrega INNEGOCIABLE + numeracion de citas (modo M10b):** ningun entregable se presenta como final/limpio sin que **F7 (`SK-VFY-001`) haya corrido y dado PASA** (0 hallazgos de severidad alta) — el orquestador no se salta F7. Antes de F7, el **ensamblador** confirma que cada cita usa la pagina **LITERAL** del dossier/PDF (nunca el nº de LINEA del extracto ni una pagina impresa inferida) y que el documento no contiene **afirmaciones de ausencia falsas** ni **contradicciones internas**. El **barrido es cache, no frontera**: si un dato falta en el dossier, se lee el PDF completo (manifiesto + PDF) antes de puntear; las citas heredadas de un nucleo/version previa se re-cotejan en este run.

**Refuerzo v1.6 — reconciliacion de redundancias cross-agente (modo M11):** como varios agentes reportan desde perspectivas distintas (lentes F3, reflexion F5, empaque F6), el mismo punto interpretativo con el mismo dato de respaldo suele quedar redicho en secciones distintas e inflar el entregable —sobre todo `data-to-report`. Se ataca en DOS puntos:
- **En origen (F4, `GED-SYN-07` / `SK-EXE-001`):** al sintetizar, las convergencias entre lentes se consolidan como **corroboracion con citas unidas** (una afirmacion, varias fuentes), no como afirmaciones repetidas.
- **Pase dedicado (F7, `GED-RED-15` / `SK-RED-001`, antes de `GED-VER-13`):** sobre el borrador ensamblado, un **redactor-consolidador** fusiona lo corroborante con atribucion, corta el eco verbatim y cruza-referencia en vez de repetir —**sin tocar el dato sellado (R6)** y **sin colapsar la riqueza multi-voz ni las lecturas alternativas (guard contra M9)**. Operacionaliza la disciplina «la longitud no es rigor» a nivel cross-agente.

El gate `SK-VFY-001` audita la redundancia RESIDUAL como **M11** (reverso de M10: M10 caza el punteo excesivo; M11, la repeticion excesiva). Restriccion definitoria: ante la duda entre redundancia y riqueza, se PRESERVA la riqueza —una redundancia leve es un defecto menor; suprimir una alternativa es un fallo teologico (M9). *Adaptacion por pipeline:* `report` = consolidacion firme del aparato acumulado · `class` = conserva el recap didactico util, corta la repeticion mecanica · `sermon` = protege el refran homiletico deliberado · `devocional` = consolidacion agil y estricta para mantener el documento en **3–5 hojas** sin pesadez academica, fusionando corroboraciones sin perder procedencia · `evaluacion-sermon` = consolida la evidencia diagnóstica por seccion sin duplicar citas entre la rubrica y el desarrollo (Paso 1), y protege el refran homiletico y el flujo persuasivo en el sermon corregido (Paso 2).

**Refuerzo v1.7 / v1.8 / v1.9 — Norma APA 7.a edicion y estandar de maquetacion PDF en `report`, `class`, `devocional` y `evaluacion-sermon`:**
1. **Citacion APA 7 y Bibliografia:** Los reportes (`data-to-report`), las clases (`data-to-class`), los devocionales (`data-to-devocional`) y las evaluaciones de sermon (`evaluacion-sermon`) DEBEN emplear **citacion estilo APA 7.a edicion en el cuerpo del texto** *(Autor, Anio, p. XX)* y entregar al final del documento una seccion formal de **Referencias Bibliograficas** en orden alfabetico con sangria francesa, sin obras fantasmas. En `data-to-devocional`, las citas APA 7 se integran con suavidad en la prosa para no interrumpir la lectura edificante del nuevo creyente.
2. **Formato PDF del Entregable Final:** El entregable final se compila a PDF de alta fidelidad editorial (`tools/generar_pdf_informe.py` para `report`/`class`, `tools/generar_pdf_devocional.py` para `devocional`, y `tools/generar_pdf_evaluacion_sermon.py` para `evaluacion-sermon` tanto en su Paso 1 como en su Paso 2), cuidando que no existan saltos de pagina defectuosos (`break-inside: avoid` en tarjetas y tablas alineadas a la izquierda).
3. **Estructura Oficial de la Portada Ceremonial:**
   - **Membrete superior:** lleva unicamente **`ENJAMBRE TEOLOGICO GEDEON 1.0`** (NO debe incluir "Facultad de Estudios Biblicos, Teologicos y Pastorales · Departamento de Exegesis").
   - **Pie de portada (6 elementos obligatorios, sin "Checklist Canonico"):**
     - **Autoria Colegiada:** Enjambre GEDEON 1.0
     - **Arquitecto Gedeon:** Marcos Guzman
     - **Linea de Estudio:** `<linea correspondiente>`
     - **Texto Base:** `<versiones y texto original>`
     - **Estado:** Sellado y Verificado (HC4/HC5)
     - **Fecha:** `<fecha del entregable>`

**Refuerzo v1.9 — Pipeline `evaluacion-sermon` (Entrada D, Contextualizacion Justa, Calificacion por Area/General y Paso 2: Sermon Corregido):**
1. **Contextualizacion Justa de la Evaluacion (Regla Hermeneutico-Pastoral):** En la predicacion eclesial es completamente normal, valido y deseable que un pastor aplique contextos y principios biblicos a la historia actual, los desafios y la vida congregacional de la iglesia hoy (*significancia contemporanea*). El pipeline `evaluacion-sermon` **JAMAS penaliza** esa contextualizacion pastoral legitima como si fuera anacronismo (`M3`) o sobre-aplicacion (`M8`), sino que la valora positivamente. Lo que **SI es incorrecto y se penaliza con rigor** es **forzar, torcer o manipular la Escritura para beneficio del sermon**: introducir ideas ajenas al autor biblico (`M1` eisegesis), usar versiculos arrancados de su contexto para probar un pretexto (`M2` prooftexting), inventar etimologias o datos griegos/hebreos/historicos falsos (`M4`/`M5`), presentar un sesgo personal como sentido llano del texto (`M7`), o derivar una aplicacion que contradiga el significado original (`M8`).
2. **Estructura del Paso 1 (Informe de Evaluacion Integral del Sermon):**
   - **Identificacion y Clasificacion Homiletica (`GED-ING-01` + `GED-HOM-11`):** Determina que **tipo de sermon** es (expositivo, textual, tematico, narrativo, biografico, apologetico/doctrinal, evangelistico) y su estado (finalizado o en proceso), evaluando la coherencia de su estructura con su genero homiletico.
   - **Evaluacion y Calificacion por Seccion (8 Areas) y Nota Final General Ponderada (escala 1.0 a 7.0 y 0 a 100%):**
     1. *Delimitacion y Fidelidad al Contexto Literario* (`GED-ING-01` — 15%)
     2. *Contexto Historico, Cultural y Social* (`GED-EXE-02` — 15%)
     3. *Aspecto Linguistico, Sintactico y Lexico* (`GED-SIN-03` + `GED-LEX-04` — 15%)
     4. *Intertextualidad Canonica y Respaldo en Comentarios* (`GED-CAN-05` + `GED-COM-06` — 10%)
     5. *Solidez Teologica y Doctrinal* (`GED-SYN-07` + `GED-DOC-09` — 15%)
     6. *Dimension Neumatologica* (`GED-NEU-08` — 10%)
     7. *Arquitectura Homiletica y Claridad Expositiva* (`GED-HOM-11` — 10%)
     8. *Contextualizacion Pastoral a la Iglesia Actual (Contextualizacion Justa)* (`GED-PAS-10` — 10%)
   - **Desarrollo Analitico con Formato `data-to-report`:** Exposicion detallada por cada seccion con citas APA 7 del corpus, destacando fortalezas, oportunidades de mejora y correcciones necesarias.
3. **Estructura del Paso 2 (Ofrecimiento y Entrega del Sermon Corregido):**
   - Al entregar la evaluacion y la nota final general en HC5, GEDEON ofrece explicitamente al operador: **entregar como segundo paso el sermon corregido y enriquecido**.
   - Si el operador acepta, GEDEON genera el **Sermon Corregido** en un formato editorial atractivo (similar al diseño de `data-to-report`, compilado con `tools/generar_pdf_evaluacion_sermon.py --modo sermon-corregido`), integrando recuadros de apoyo exegetico/lexico/historico para el predicador, el bosquejo y desarrollo perfeccionados sobre el nucleo sellado, las aplicaciones legitimas a la iglesia actual potenciadas sin torcer la Escritura, el llamado pastoral y las Referencias Bibliograficas APA 7.
