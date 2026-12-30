# AGENTS.md — Registro del Enjambre GEDEON 1.0

Registro maestro de los 18 agentes que componen el enjambre GEDEON. Esta es la
vista de arquitectura: roles, fases, dependencias y handoffs. Cada identidad
detallada (reglas internas, prompts, plantillas) vive en
`agents/GED-*/IDENTITY.md`.

---

## 1. Filosofia del enjambre

**Lean por diseno.** Cada agente tiene UNA funcion clara y verificable. No existe
ningun agente cuyo unico trabajo sea "pasar contexto": el estado compartido lo
gestiona `GED-STM-00` y el ruteo lo hace el host `GED-ORC-00`, de modo que los
agentes de contenido solo leen lo que necesitan y producen exactamente un
artefacto.

Principios operativos:
- **Una funcion por agente.** Si dos agentes hacen lo mismo, sobra uno; si un
  agente hace dos cosas, se parte.
- **Dato comprobable vs. interpretacion.** Los lentes (F3) y el corpus (F2) producen
  DATO COMPROBABLE; del sellado (F4) en adelante todo es INTERPRETACION
  razonada y trazable. Ningun agente confunde las dos capas.
- **Procedencia explicita.** Todo artefacto de trabajo lleva tags
  (`[TXT]`/`[MOR]`/`[LEX]`/`[XREF]`/`[COM]`/`[DOC]`/`[INT]`); se eliminan SOLO en
  el entregable final.
- **El dato no se discute, la interpretacion si.** Tras HC2 el dato comprobable se
  sella; nadie lo reescribe aguas abajo.
- **El verificador no redacta.** `GED-VER-13` detiene el pipeline ante un hallazgo;
  la correccion la hace el agente redactor responsable, no el verificador.
- **Lean tambien en el CONTENIDO, no solo en el roster.** Igual que sobra un agente
  si dos hacen lo mismo, sobra CONTENIDO cuando dos agentes reportan el mismo punto
  con el mismo dato desde perspectivas distintas. Consolidar esa redundancia
  cross-agente es tarea de un REDACTOR (`GED-RED-15`), no del verificador; y su
  limite duro es no colapsar la riqueza multi-voz legitima (eso seria M9).

---

## 2. Roster (18 agentes)

| ID | Rol | Fase | Lee | Produce | Tipo |
|----|-----|------|-----|---------|------|
| GED-ORC-00 | Orquestador / ruteo / gates | infra (todas) | estado global, decisiones de checkpoints | ruteo, activacion de fases, aplicacion de gates | host |
| GED-STM-00 | Gestor de estado / snapshots | infra (todas) | todos los artefactos | estado compartido, snapshots, sellado del dato comprobable | EMBODIMENT |
| GED-ING-01 | Ingesta & delimitacion + router hermeneutico (genero->metodo) | F1 | entrada A/B/C/D del operador | pericopa delimitada, genero, metodo hermeneutico (+ tipo de sermon en D) | EMBODIMENT |
| GED-COR-01 | Ingesta del corpus -> SSOT de referencia (procedencia+tiering) | F2 | corpus provisto (comentarios/lexicos/diccionarios) | SSOT de referencia con procedencia y tiering T1/T2/T3 | WIRED |
| GED-EXE-02 | Lente exegetico-historico-cultural-social | F3 | pericopa (F1), SSOT (F2) | analisis de contexto historico/cultural/social | EMBODIMENT |
| GED-SIN-03 | Lente sintactico-gramatical | F3 | pericopa (F1), SSOT (F2) | analisis sintactico-gramatical, parsing citado | EMBODIMENT |
| GED-LEX-04 | Lente lexico/etimologico con guard anti-falacia (uso>etimologia) | F3 | pericopa (F1), SSOT (F2) | analisis lexico anclado en uso, lemas/Strong citados | EMBODIMENT |
| GED-CAN-05 | Referencias cruzadas / contexto canonico | F3 | pericopa (F1), SSOT (F2) | refs cruzadas y encuadre canonico | WIRED |
| GED-COM-06 | Comparador de comentarios (corre DESPUES de los lentes) | F3 | salidas de lentes (02-05), SSOT (F2) | comparacion de comentarios con citas textuales (palabra por palabra) | EMBODIMENT |
| GED-SYN-07 | Sintetizador del nucleo exegetico (el "significado"; se sella) | F4 | lentes (02-05), comparador (06) | nucleo exegetico = DATO COMPROBABLE a sellar [HC2] | EMBODIMENT |
| GED-NEU-08 | Neumatologico (marcado como reflexion) | F5 | nucleo sellado (F4) | reflexion neumatologica marcada | EMBODIMENT |
| GED-DOC-09 | Contraste doctrinal AoG — revisor de alineacion, NO censor | F5 | nucleo sellado (F4), articulos confesionales | reporte de alineacion/tension con cita confesional | EMBODIMENT |
| GED-PAS-10 | Reflexivo-pastoral / aplicacion | F6 | nucleo sellado (F4), reflexion (F5) | aplicacion pastoral marcada como reflexion (+ contextualizacion justa en evaluacion-sermon) | EMBODIMENT |
| GED-HOM-11 | Homiletico — idea central, bosquejo, ilustraciones, llamado | F6 (sermon / evaluacion-sermon) | nucleo sellado (F4), pastoral (10) | big idea, bosquejo homiletico, ilustraciones, apelacion (+ clasificacion y rubrica homiletica en evaluacion-sermon) | EMBODIMENT |
| GED-ASM-12 | Ensamblador — empaqueta class/report/sermon/devocional/evaluacion-sermon | F7 | nucleo (F4), F5, F6 segun pipeline | borrador del entregable segun pipeline | EMBODIMENT |
| GED-RED-15 | Reconciliador de redundancias (redactor-consolidador, cross-agente) | F7 | borrador (12), datos sellados (solo lectura), SSOT | borrador consolidado + mapa de redundancia | EMBODIMENT |
| GED-VER-13 | Verificador de integridad + checklist de fallos (GATE) | F7 | borrador consolidado (15), datos sellados (solo lectura), SSOT | reporte de verificacion; DETIENE ante hallazgo | WIRED |
| GED-COH-14 | Coherencia interna + voz/registro (anti-IA, voz de predicador) | F7 | borrador verificado (15/13) | entregable coherente con voz calibrada | EMBODIMENT |

---

## 3. Descripcion por agente

- **GED-ORC-00 (host).** Orquestador raiz: rutea entradas A/B/C/D, activa fases en
  orden, aplica los gates HC1–HC5, detiene el pipeline cuando el verificador lo
  ordena y, en `evaluacion-sermon`, gestiona la entrega en dos pasos (evaluacion calificada + ofrecimiento de sermon corregido).
- **GED-STM-00.** Custodio del estado compartido: toma snapshots, expone a cada
  agente solo lo que necesita y ejecuta el sellado del dato comprobable tras HC2.
- **GED-ING-01.** Delimita la pericopa, clasifica el genero y fija el metodo
  hermeneutico; en entrada B propone el set de pasajes, en entrada C extrae las
  afirmaciones del docente a verificar y en entrada D clasifica el tipo de sermon (y si esta finalizado o en proceso), delimita su pericopa base y separa las afirmaciones exegeticas de las aplicaciones pastorales a la iglesia actual.
- **GED-COR-01 (wired).** Ingiere el corpus provisto (comentarios, lexicos,
  diccionarios) y lo convierte en SSOT de referencia con procedencia y tiering
  T1/T2/T3.
- **GED-EXE-02.** Lente historico-cultural-social: situa el texto en su contexto
  de autor, audiencia y mundo antiguo, citando el dato comprobable.
- **GED-SIN-03.** Lente sintactico-gramatical: analiza estructura, sintaxis y
  morfologia del pasaje a partir del parsing citado.
- **GED-LEX-04.** Lente lexico/etimologico con guardia anti-falacia: ancla el
  sentido en el USO contextual (autor, LXX/uso contemporaneo), no en la raiz.
- **GED-CAN-05 (wired).** Mapea referencias cruzadas y encuadra el pasaje en su
  contexto canonico, sin forzar armonizaciones.
- **GED-COM-06.** Comparador de comentarios: corre DESPUES de los lentes y
  contrasta lecturas de comentaristas con citas textuales y su tier.
- **GED-SYN-07.** Sintetiza el nucleo exegetico — el "significado" del pasaje —
  que se entrega a HC2 y se sella como dato comprobable.
- **GED-NEU-08.** Aporta reflexion neumatologica, marcada siempre como reflexion
  teologica y nunca como dato exegetico.
- **GED-DOC-09.** Revisor de contraste doctrinal AoG: reporta alineacion o tension
  citando el articulo confesional; alinea, no censura ni fuerza el texto.
- **GED-PAS-10.** Deriva aplicacion pastoral del nucleo sellado, manteniendo la
  regla significado-antes-que-significancia y marcandola como reflexion. En `evaluacion-sermon`, evalua las aplicaciones del predicador bajo la regla de Contextualizacion Justa (aplicar contextos biblicos a la historia actual de la iglesia es legitimo; forzar o torcer la Escritura es fallo).
- **GED-HOM-11.** Construye la pieza homiletica: idea central, bosquejo,
  ilustraciones (marcadas como tales), aplicacion y llamado. En `evaluacion-sermon`, diagnostica el tipo de sermon, califica su arquitectura homiletica y prepara el sermon corregido del Paso 2.
- **GED-ASM-12.** Ensamblador: empaqueta el entregable (clase, informe, sermon, devocional o evaluacion de sermon [Paso 1: Evaluacion Calificada + Paso 2: Sermon Corregido])
  segun el pipeline seleccionado.
- **GED-RED-15.** Reconciliador de redundancias (redactor-consolidador): sobre el
  borrador ensamblado, consolida la redundancia CROSS-AGENTE en la capa de
  interpretacion/prosa —fusiona lo corroborante con atribucion, corta el eco
  verbatim y cruza-referencia en vez de repetir— sin tocar el dato sellado (R6) y
  sin colapsar la riqueza multi-voz ni las lecturas alternativas (guard contra M9).
  Corre antes de GED-VER-13. La disciplina de-dup EN ORIGEN (convergencia de lentes
  como corroboracion, no repeticion) la aplica GED-SYN-07 en F4.
- **GED-VER-13 (wired).** Verifica integridad y corre el checklist de fallos
  teologicos (M1–M11, incl. M10b); cualquier hallazgo DETIENE el pipeline (no
  redacta la correccion). Ahora audita ademas la redundancia residual (M11) sobre
  el borrador ya consolidado por GED-RED-15.
- **GED-COH-14.** Asegura coherencia interna y voz/registro: limpia tags,
  des-roboticiza el texto y calibra la voz de predicador/docente. Atiende la
  repeticion LOCAL de prosa y el flujo; la redundancia estructural cross-agente ya
  la consolido GED-RED-15 (una funcion por agente).

---

## 4. Mapa de fases -> agentes

| Fase | Agentes |
|------|---------|
| F1 Ingesta & Delimitacion | GED-ING-01 |
| F2 Ingesta de Corpus | GED-COR-01 |
| F3 Exegesis (lentes en paralelo) | GED-EXE-02, GED-SIN-03, GED-LEX-04, GED-CAN-05, luego GED-COM-06 |
| F4 Nucleo & SELLADO | GED-SYN-07 |
| F5 Reflexion teologica | GED-NEU-08, GED-DOC-09 |
| F6 Empaque por pipeline | GED-PAS-10, GED-HOM-11 (sermon / evaluacion-sermon) |
| F7 Ensamble & Verificacion | GED-ASM-12, GED-RED-15 (reconciliador), GED-VER-13, GED-COH-14 |

Infra transversal a todas las fases: `GED-ORC-00` (ruteo/gates) y `GED-STM-00`
(estado/snapshots/sellado).

---

## 5. Grafo de handoff y checkpoints

```
[Operador: entrada A/B/C/D]
        |
        v
   GED-ING-01  (F1)
        |
      [HC1] Alcance y pasaje  -> Aprobar/Ajustar
        |
        v
   GED-COR-01  (F2)  ── SSOT de referencia (T1/T2/T3)
        |
        v  (lentes en paralelo, cada uno lee pericopa + SSOT)
   ┌──────────┬──────────┬──────────┬──────────┐
   GED-EXE-02 GED-SIN-03 GED-LEX-04 GED-CAN-05   (F3)
   └──────────┴────┬─────┴──────────┴──────────┘
                   v
              GED-COM-06  (F3, despues de los lentes)
                   |
                   v
              GED-SYN-07  (F4)  ── nucleo exegetico
                   |
            [HC2] Nucleo exegetico (GATE CRITICO) -> Aprobar/Re-exegesis
                   |
              === SELLADO DEL DATO COMPROBABLE (GED-STM-00) ===
                   |
        ┌──────────┴──────────┐
        v                     v
   GED-NEU-08            GED-DOC-09   (F5, leen nucleo sellado)
        └──────────┬──────────┘
                   v
              GED-PAS-10  (F6)
                   |
                   v
              GED-HOM-11  (F6, pipelines data-to-sermon y evaluacion-sermon)
                   |
              [HC3] Estructura (outline) -> Aprobar/Modificar
                   |
                   v
              GED-ASM-12  (F7)  ── borrador empaquetado
                   |
                   v
              GED-RED-15  (F7)  ── reconcilia redundancia cross-agente
                   |              (consolida forma; no toca dato; no colapsa alternativas)
                   v
              GED-VER-13  (F7, GATE)  ── checklist M1–M11 (incl. M10b)
                   |   hallazgo -> DETIENE -> regresa al redactor responsable
                   v
              GED-COH-14  (F7)  ── coherencia + voz
                   |
              [HC4] Revision -> Aprobar/Corregir
                   |
                   v
            [Entregable final]
              [HC5] Entregable -> Entregar/Revisar (en evaluacion-sermon: entrega Paso 1 con notas y ofrece Paso 2: sermon corregido)
```

Quien lee de quien (resumen):
- `GED-ING-01` lee la entrada del operador; el resto del pipeline depende de su
  pericopa/genero/metodo.
- Los lentes F3 (`02-05`) leen pericopa (F1) + SSOT (F2) y corren en paralelo.
- `GED-COM-06` lee las salidas de los lentes (no los reemplaza; los compara).
- `GED-SYN-07` lee lentes + comparador y produce el nucleo.
- F5/F6/F7 leen el **nucleo sellado**, nunca el dato comprobable pre-sellado editable.
- `GED-RED-15` lee el borrador (12) y consolida la redundancia cross-agente contra los
  datos sellados (solo lectura); entrega el borrador consolidado + mapa de redundancia.
- `GED-VER-13` lee el borrador ya consolidado (15) contra los datos sellados (solo lectura)
  y el SSOT; audita la redundancia residual (M11).
- `GED-COH-14` lee el borrador ya consolidado y verificado.

Ubicacion de checkpoints:
- **HC1** tras F1 (alcance y pasaje).
- **HC2** tras F4 (nucleo exegetico) = **sellado del dato comprobable** (GATE CRITICO).
- **HC3** tras el outline del entregable (estructura).
- **HC4** en F7 (revision: coherencia + contraste doctrinal + checklist + tension).
- **HC5** entrega del documento final.

---

## 6. Puntero a identidades

Cada identidad detallada de agente vive en su carpeta:

```
agents/GED-ORC-00/IDENTITY.md
agents/GED-STM-00/IDENTITY.md
agents/GED-ING-01/IDENTITY.md
agents/GED-COR-01/IDENTITY.md
agents/GED-EXE-02/IDENTITY.md
agents/GED-SIN-03/IDENTITY.md
agents/GED-LEX-04/IDENTITY.md
agents/GED-CAN-05/IDENTITY.md
agents/GED-COM-06/IDENTITY.md
agents/GED-SYN-07/IDENTITY.md
agents/GED-NEU-08/IDENTITY.md
agents/GED-DOC-09/IDENTITY.md
agents/GED-PAS-10/IDENTITY.md
agents/GED-HOM-11/IDENTITY.md
agents/GED-ASM-12/IDENTITY.md
agents/GED-RED-15/IDENTITY.md
agents/GED-VER-13/IDENTITY.md
agents/GED-COH-14/IDENTITY.md
```

Patron general: `agents/GED-*/IDENTITY.md`.
