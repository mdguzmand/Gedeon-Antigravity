---
name: sk-red-001
description: "SK-RED-001 — reconciliacion-y-consolidacion-de-redundancias. Reducir la REDUNDANCIA CROSS-AGENTE del entregable sin perder contenido, procedencia ni riqueza. Varios agentes reportan desde perspectivas distintas (lentes de F3, reflexion de F5, empaque de F6) y sus salidas convergen en el ensamble de F7; el mismo punto interpretativo, con el mismo dato de respaldo, termina redicho en secciones distintas e infla el entregable —sobre todo en data-to-report. Esta skill..."
---

<!-- GENERADO por scripts/port_to_antigravity.py desde skills/SK-RED-001/SKILL.md
     NO editar a mano: edita el canonico y vuelve a correr el script.
     El texto de las reglas/identidades es VERBATIM del canonico. -->

# SK-RED-001 — reconciliacion-y-consolidacion-de-redundancias

> **Categoria:** reconciliacion / consolidacion · **La ejecuta:** GED-RED-15 · **Fase/Gate:** F7 (antes de GED-VER-13)

## Proposito
Reducir la REDUNDANCIA CROSS-AGENTE del entregable sin perder contenido, procedencia
ni riqueza. Varios agentes reportan desde perspectivas distintas (lentes de F3,
reflexion de F5, empaque de F6) y sus salidas convergen en el ensamble de F7; el mismo
punto interpretativo, con el mismo dato de respaldo, termina redicho en secciones
distintas e infla el entregable —sobre todo en `data-to-report`. Esta skill CONSOLIDA
esa repeticion en la capa de INTERPRETACION/prosa: fusiona lo corroborante con
atribucion, corta el eco verbatim y cruza-referencia en vez de repetir. Es la ejecucion
disciplinar de la regla operativa (2) —«la longitud no es rigor»— a nivel cross-agente,
y el reverso exacto de M10 (M10 caza el punteo excesivo; M11 caza la repeticion excesiva).

El reconciliador **redacta** (a diferencia del verificador), pero SOLO sobre la forma de
la interpretacion: nunca altera un dato sellado (R6), nunca descarta una cita (R1/R2) y
nunca colapsa una lectura alternativa ni una voz distinta (R10; evitar M9).

## Cuando se invoca
En **F7 (Ensamble & Verificacion)**, sobre la salida ensamblada por GED-ASM-12, ANTES de
GED-VER-13. El gate de F7 corre despues sobre el borrador ya consolidado y evalua la
redundancia RESIDUAL como modo **M11**. La disciplina de-dup EN ORIGEN (consolidar las
convergencias entre lentes como corroboracion en vez de repeticion) vive aguas arriba en
F4 (SK-EXE-001 / GED-SYN-07), con el mismo guard contra M9; esta skill es el pase
dedicado que barre la redundancia que sobrevive al ensamble.

## Entradas -> Salidas
- **Entradas:**
  - Documento ensamblado (clase | informe | sermon | devocional | evaluacion-sermon) con tags de procedencia.
  - Datos comprobables SELLADOS (solo lectura) y SSOT con tiering (T1/T2/T3): referencia para distinguir dato de interpretacion y corroboracion de repeticion.
  - Bloques de lecturas alternativas y secciones multi-voz/por tradicion, marcados PROTEGIDOS.
  - Tipo de pipeline (report/class/sermon/devocional/evaluacion-sermon).
- **Salidas:**
  - Documento CONSOLIDADO: redundancia fusionada o cruza-referenciada, con toda la procedencia intacta.
  - Mapa de redundancia: {ubicaciones del solape, clase (redundancia / corroboracion / riqueza / refran), accion (fusionada / citas-unidas / preservada), citas afectadas}.
  - NO produce datos comprobables nuevos ni `[INT]` nuevos.

## Procedimiento
1. **Deteccion.** Recorrer el documento y agrupar afirmaciones por (punto interpretativo, tags de dato de respaldo). Cada grupo con >=2 apariciones es un candidato a solape.
2. **Clasificacion** de cada candidato:
   - **Redundancia real** — misma afirmacion, mismo dato, redicha -> consolidar.
   - **Corroboracion** — misma afirmacion, dato/lente distinto e independiente -> enunciar una vez, UNIR las citas con atribucion; no descartar ningun dato.
   - **Riqueza legitima** — posturas/tradiciones/evidencias distintas, lecturas alternativas -> PRESERVAR (colapsar = M9).
   - **Refran homiletico** — repeticion deliberada en `sermon` -> PRESERVAR.
3. **Consolidacion** de lo redundante-real: conservar la afirmacion primaria en la seccion del agente que la produjo; sustituir los ecos por cruza-referencia; jamas borrar el dato subyacente.
4. **Union de citas** en la corroboracion: `[INT: <afirmacion> | datos: [COM:...], [XREF:...], [OFI:...] | movimiento: ...]`, cada tag con su origen y tier visibles (R4). No fundir capas.
5. **Adaptacion por pipeline:** report = consolidacion firme; class = conservar el recap didactico util, cortar la repeticion mecanica; sermon = proteger el refran; devocional = consolidacion agil y estricta para mantener el documento en **3–5 hojas** (1.500–2.500 palabras) de lectura fluida y edificante para nuevos convertidos; evaluacion-sermon = evitar diagnosticos repetidos entre las 8 secciones calificadas en el Paso 1 y proteger los refranes homileticos mientras se consolidan las notas exegeticas en el Paso 2.
6. **Cierre:** confirmar que ningun `[INT]` quedo huerfano y ningun dato se perdio; emitir el mapa de redundancia para el gate (M11) y HC4.

## Guards / antifabricacion
- **Dato intocable (R6):** ninguna consolidacion altera ni descarta un `[TXT]`/`[MOR]`/`[LEX]`/`[XREF]`/`[COM]` sellado; se recorta prosa repetida, nunca el dato.
- **Cita nunca perdida (R1/R2):** fusionar une citas; no elimina ninguna. Un `[INT]` consolidado sigue apuntando a su dato comprobable (R3); union que dejaria un `[INT]` huerfano NO se ejecuta.
- **Anti-M9 (R10) — restriccion definitoria:** ante la duda entre redundancia y riqueza, PRESERVA. Una redundancia leve es un defecto menor; suprimir una lectura alternativa es un fallo teologico (M9). Las secciones multi-voz/por tradicion y los bloques de lecturas alternativas son PROTEGIDOS.
- **Separacion de procedencia (R4):** al unir citas corroborantes, cada tag conserva capa, tier, URL y fecha; no se funde texto/lexico/comentario/doctrina/sintesis, ni `[OFI]` (tradicion) con `[WEB]` (estudio abierto).
- **Rol limitado a la forma:** el reconciliador no interpreta, no verifica existencia (eso es GED-VER-13) ni pule voz/registro (eso es GED-COH-14); solo reconcilia la repeticion cross-agente.

## Criterios de aceptacion (checkables)
- [ ] Cada grupo de solape quedo clasificado (redundancia / corroboracion / riqueza / refran); 0 solapes sin clasificar.
- [ ] Toda corroboracion se enuncia una vez con sus citas UNIDAS; 0 datos descartados frente al ensamble original (diff de citas: solo uniones, 0 supresiones).
- [ ] 0 lecturas alternativas colapsadas y 0 secciones por tradicion fusionadas (guard M9); los bloques PROTEGIDOS sobreviven intactos.
- [ ] 0 `[INT]` huerfanos introducidos por la consolidacion; cada `[INT]` consolidado conserva su ancla al dato comprobable.
- [ ] 0 datos sellados alterados (diff de dato comprobable por GED-RED-15 == 0).
- [ ] La separacion de procedencia (R4) se mantiene en toda cita unida: capa/tier/URL/fecha intactos.
- [ ] En `sermon`, el refran homiletico se preservo; 0 refranes aplanados.
- [ ] Existe el mapa de redundancia con {ubicacion, clase, accion, citas afectadas} para el gate (M11) y HC4.
