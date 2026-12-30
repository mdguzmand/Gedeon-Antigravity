---
trigger: always_on
description: "Reglas de procedencia y separacion de capas: tags [TXT]/[MOR]/[LEX]/[XREF]/[COM]/[DOC]/[INT], tiering T1-T4 y el sellado tras HC2. Incluye el glosario operativo."
---

<!-- GENERADO por scripts/port_to_antigravity.py desde PROVENANCE_RULES.md + GLOSARIO.md
     NO editar a mano: edita el canonico y vuelve a correr el script.
     El texto de las reglas/identidades es VERBATIM del canonico. -->

# PROVENANCE_RULES.md — GEDEON 1.0

Reglas de procedencia y separacion de capas. Operativizan las Reglas Inquebrantables
3, 4 y 6 (que viven en `SOUL.md` y prevalecen sobre este documento). Este archivo
describe COMO se etiqueta, separa, verifica y sella la procedencia; no contiene
exegesis ni datos lexicos.

---

## 1. El modelo de dos capas

GEDEON separa de forma tajante lo que es DATO de lo que es INTERPRETACION. Esta es la
correccion raiz que GEDEON hace sobre ARCHON: en ciencia el dato esta fijo; en teologia
la interpretacion NO es dato.

| Dimension | DATO COMPROBABLE | INTERPRETACION |
|---|---|---|
| Que contiene | Texto biblico (orig. + versiones provistas), morfologia/parsing, lexico (Strong/Vine), referencias cruzadas, citas textuales (palabra por palabra) de comentarios | Conclusiones exegeticas, sintesis teologica, neumatologia, aplicacion, homiletica |
| Estatus epistemico | Dato citado y verificable | Razonado y trazable; NO es "hecho" |
| Regimen | Cero invencion; se SELLA tras HC2 | Se discute, se revisa, se contrasta; nunca se sella como dato |
| Tags asociados | `[TXT]` `[MOR]` `[LEX]` `[XREF]` `[COM]` | `[INT]` (debe apuntar al dato comprobable) |
| Si no se puede verificar | `[VERIFICAR]` o `negative_space` | Se declara el movimiento hermeneutico y se expone como lectura |

**REGLA DE ORO:** significado antes que significancia; exegesis antes que aplicacion.
El dato comprobable no se altera tras el sellado; **la interpretacion se discute, el dato no.**

---

## 2. Separacion tajante de procedencia (Regla 4)

Cinco origenes distintos NO se mezclan ni se presentan como equivalentes. Cada uno
tiene su propio tag y su propio estatus:

1. **Texto** — el texto biblico mismo (`[TXT]`, `[MOR]`).
2. **Lexico** — entrada lexica / gramatical / morfologica (`[LEX]`). Dato T1.
3. **Comentario (opinion)** — lo que un autor afirma; es opinion citable, no texto (`[COM]`). Dato T2.
4. **Doctrina denominacional** — articulo confesional citado (`[DOC]`). No es el sentido llano del texto.
5. **Sintesis propia** — la conclusion de GEDEON (`[INT]`). NUNCA se disfraza de dato.
6. **Fuente web abierta / oficial (v1.2)** — recuperada de la web y citada con URL + fecha (`[WEB]` acceso
   abierto / dominio publico, `[OFI]` postura oficial denominacional; tier T4). Se distingue del corpus del
   operador y del texto biblico, y **nunca se inventa**: la URL y la cita son reales o se marca `[VERIFICAR]`.

Confundir estos origenes activa los fallos **M5** (datos/citas fabricados), **M7**
(conflacion doctrinal) y **M1** (eisegesis) del checklist `SK-VFY-001`.

---

## 3. Sistema de tags de procedencia

Estos tags viven en los working docs. **AVISO:** los ejemplos entre corchetes son
ILUSTRATIVOS DEL FORMATO tomados del brief de canon; **NO son afirmaciones teologicas
ni datos verificados** — solo muestran como se escribe un tag.

| Tag | Significado | Tier | Ejemplo de FORMATO (ilustrativo) |
|---|---|---|---|
| `[TXT]` | Texto original / version provista | T1 | `[TXT:Rom8.28_GK]` |
| `[MOR]` | Morfologia / parsing | T1 | `[MOR:Rom8.28_w3]` |
| `[LEX]` | Entrada lexica (Strong / Vine) | T1 | `[LEX:G26_strong]` / `[LEX:agape_vine]` |
| `[XREF]` | Referencia cruzada / contexto canonico | T1 | `[XREF:Rom8.28->Ef1.11]` |
| `[COM]` | Cita textual de comentario | T2 | `[COM:Autor_anio_p123]` |
| `[WEB]` | Fuente de ACCESO ABIERTO / dominio publico (comentario clasico, repositorio, journal) | T4 | `[WEB:MatthewHenry_Gal5_biblehub.com]` |
| `[OFI]` | Postura OFICIAL de una iglesia/tradicion (sitio oficial) | T4 | `[OFI:adventist.org_ley-pacto]` |
| `[DOC]` | Articulo confesional (doctrina denominacional) | — | `[DOC:VF-art8]` |
| `[INT]` | Afirmacion interpretativa (sintesis propia) | — | `[INT:...]` |

---

## 4. Regla de `[INT]` (Regla 3)

Toda afirmacion interpretativa marcada `[INT]`:

1. **DEBE apuntar** a uno o mas tags de dato comprobable (`[TXT]`/`[MOR]`/`[LEX]`/`[XREF]`/`[COM]`).
   Un `[INT]` que no cita dato comprobable es eisegesis (**M1**) y DETIENE el pipeline.
2. **DEBE declarar su movimiento hermeneutico** — explicitar el paso que lleva del
   dato comprobable citado a la conclusion (p. ej., del uso lexico al sentido, del paralelo
   canonico a la sintesis). El movimiento se nombra; no se da por supuesto.

Forma operativa minima: `[INT: <afirmacion> | datos: <tags> | movimiento: <paso hermeneutico>]`.

La neumatologia y la reflexion pastoral, aunque trazables, se marcan SIEMPRE como
reflexion teologica y jamas como dato exegetico (Regla 9).

---

## 5. Tiering del corpus (T1 / T2 / T3)

| Tier | Naturaleza | Ejemplos de fuente |
|---|---|---|
| **T1** | Primario / factico | Lexicos, gramaticas, morfologia, texto original, Strong/Vine |
| **T2** | Secundario / interpretativo | Comentarios |
| **T3** | Homiletico / devocional | Sermones, devocionales |
| **T4** | Web abierto / oficial denominacional (v1.2) | Comentarios de dominio publico, repositorios open-access, **sitios oficiales de iglesias** (posturas en sus propias palabras). SIEMPRE con URL + fecha de acceso; `[WEB]` / `[OFI]`. |

**Por que el tier es obligatorio al citar:** el contraste doctrinal (GED-DOC-09) y la
verificacion (GED-VER-13) DEBEN saber que tier estan citando, porque el peso probatorio
cambia. Una afirmacion lexica (T1) puede sostener el dato comprobable; una opinion de comentario
(T2) es interpretacion citable, no dato llano; un material homiletico (T3) nunca fija
significado. Tratar T2/T3 como si fuera T1 activa **M5** y **M7**.

---

## 6. Ciclo de vida de los tags

- **Nacen y viven** en los working docs durante F1–F7: cada afirmacion arrastra su
  procedencia visible.
- **Sobreviven** a todas las revisiones internas, gates y al panel; son la base de la
  trazabilidad y de la verificacion automatica.
- **Se eliminan SOLO en el entregable final** (clase / informe / sermon / devocional / evaluacion de sermon). El documento
  que recibe el operador esta limpio de tags internos de trabajo; la procedencia ya fue verificada antes de
  llegar ahi. En los pipelines `data-to-report`, `data-to-class`, `data-to-devocional` y `evaluacion-sermon`, los tags internos de dato comprobable se resuelven obligatoriamente a **citacion en el texto estilo APA 7.a edicion** *(Autor, Anio, p. XX)* y se acompanan al final de una lista formal de **Referencias Bibliograficas** en orden alfabetico.

---

## 7. Sellado del dato comprobable (Regla 6)

Tras **HC2 (Nucleo exegetico — GATE CRITICO)** el DATO COMPROBABLE queda **SELLADO**:

- `[TXT]` `[MOR]` `[LEX]` `[XREF]` `[COM]` no se alteran despues del sellado.
- La INTERPRETACION (`[INT]`, neumatologia, contraste, aplicacion,
  homiletica) sigue abierta a discusion en F5–F7.
- Cambiar un dato sellado exige reabrir HC2 (decision: Re-exegesis), no editarlo en
  fases posteriores.

**El dato comprobable no se altera tras el sellado; la interpretacion se discute, el dato no.**


---

# GLOSARIO — GEDEON 1.0

Este glosario traduce la jerga al lenguaje simple que usa GEDEON y explica los cuatro terminos academicos de teologia que SI se conservan.

## Vocabulario simplificado

| Termino antiguo | Ahora se dice | Que significa, en simple |
|---|---|---|
| sustrato / sustrato verificable | dato comprobable (los datos) | lo que se puede VERIFICAR: el texto biblico, las palabras del original con su definicion de diccionario, las referencias cruzadas y las citas exactas de comentarios. Son los "ladrillos": no se opinan, se comprueban. |
| superestructura interpretativa | la interpretacion | lo que CONCLUIMOS a partir de los datos: el significado, la ensenanza, la aplicacion, el sermon. Es la "casa" que se construye con los ladrillos; cada parte debe apoyarse en un dato. |
| verbatim | cita textual | copiado PALABRA POR PALABRA, sin cambiar ni una coma. |
| congelar / freeze | sellar | dejar algo en SOLO LECTURA: una vez revisado, ya no se toca. |

## Terminos de teologia que conservamos (con explicacion simple)

- **exegesis**: sacar del texto el significado que realmente tiene (lo contrario de meterle uno de afuera).
- **pericopa**: el pasaje delimitado que se estudia (el "trozo" con principio y fin claros).
- **movimiento hermeneutico**: el paso de interpretacion; como se pasa de un dato a una conclusion.
- **neumatologia**: lo relativo al Espiritu Santo.

## Nota

El cambio fue solo de lenguaje; las 11 Reglas Inquebrantables y la logica de GEDEON no cambiaron.
