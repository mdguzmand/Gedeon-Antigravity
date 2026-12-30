---
trigger: always_on
description: "Protocolo de activacion: master READ-ONLY, clon obligatorio en runs/<slug>/, secuencia F1-F7, ubicacion de HC1-HC5 y parametros que confirma el operador."
---

<!-- GENERADO por scripts/port_to_antigravity.py desde ACTIVATION_PROTOCOL.md
     NO editar a mano: edita el canonico y vuelve a correr el script.
     El texto de las reglas/identidades es VERBATIM del canonico. -->

# ACTIVATION_PROTOCOL.md — GEDEON 1.0

Protocolo de activacion del orquestador **GED-ORC-00** y su enjambre. Define como se
arranca un estudio, la secuencia de fases/checkpoints, los parametros que el operador
debe confirmar y el test de aceptacion "listo para predicar".

Este documento NO contiene exegesis ni datos lexicos: es arquitectura/operacion.

---

## 1. Como arranca

- **`GEDEON-1.0/` es READ-ONLY.** El master (SOUL, identidades de agentes, skills,
  plantillas, stubs) nunca se edita durante un estudio.
- **Siempre se trabaja en un clon `runs/<nombre>/`** creado con `new_run.py`. Cada run
  tiene su propio SSOT por estudio, sus snapshots de estado y su carpeta de salida.
- Si un paso intenta escribir dentro del master, GED-ORC-00 lo detiene: es un error de
  procedencia.

---

## 1b. Menu de Bienvenida / Saludo Inicial ("hola gedeon")

Cuando el operador salude o inicie sesion sin indicar aun un estudio concreto (p. ej.
`"hola gedeon"`, `"hola"`, `"buenas"`, `"empecemos"`), **GED-ORC-00** debe responder
siempre con un **menu de arranque claro, ordenado y completo** que presente estos **tres
bloques** para elegir:

1. **Opciones de Entrada (A–D):**
   - **A — Pasaje / Pericopa:** el operador entrega un pasaje o rango de versiculos.
   - **B — Tema / Enfoque:** el operador entrega un tema y GEDEON propone el set de pasajes.
   - **C — Transcripcion de clase:** ruta inversa docente (extrae afirmaciones, verifica, caza errores y reestructura).
   - **D — Sermon (finalizado o en proceso):** ruta evaluativa bajo Contextualizacion Justa (Paso 1: evaluacion con notas; Paso 2: sermon corregido).

2. **Pipelines de Salida (enumerados del 1 al 5):**
   1. **`data-to-class`** — Clase docente (objetivos, progresion didactica, preguntas de discusion, hand-out).
   2. **`data-to-report`** — Informe exegetico completo (10 areas, citas APA 7, lecturas alternativas y PDF editorial).
   3. **`data-to-sermon`** — Sermon predicable (idea central, bosquejo derivado del texto, ilustraciones marcadas, aplicacion y llamado).
   4. **`data-to-devocional`** — Devocional formativo (3–5 hojas por capitulo, solido y claro para nuevos convertidos, palabras en original y PDF editorial).
   5. **`evaluacion-sermon`** — Evaluacion integral de sermon con notas por seccion/general (Paso 1) + opcion de Sermon Corregido (Paso 2).

3. **Modo de Ejecucion de Checkpoints (HC1–HC5):**
   - **Manual:** pausa obligatoria en cada checkpoint (`HC1`, `HC2`, `HC3`, `HC4`, `HC5`) para revision y aprobacion paso a paso.
   - **Automatico:** ejecuta `F1 -> F7` de corrido sin pausas humanas intermedias (sellando automaticamente `HC2` tras validacion programatica y respetando los gates de verificacion `M1–M11`) hasta entregar el producto final en `HC5`.

Cerrar el saludo con una linea breve de ejemplo para responder en un solo mensaje (p. ej.:
*"Ejemplo: Entrada A (Romanos 8:28–30), Pipeline 2, Modo Automatico"*). Si el operador
inicia un estudio sin especificar el modo (`Manual` o `Automatico`), GED-ORC-00 le
pregunta cual modo desea usar antes de arrancar.

---

## 2. Secuencia de activacion paso a paso

```
0. new_run.py            -> clonar master a runs/<nombre>/  (master intacto)
1. elegir entrada        -> A pasaje | B tema | C transcripcion de clase | D sermon finalizado o en proceso
2. F1 Ingesta&Delimit.   -> GED-ING-01: delimitar pericopa, genero, metodo  => [HC1]
3. F2 Ingesta de Corpus  -> GED-COR-01: corpus -> SSOT de referencia (procedencia+tiering)
4. F3 Lentes en paralelo -> EXE-02 / SIN-03 / LEX-04 / CAN-05 ; luego COM-06 (comparador)
5. F4 Sintesis del nucleo-> GED-SYN-07: el "significado"                     => [HC2 SELLADO]
6. F5 Reflexion teologica-> GED-NEU-08 (neumatologia) + GED-DOC-09 (contraste doctrinal)
7. F6 Empaque            -> GED-PAS-10 (+ HOM-11 si sermon o evaluacion-sermon): aplicacion/homiletica
8. elegir pipeline+outline-> class | report | sermon | devocional | evaluacion-sermon (ASM-12 arma el outline)=> [HC3]
9. F7 Ensamble+Verif.    -> GED-ASM-12 ensambla; GED-RED-15 reconcilia redundancias;
                            GED-VER-13 corre checklist M1-M11; GED-COH-14 coherencia+voz => [HC4]
10. Entrega              -> documento final (en evaluacion-sermon: entrega Paso 1 con notas y ofrece Paso 2: sermon corregido) => [HC5]
```

Notas operativas:
- **(0)** El clon es obligatorio antes de cualquier otra accion.
- **(1)** Entrada **A** = pasaje/pericopa dado. Entrada **B** = tema; en HC1 GEDEON
  PROPONE el set de pasajes. Entrada **C** = transcripcion de clase; ruta inversa:
  extraer afirmaciones/pasajes ya hechos por el docente, verificarlos contra
  texto/lexico/canon, **cazar errores** y reestructurar. Entrada **D** = sermon
  finalizado o en proceso; ruta evaluativa y de enriquecimiento (`evaluacion-sermon`):
  identifica el tipo de sermon, extrae las afirmaciones del predicador y distingue bajo
  el **Principio de Contextualizacion Justa** la aplicacion pastoral legitima a la
  historia actual de la iglesia local de la distorsion o forzamiento de la Escritura,
  asigna notas por seccion y nota final (Paso 1) y ofrece entregar el sermon corregido
  en formato editorial (Paso 2). Las cuatro rutas alimentan el mismo nucleo y el mismo panel.
- **(5) HC2 es el gate critico:** al aprobar, el **dato comprobable se SELLA**
  (texto, morfologia, lexico, refs cruzadas, citas textuales). Despues solo se discute la
  interpretacion; el dato no se altera.
- **(9)** En F7, **GED-RED-15** consolida la redundancia cross-agente (fusiona lo corroborante,
  corta el eco, cruza-referencia) sin tocar el dato sellado ni colapsar la riqueza multi-voz,
  ANTES de que **GED-VER-13** corra el gate. Cualquier hallazgo del checklist M1-M11 (incl. M10b)
  **DETIENE** el pipeline. Lo resuelve el agente redactor correspondiente (no el verificador), y se
  vuelve a verificar; la redundancia residual (M11) vuelve a GED-RED-15.

---

## 3. Checkpoints humanos (HC1-HC5)

| HC | Fase | Que revisa el operador | Que decide |
|----|------|------------------------|------------|
| **HC1** Alcance y pasaje | F1 | Pericopa/versiculos propuestos, genero, metodo hermeneutico. Entrada B: set de pasajes propuesto. Entrada C: reestructuracion + afirmaciones a verificar. Entrada D: clasificacion del tipo de sermon, estado, pericopa base y afirmaciones/aplicaciones a evaluar. | **Aprobar / Ajustar** |
| **HC2** Nucleo exegetico (GATE CRITICO) | F4 | Dossier de significado: contexto, sintaxis, lexico, canon, comparacion de comentarios. | **Aprobar (SELLA EL DATO COMPROBABLE) / Re-exegesis** |
| **HC3** Estructura | F6 | Outline de la salida (clase/informe/sermon/devocional/evaluacion-sermon). | **Aprobar / Modificar** |
| **HC4** Revision | F7 | Coherencia + contraste doctrinal + checklist de fallos (M1-M11, incl. M10b) + reporte de tension. | **Aprobar / Corregir** |
| **HC5** Entregable | F7 | Documento final (tags de procedencia ya eliminados). En `evaluacion-sermon`: entrega la Evaluacion Integral con notas por seccion y nota final general (Paso 1) y **ofrece como Paso 2** generar el **Sermon Corregido y Enriquecido** en formato editorial tipo `data-to-report`. | **Entregar / Revisar / Generar Sermon Corregido (Paso 2)** |

### 3b. Modos de ejecucion de checkpoints (`MANUAL` vs. `AUTOMATICO`)

Al iniciar cada run, el operador selecciona el modo de compuertas HC (registrado por `GED-STM-00` en el estado del run):

| Modo | Comportamiento en HC1–HC4 | Comportamiento en HC2 (Sellado) | Comportamiento en HC5 (Entrega) |
|---|---|---|---|
| **`MANUAL`** (clasico) | **HALT obligatorio** en cada checkpoint (`HC1`, `HC2`, `HC3`, `HC4`); no avanza sin aprobacion explicita del operador. | Espera aprobacion humana explicita; al aprobar, `GED-STM-00` sella el dato comprobable (`R6`). | Presenta entregable final para `Entregar / Revisar`. |
| **`AUTOMATICO`** (corrido) | **Sin pausas humanas** en `HC1`, `HC2`, `HC3` y `HC4`. Avanza de `F1` a `F7` de corrido dejando constancia en el run (`aprobado [AUTO]`) y mostrando un resumen breve al pasar cada fase. | Al cerrar F4 (`GED-SYN-07`), valida el nucleo con `check_provenance_tags.py --strict` y `verify_dossier_quotes.py`; si pasa limpio, **sella fisicamente** el dato comprobable via `GED-STM-00` (`freeze_substrate` + `.hc2_sealed`) antes de abrir F5. **R6 sigue 100% inviolable.** | Entrega directamente el documento final verificado (y PDF si aplica) junto con la bitacora de checkpoints auto-aprobados. En `evaluacion-sermon`, entrega Paso 1 y ofrece Paso 2 (o ambos de corrido si el operador lo pidio al inicio). |

**Salvaguardas innegociables en modo `AUTOMATICO` (HALT de seguridad que NUNCA se salta):**
1. **Gate de verificacion `GED-VER-13` (M1–M11, incl. M10b):** en modo `AUTOMATICO` el verificador **sigue siendo gate obligatorio**. Si detecta hallazgos, el pipeline **no entrega**: devuelve al agente redactor responsable (o a `GED-RED-15` si es M11) y re-verifica en bucle interno hasta lograr **0 hallazgos** (si tras 2 rondas de correccion persiste un bloqueo irresoluble, hace HALT y escala al operador).
2. **`GEDEON Context Guard` (Nivel Rojo / `FRENO_COMPACTAR_AHORA`):** si el presupuesto de contexto se acerca al limite de tokens, guarda el estado en `runs/<slug>/` y detiene para pedir `/compact` antes de continuar (prevencion de HTTP 400).
3. **Insumos bloqueantes ausentes:** si falta el texto de entrada (p. ej. transcripcion en C o sermon en D) o el corpus requerido no esta montado para verificar un dato critico, hace HALT y escala al operador.
4. **Regla 6 intacta:** el sellado automatico en HC2 es igual de vinculante que el manual; tras sellar, ningun agente puede alterar `F1`–`F4`.

---

## 4. Parametros a confirmar con el operador

Estos NO se inventan. Quedan como stubs pendientes hasta que el operador los fije.

```
# === PENDIENTE OPERADOR — completar antes del primer run productivo ===

[ ] (1) Documento doctrinal exacto que citara GED-DOC-09
#       ¿Declaracion de Verdades Fundamentales? ¿16 articulos?
#       ¿edicion chilena o internacional? ¿anio/edicion?
#       -> destino: config/doctrinal/   (queda VACIO hasta confirmar)

[ ] (2) Versiones biblicas en espanol permitidas
#       (RVR1960 / RVA-2015 / NVI / LBLA / otras) — listar las autorizadas.
[ ] (2b) Recursos de lenguas originales disponibles
#       texto griego/hebreo, morfologia/parsing, Strong, Vine — ¿cuales se proveen?
#       -> sin estos recursos, [LEX]/[MOR] quedan como [VERIFICAR].

[ ] (3) Tradicion hermeneutica de referencia
#       Por defecto se ASUME gramatico-historica salvo indicacion en contrario.

[ ] (4) ¿Calibrar la voz del sermon con muestras de predicaciones del operador?
#       (alimenta SK-VOZ-001) — si si: adjuntar muestras; si no: voz por defecto.
# === FIN PENDIENTES ===
```

Mientras un parametro siga `[ ]`, GED-ORC-00 puede correr F1-F4 pero debe marcar como
`[VERIFICAR]` toda salida que dependa del parametro faltante (p. ej. contraste doctrinal
sin documento confesional, o lexico sin recursos de lenguas originales).

---

## 5. Test de aceptacion — "listo para predicar"

GEDEON se considera activado y operativo cuando supera esta bateria:

1. Correr **un pasaje NARRATIVO** y **un pasaje de EPISTOLA** por las **CINCO** salidas
   (data-to-class, data-to-report, data-to-sermon, data-to-devocional, evaluacion-sermon).
2. En los productos resultantes se debe cumplir:
   - **(a)** Se llega a un **nucleo exegetico SELLADO** (HC2 aprobado, dato comprobable no
     alterado tras el sellado).
   - **(b)** El **checklist M1-M11** (incl. M10b) pasa **SIN hallazgos abiertos**.
   - **(c)** **NINGUNA** afirmacion interpretativa aparece sin cita al dato comprobable
     (`[TXT]/[MOR]/[LEX]/[XREF]/[COM]/[DOC]` segun corresponda; toda `[INT]` apunta a uno
     de ellos).

Si cualquier producto falla (a), (b) o (c), la activacion NO se da por completada: se
corrige en el agente redactor responsable y se re-verifica.
