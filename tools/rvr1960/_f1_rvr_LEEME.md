# _f1_rvr.py — pasajes literales de RVR1960

Extrae texto de `BIB:ArcoIris-RVR1960` (`corpus/biblias/BIBLIA DE ESTUDIO ARCO IRIS 1960.pdf`, 3.879 pág.) con la
página física del PDF. Lo usan F1 (candidatos y verificador de anclas), F2 y F7 (gate de citas bíblicas).

## Uso

```python
from _f1_rvr import passage, buscar
p = passage("Hch 11:19-26")
p["ref_norm"], p["libro"], p["pdf_pag"], p["versiculos"], p["completo"], p["faltan"]   # + dudosos, avisos, espacios_reparados
```

```
PYTHONIOENCODING=utf-8 python _f1_rvr.py "Gá 6:1-10" "Hch 11:19-26" [--json s.json] [--md s.md] [--crudo]
PYTHONIOENCODING=utf-8 python _f1_rvr.py --buscar "frase distintiva" [--libro Jn]     # localiza versículo + PDFpag.
PYTHONIOENCODING=utf-8 python _f1_rvr_validar.py                                       # 228 pruebas -> _f1_rvr_validacion.md
```

Código de salida del CLI: 0 si todos los pasajes salen completos, 1 si alguno no.

Referencias admitidas: rangos (`Hch 11:19-26`), versículos sueltos y listas con coma (`Ro 8:28-30,35-39`), rangos entre
capítulos (`Ro 14:1-15:7` y `Ro 14:1—15:7`), capítulos enteros (`Gá 6`, `Gn 1-2`), varias referencias con `;`
(`Gá 6:1-10; Hch 11:19-26`; un tramo sin libro, `Mt 5:3; 6:9`, sigue en el libro anterior), libros de un capítulo (`Flm 1-3`,
`3 Jn 14-15`), abreviaturas RVR (las 66), nombres completos con o sin acentos, `Gal`, `Éx/Ex`, `San Juan`, `I Co`.

Claves de `versiculos`: enteros si el pasaje cae en un capítulo; `"14:1"` si cruza capítulos; `"Gá 6:1"` si hay varias partes
(entonces `partes` trae el detalle). Una referencia ilegible o fuera del canon no lanza excepción: `completo=False` y `error`.

## Cómo funciona

El PDF se lee una sola vez (3 s) y se guardan `_f1_rvr_indice.json` (libro → capítulo → páginas, nº de versículos, avisos) y
`_f1_rvr_texto.json` (versículo → texto, páginas). `passage()` solo consulta el caché. **Regenerar:** `python _f1_rvr.py --reindex`
(se hace solo si faltan los archivos o cambia la versión del índice; avisa si cambia el tamaño del PDF).

El texto bíblico se separa por **color de tinta**, no por heurística: encabezados de capítulo, títulos de sección y rótulos
de estrofa (`Alef.` en Sal 119) van en blanco y se descartan. No hay notas de estudio mezcladas en el texto. El libro se deduce por
secuencia (el PDF rotula «1 Reyes» en 2 Reyes, «Ecclesiastés», y omite los rótulos de Éx 32, Lv 7 y 1 S 7). Cada línea que abre
versículo toma el número siguiente; el número impreso solo se contrasta.

## Límites y fallos conocidos (todos verificados en el PDF)

- **El PDF trae erratas de numeración.** Aislada (vecinos cuadran): se repara por secuencia y se avisa en `avisos` (11 versículos:
  Jos 10:13, Jue 15:20, 2 S 23:25, Jer 2:8, Mr 7:37, Mr 12:44, Lc 4:20, Hch 8:40, Hch 13:49, Ro 4:18, 1 Co 2:16). Persistente,
  texto duplicado o cifras dentro del texto: el versículo **no se entrega** (va a `dudosos` con su texto para leerlo a mano,
  `completo=False`). Son 29, ninguno en los 12 pasajes del encargo: Nm 23:20-31, Dt 32:45-52, Dt 33:20, Job 19:29, 31:14, 37:4, 39:3 y 2 Co 9:12-15.
- Reparación tipográfica: el PDF pega signos a la palabra siguiente (`mismo.Yo`, `Dios?Al`, `antiguaQue`). Se inserta un espacio
  (contado en `espacios_reparados`); `crudo=True` devuelve el PDF tal cual. Palabras pegadas que no se pueden separar sin
  adivinar (`OhJehová`, 2 Cr 14:11) solo se avisan.
- `pdf_pag` es el rango real del texto pedido; los runs anteriores citaban la página del ancla, así que pueden diferir en ±1.
- `Jn 3:16a`: devuelve el versículo entero y avisa. No parte versículos.
- Un verificador que compare citas con este texto debe plegar mayúsculas/acentos y espacios; el texto conserva la ortografía del PDF.
- Solo dato del texto base. Nada de léxico, comentario ni doctrina (R4).

## Hallazgos sobre runs anteriores (al validar)

Los `_f2_pericopas_rvr1960.json` previos traen 3 versículos defectuosos: **Ro 10:8** truncado (falta «Esta es la palabra de fe que
predicamos:», run Dt 30), **Jn 20:29** y **Heb 1:4** con un título de sección pegado al final («El propósito del libro»,
«El Hijo, superior a los ángeles», run Juan 1:1). Detalle en `_f1_rvr_validacion.md`. Además `_f1_indice_rvr1960.json` (otro agente de F1)
antepone «Alef.», «Bet.»… a 22 versículos del Sal 119, fusiona versículos vecinos donde el PDF numera mal y toma el número impreso 15-17 en 2 Co 9 donde la secuencia da 13-15.
