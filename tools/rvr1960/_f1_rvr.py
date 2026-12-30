#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_f1_rvr.py - texto LITERAL de RVR1960 desde el PDF Arco Iris (GEDEON 1.0, F1/F2/F7).

Uso como modulo:
    from _f1_rvr import passage
    p = passage("Hch 11:19-26")
    p["ref_norm"], p["libro"], p["pdf_pag"], p["versiculos"], p["completo"], p["faltan"]

Uso como CLI:
    PYTHONIOENCODING=utf-8 python _f1_rvr.py "Gá 6:1-10" "Hch 11:19-26" [--json s.json] [--md s.md]
    PYTHONIOENCODING=utf-8 python _f1_rvr.py --reindex          # regenera el indice (unos segundos)
    PYTHONIOENCODING=utf-8 python _f1_rvr.py --buscar "frase distintiva" [--libro Jn]

Diseno: el PDF se lee UNA vez (build) y se guardan dos caches junto a este script:
  _f1_rvr_indice.json  libro -> capitulo -> paginas fisicas, n.o de versiculos, avisos del parseo
  _f1_rvr_texto.json   libro -> capitulo -> versiculo -> [texto, pdf_pag_ini, pdf_pag_fin]
passage() solo consulta esos caches; no abre el PDF.

Como se distingue el texto biblico de lo demas (verificado sobre las 3.879 paginas):
  * encabezados de capitulo y titulos de seccion estan en tinta BLANCA (sobre franja de color):
    se descartan por color, no por heuristica de texto;
  * el cuerpo es tinta oscura (casi siempre color 0; algunos versiculos 855309);
  * cada versiculo empieza en una linea nueva: «18.Y dijo...» en prosa, «5 Y este...» o «6Para...» en poesia
    (los estilos se mezclan dentro de un capitulo);
  * maquina de estados: el libro sale de la secuencia de encabezados (los rotulos del PDF tienen erratas),
    cada linea-marcador abre el versiculo siguiente y el numero impreso solo se contrasta: errata aislada =
    reparada y avisada; desviacion persistente, texto duplicado o cifras en el texto = DUDOSO.
Si un versiculo falta o es dudoso, passage() devuelve completo=False con la lista `faltan` (y el texto
dudoso aparte, en `dudosos`). Jamas se rellena. Ver _f1_rvr_LEEME.md y _f1_rvr_validar.py.
"""
import argparse
import json
import os
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MASTER = AQUI.parent.parent if (AQUI.parent.parent / "corpus").exists() else Path(r"D:\GEDEON-1.0")
BIBLIA = MASTER / "corpus" / "biblias" / "BIBLIA DE ESTUDIO ARCO IRIS 1960.pdf"
BIB_CLAVE = "BIB:ArcoIris-RVR1960"
F_INDICE = AQUI / "_f1_rvr_indice.json"
F_TEXTO = AQUI / "_f1_rvr_texto.json"
VERSION_INDICE = 2
BLANCO = 0xFFFFFF

# (clave ascii, abreviatura RVR1960, nombre, n.o de capitulos). Orden canonico = orden del PDF.
# El n.o de capitulos es estructura canonica del canon protestante y se usa SOLO para
# validar la secuencia de encabezados del PDF; el texto jamas sale de aqui.
LIBROS = [
    ("gn", "Gn", "Génesis", 50), ("ex", "Éx", "Éxodo", 40), ("lv", "Lv", "Levítico", 27),
    ("nm", "Nm", "Números", 36), ("dt", "Dt", "Deuteronomio", 34), ("jos", "Jos", "Josué", 24),
    ("jue", "Jue", "Jueces", 21), ("rt", "Rt", "Rut", 4), ("1s", "1 S", "1 Samuel", 31),
    ("2s", "2 S", "2 Samuel", 24), ("1r", "1 R", "1 Reyes", 22), ("2r", "2 R", "2 Reyes", 25),
    ("1cr", "1 Cr", "1 Crónicas", 29), ("2cr", "2 Cr", "2 Crónicas", 36), ("esd", "Esd", "Esdras", 10),
    ("neh", "Neh", "Nehemías", 13), ("est", "Est", "Ester", 10), ("job", "Job", "Job", 42),
    ("sal", "Sal", "Salmos", 150), ("pr", "Pr", "Proverbios", 31), ("ec", "Ec", "Eclesiastés", 12),
    ("cnt", "Cnt", "Cantares", 8), ("is", "Is", "Isaías", 66), ("jer", "Jer", "Jeremías", 52),
    ("lm", "Lm", "Lamentaciones", 5), ("ez", "Ez", "Ezequiel", 48), ("dn", "Dn", "Daniel", 12),
    ("os", "Os", "Oseas", 14), ("jl", "Jl", "Joel", 3), ("am", "Am", "Amós", 9),
    ("abd", "Abd", "Abdías", 1), ("jon", "Jon", "Jonás", 4), ("mi", "Mi", "Miqueas", 7),
    ("nah", "Nah", "Nahúm", 3), ("hab", "Hab", "Habacuc", 3), ("sof", "Sof", "Sofonías", 3),
    ("hag", "Hag", "Hageo", 2), ("zac", "Zac", "Zacarías", 14), ("mal", "Mal", "Malaquías", 4),
    ("mt", "Mt", "Mateo", 28), ("mr", "Mr", "Marcos", 16), ("lc", "Lc", "Lucas", 24),
    ("jn", "Jn", "Juan", 21), ("hch", "Hch", "Hechos", 28), ("ro", "Ro", "Romanos", 16),
    ("1co", "1 Co", "1 Corintios", 16), ("2co", "2 Co", "2 Corintios", 13), ("ga", "Gá", "Gálatas", 6),
    ("ef", "Ef", "Efesios", 6), ("fil", "Fil", "Filipenses", 4), ("col", "Col", "Colosenses", 4),
    ("1ts", "1 Ts", "1 Tesalonicenses", 5), ("2ts", "2 Ts", "2 Tesalonicenses", 3),
    ("1ti", "1 Ti", "1 Timoteo", 6), ("2ti", "2 Ti", "2 Timoteo", 4), ("tit", "Tit", "Tito", 3),
    ("flm", "Flm", "Filemón", 1), ("heb", "Heb", "Hebreos", 13), ("stg", "Stg", "Santiago", 5),
    ("1p", "1 P", "1 Pedro", 5), ("2p", "2 P", "2 Pedro", 3), ("1jn", "1 Jn", "1 Juan", 5),
    ("2jn", "2 Jn", "2 Juan", 1), ("3jn", "3 Jn", "3 Juan", 1), ("jud", "Jud", "Judas", 1),
    ("ap", "Ap", "Apocalipsis", 22),
]
POR_CLAVE = {b[0]: i for i, b in enumerate(LIBROS)}

# alias (ya plegados: sin acentos, minusculas, sin puntos ni espacios) -> clave
_BASE = {
    "gn": "genesis gn gen", "ex": "exodo ex exo", "lv": "levitico leviticos lv lev",
    "nm": "numeros nm num", "dt": "deuteronomio dt deu deut", "jos": "josue jos",
    "jue": "jueces jue juec", "rt": "rut rt", "esd": "esdras esd", "neh": "nehemias neh",
    "est": "ester est", "job": "job", "sal": "salmos salmo sal", "pr": "proverbios pr prov",
    "ec": "eclesiastes ec ecl eccl", "cnt": "cantares cantar cantardeloscantares cantaresdesalomon cnt cant",
    "is": "isaias is isa", "jer": "jeremias jer", "lm": "lamentaciones lm lam",
    "ez": "ezequiel ez eze ezq", "dn": "daniel dn dan", "os": "oseas os ose", "jl": "joel jl joe",
    "am": "amos am", "abd": "abdias abd", "jon": "jonas jon", "mi": "miqueas mi miq",
    "nah": "nahum nah", "hab": "habacuc hab", "sof": "sofonias sof", "hag": "hageo hag",
    "zac": "zacarias zac", "mal": "malaquias mal",
    "mt": "mateo sanmateo mt mat", "mr": "marcos sanmarcos mr mc mar", "lc": "lucas sanlucas lc luc",
    "jn": "juan sanjuan jn jua", "hch": "hechos hechosdelosapostoles hch hec",
    "ro": "romanos ro rom", "ga": "galatas gal ga", "ef": "efesios ef efe",
    "fil": "filipenses fil flp fili", "col": "colosenses col", "tit": "tito tit",
    "flm": "filemon flm filem", "heb": "hebreos heb", "stg": "santiago stg sant",
    "jud": "judas jud", "ap": "apocalipsis ap apoc",
}
# libros numerados: clave base -> alias sin numero
_NUM = {
    "s": ("1s", "2s", "s sa sam samuel"), "r": ("1r", "2r", "r re rey reyes"),
    "cr": ("1cr", "2cr", "cr cro cron cronicas"), "co": ("1co", "2co", "co cor corintios"),
    "ts": ("1ts", "2ts", "ts tes tesalonicenses"), "ti": ("1ti", "2ti", "ti tim timoteo"),
    "p": ("1p", "2p", "p pe ped pedro"), "jn": ("1jn", "2jn", "jn jua juan", "3jn"),
}
ALIAS = {}
for _k, _s in _BASE.items():
    for _a in _s.split():
        ALIAS[_a] = _k
for _base, _t in _NUM.items():
    for _i, _clave in enumerate((_t[0], _t[1]) + ((_t[3],) if len(_t) > 3 else ()), start=1):
        for _a in _t[2].split():
            ALIAS[f"{_i}{_a}"] = _clave


def _fold(s):
    s = unicodedata.normalize("NFKD", str(s))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def _norm(s):
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()


# ---------------------------------------------------------------- CONSTRUCCION DEL INDICE

_RE_CAP = re.compile(r"^\s*(.+?)\s+cap\.?\s+(\d+)\s*$", re.I)
_RE_PROSA = re.compile(r"^\s*(\d{1,3})\.(?!\d)\s*(.*)$")        # «18.Y dijo...»
_RE_POESIA = re.compile(r"^\s*(\d{1,3})\s+(\S.*)$")               # «5 Y este, como esposo...»
_RE_PEGADO = re.compile(r"^\s*(\d{1,3})(?=[A-ZÁÉÍÓÚÑ¿¡])(.*)$")   # «6Para que inquieras...» (errata de imprenta)
LARGO_SOSPECHOSO = 900  # caracteres: por encima se avisa (posible fusion de versiculos)


def _lineas(doc):
    """(pag_fisica, texto_blanco, texto_cuerpo) por linea, en orden de lectura del PDF."""
    for pno in range(len(doc)):
        for b in doc[pno].get_text("dict")["blocks"]:
            if b.get("type") != 0:
                continue
            for ln in b["lines"]:
                blanco = "".join(s["text"] for s in ln["spans"] if s["color"] == BLANCO)
                cuerpo = "".join(s["text"] for s in ln["spans"] if s["color"] != BLANCO)
                yield pno + 1, blanco, cuerpo


def _escanear(doc):
    """Recorre el PDF una vez. Devuelve (capitulos, avisos_globales, n_mixtas).
    capitulos: lista en orden de documento de {bi, cap, pag_ini, pag_fin, bloques, avisos};
    bloque = {imp (n.o impreso), partes (lineas), p1, p2}."""
    capitulos, avisos, nombres_raros = [], [], {}
    cc = None
    bi = None
    n_mixtas = 0

    def abrir(n, pag):
        nonlocal cc
        cc = {"bi": bi, "cap": n, "pag_ini": pag, "pag_fin": pag, "bloques": [], "avisos": []}
        capitulos.append(cc)

    for pag, blanco, cuerpo in _lineas(doc):
        # --- tinta blanca: encabezados de capitulo y titulos de seccion (se descartan)
        if blanco.strip():
            if cuerpo.strip():
                n_mixtas += 1
            m = _RE_CAP.match(_norm(blanco))
            if m:
                nombre, n = m.group(1), int(m.group(2))
                if n == 1:
                    if cc is not None and cc["cap"] != LIBROS[bi][3]:
                        avisos.append(f"PDFpag.{pag}: {LIBROS[bi][2]} termina en cap. {cc['cap']}; el canon trae {LIBROS[bi][3]}")
                    bi = 0 if bi is None else min(bi + 1, len(LIBROS) - 1)
                    abrir(1, pag)
                elif bi is None:
                    avisos.append(f"PDFpag.{pag}: encabezado {nombre!r} cap. {n} antes del primer libro")
                else:
                    if n != cc["cap"] + 1:
                        avisos.append(f"PDFpag.{pag}: encabezado {nombre!r} dice cap. {n}; la secuencia pide {cc['cap'] + 1} "
                                      f"({LIBROS[bi][2]} {cc['cap'] + 1}; manda la secuencia)")
                    abrir(cc["cap"] + 1, pag)
                if bi is not None:  # nombre del encabezado vs libro por secuencia: solo informativo
                    nf = _fold(nombre).replace(" ", "")
                    nf = nf[3:] if nf.startswith("san") and len(nf) > 6 else nf
                    bf = _fold(LIBROS[bi][2]).replace(" ", "")
                    if not (nf in bf or bf in nf):
                        nombres_raros.setdefault((bi, nombre), []).append(cc["cap"])
            if not cuerpo.strip():
                continue
        if cc is None:
            continue  # portada y leyenda previas a Genesis
        t = _norm(cuerpo)
        if not t:
            continue
        cc["pag_fin"] = max(cc["pag_fin"], pag)
        ult = len(cc["bloques"])

        # --- ¿marcador de versiculo? Dos estilos que pueden mezclarse dentro de un capitulo.
        marca = None
        m = _RE_PROSA.match(t)
        if m:
            marca = (int(m.group(1)), m.group(2))
        else:  # estilos con espacio o pegado: solo se aceptan si el n.o es el esperado (ult + 1)
            m = _RE_POESIA.match(t) or _RE_PEGADO.match(t)
            if m and int(m.group(1)) == ult + 1:
                marca = (int(m.group(1)), m.group(2))
        if marca:
            num, resto = marca
            if num == 1 and ult >= 1:
                # capitulo sin encabezado en el PDF: la numeracion se reinicia
                if cc["cap"] + 1 > LIBROS[bi][3]:
                    avisos.append(f"PDFpag.{pag}: reinicio de versiculos tras {LIBROS[bi][2]} {cc['cap']} (ultimo capitulo del canon)")
                else:
                    avisos.append(f"PDFpag.{pag}: sin encabezado de capitulo en el PDF; {LIBROS[bi][2]} {cc['cap'] + 1} inferido por reinicio de versiculos")
                    abrir(cc["cap"] + 1, pag)
            cc["bloques"].append({"imp": num, "partes": [resto], "p1": pag, "p2": pag})
            continue
        # --- continuacion del versiculo abierto, o texto suelto antes del v.1
        if cc["bloques"]:
            cc["bloques"][-1]["partes"].append(t)
            cc["bloques"][-1]["p2"] = pag
        else:
            cc["avisos"].append(f"PDFpag.{pag}: texto de cuerpo antes del v.1 (no se incluye): {t[:60]!r}")

    if cc is not None and cc["cap"] != LIBROS[bi][3]:
        avisos.append(f"{LIBROS[bi][2]} termina en cap. {cc['cap']}; el canon trae {LIBROS[bi][3]}")
    if bi != len(LIBROS) - 1:
        avisos.append(f"el parseo termino en el libro n.o {bi}, no en el ultimo")
    for (b, nombre), caps in nombres_raros.items():
        avisos.append(f"encabezado {nombre!r} en {len(caps)} capitulo(s) de {LIBROS[b][2]} (errata del PDF; manda la secuencia)")
    return capitulos, avisos, n_mixtas


def _unir(partes):
    """Une las lineas de un versiculo con un espacio; si una linea acaba en guion (nombres
    compuestos partidos al final de linea: «Quiriat-» + «jearim») se pega sin espacio."""
    out = ""
    for t in partes:
        if not out:
            out = t
        elif out.endswith("-"):
            out += t
        else:
            out += " " + t
    return _norm(out)


def _cerrar_capitulo(c):
    """Asigna n.o de versiculo por SECUENCIA (cada linea-marcador abre el siguiente) y contrasta con
    el n.o impreso. Devuelve ({n: [texto, p1, p2] | [texto, p1, p2, estado, impreso]}, avisos).
      estado 'r' = reparado: el PDF imprime otro numero, pero el anterior y el siguiente cuadran
                   (errata de imprenta aislada); se usa el n.o de secuencia y se avisa;
      estado 'd' = dudoso: la numeracion impresa se desvia de forma persistente o el texto
                   duplica el de otro versiculo; no se entrega como pasaje fiable."""
    bl = c["bloques"]
    k = len(bl)
    imp = [b["imp"] for b in bl]
    txt = [_unir(b["partes"]) for b in bl]
    est = [None] * k
    motivo = [""] * k
    for i in range(k):
        if imp[i] == i + 1:
            continue
        prev_ok = i == 0 or imp[i - 1] == i
        next_ok = i == k - 1 or imp[i + 1] == i + 2
        est[i] = "r" if (prev_ok and next_ok) else "d"
        if est[i] == "d":
            motivo[i] = f"numeracion impresa desviada (imprime {imp[i]}, secuencia {i + 1})"
    for i in range(k):  # digitos dentro del texto = restos de numeracion o errata del PDF (RVR1960 no lleva cifras)
        if re.search(r"\d", txt[i]):
            est[i], motivo[i] = "d", "cifras dentro del texto del versiculo (resto de numeracion o errata del PDF)"
    for i in range(k):  # un reparado cuyo texto duplica otro versiculo del capitulo no es fiable
        if est[i] == "r" and txt.count(txt[i]) > 1:
            est[i], motivo[i] = "d", "texto identico al de otro versiculo del capitulo tras errata de numeracion"
    for i in range(1, k):  # el versiculo previo a una desviacion persistente pudo absorber un marcador perdido
        if est[i] == "d" and est[i - 1] is None and "desviada" in motivo[i]:
            est[i - 1], motivo[i - 1] = "d", "contiguo a una ruptura de numeracion (posible fusion con el siguiente)"
    out, av = {}, []
    for i in range(k):
        reg = [txt[i], bl[i]["p1"], bl[i]["p2"]]
        if est[i]:
            reg += [est[i], imp[i], motivo[i]]
            if est[i] == "r":
                av.append(f"PDFpag.{bl[i]['p1']}: el PDF imprime «{imp[i]}» donde la secuencia pide el v.{i + 1}; "
                          f"se asigna {i + 1} (los versiculos vecinos cuadran)")
            else:
                av.append(f"PDFpag.{bl[i]['p1']}: v.{i + 1} DUDOSO: {motivo[i]}")
        if len(txt[i]) > LARGO_SOSPECHOSO:
            av.append(f"v.{i + 1}: texto de {len(txt[i])} caracteres (posible fusion de versiculos)")
        out[i + 1] = reg
    return out, av


def _escribir(ruta, contenido):
    """Escritura atomica (evita que otro proceso lea un cache a medio escribir)."""
    tmp = ruta.with_name(ruta.name + f".{os.getpid()}.tmp")
    tmp.write_text(contenido, encoding="utf-8")
    os.replace(tmp, ruta)


def construir_indice(verbose=True):
    """Lee el PDF completo y escribe _f1_rvr_indice.json y _f1_rvr_texto.json."""
    import fitz  # PyMuPDF

    if not BIBLIA.exists():
        raise SystemExit(f"No existe la Biblia base: {BIBLIA}")
    doc = fitz.open(BIBLIA)
    npag = len(doc)
    capitulos, avisos, n_mixtas = _escanear(doc)
    doc.close()

    texto, libros_idx = {}, {}
    n_vv = n_cap = n_rep = n_dud = 0
    por_cap = {(c["bi"], c["cap"]): c for c in capitulos}
    for bi, (clave, abrev, nombre, ncap) in enumerate(LIBROS):
        caps_idx, texto[clave] = {}, {}
        for n in range(1, ncap + 1):
            c = por_cap.get((bi, n))
            if c is None or not c["bloques"]:
                caps_idx[str(n)] = {"pags": None, "n_vv": 0, "avisos": ["capitulo ausente del parseo"]}
                continue
            vv, av = _cerrar_capitulo(c)
            texto[clave][str(n)] = {str(v): r for v, r in vv.items()}
            rep = {str(v): r[4] for v, r in vv.items() if len(r) > 3 and r[3] == "r"}
            dud = [v for v, r in vv.items() if len(r) > 3 and r[3] == "d"]
            n_vv += len(vv)
            n_cap += 1
            n_rep += len(rep)
            n_dud += len(dud)
            caps_idx[str(n)] = {"pags": [c["pag_ini"], c["pag_fin"]], "n_vv": len(vv), "ultimo_vv": len(vv),
                                "reparados": rep, "dudosos": dud, "avisos": c["avisos"] + av}
        libros_idx[clave] = {"abrev": abrev, "nombre": nombre, "n_cap": ncap, "capitulos": caps_idx}
    meta = {
        "version": VERSION_INDICE, "fuente": BIB_CLAVE,
        "pdf": str(BIBLIA), "pdf_bytes": BIBLIA.stat().st_size, "pdf_paginas": npag,
        "generado": datetime.now().isoformat(timespec="seconds"),
        "capitulos": n_cap, "versiculos": n_vv, "versiculos_reparados": n_rep, "versiculos_dudosos": n_dud,
        "lineas_mixtas_blanco_cuerpo": n_mixtas, "avisos_globales": avisos,
    }
    _escribir(F_TEXTO, json.dumps(texto, ensure_ascii=False))
    _escribir(F_INDICE, json.dumps({"meta": meta, "libros": libros_idx}, ensure_ascii=False, indent=1))
    if verbose:
        print(f"indice: {n_cap} capitulos, {n_vv} versiculos ({n_rep} reparados, {n_dud} dudosos) "
              f"-> {F_INDICE.name}, {F_TEXTO.name}", file=sys.stderr)
        for a in avisos:
            print("  aviso:", a, file=sys.stderr)
    return meta


_CACHE = {}


def _cargar():
    if "idx" in _CACHE:
        return _CACHE["idx"], _CACHE["txt"]
    if not (F_INDICE.exists() and F_TEXTO.exists()):
        construir_indice()
    idx = json.loads(F_INDICE.read_text(encoding="utf-8"))
    if idx.get("meta", {}).get("version") != VERSION_INDICE:
        construir_indice()
        idx = json.loads(F_INDICE.read_text(encoding="utf-8"))
    txt = json.loads(F_TEXTO.read_text(encoding="utf-8"))
    if BIBLIA.exists() and BIBLIA.stat().st_size != idx["meta"].get("pdf_bytes"):
        print("AVISO _f1_rvr: el PDF base cambio desde que se genero el indice; ejecuta --reindex", file=sys.stderr)
    _CACHE["idx"], _CACHE["txt"] = idx, txt
    return idx, txt


# ---------------------------------------------------------------- ANALISIS DE REFERENCIAS

_DASH = re.compile(r"[\u2010-\u2015\u2212\u2e3a\u2e3b]")
_ORD = [(r"^primer[ao]?\s+", "1"), (r"^segund[ao]\s+", "2"), (r"^tercer[ao]?\s+", "3"),
        (r"^iii\s+", "3"), (r"^ii\s+", "2"), (r"^i\s+", "1")]


class RefError(ValueError):
    pass


def _libro_de(nombre_crudo):
    s = _fold(nombre_crudo).replace(".", " ")
    s = _norm(s)
    for pat, d in _ORD:
        if re.match(pat, s):
            s = d + " " + re.sub(pat, "", s)
            break
    clave_alias = s.replace(" ", "")
    clave = ALIAS.get(clave_alias)
    if clave is None:
        raise RefError(f"libro desconocido: {nombre_crudo!r}")
    return POR_CLAVE[clave]


def parsear_ref(texto):
    """Convierte «Ro 14:1-15:7; Gá 6:1-10» en una lista de tramos
    [{libro: n.o de libro, c1, v1, c2, v2}] con v1/v2 = None cuando se pide el capitulo entero.
    Un tramo sin libro («Mt 5:3; 6:9») continua el libro anterior.
    Lanza RefError si la referencia no se entiende (no se adivina)."""
    s = _DASH.sub("-", str(texto).replace("\xa0", " "))
    segmentos = [x.strip() for x in s.split(";") if x.strip()]
    if not segmentos:
        raise RefError("referencia vacia")
    partes, bi_prev = [], None
    for seg in segmentos:
        f = _fold(seg).strip()
        if bi_prev is not None and re.match(r"^\d+\s*:\s*\d", f):
            bi, num = bi_prev, f  # «cap:vers» sin libro -> continua el libro anterior
        else:
            m = re.match(r"^\s*((?:[123]\s*\.?\s*|i{1,3}\s+|primer[ao]?\s+|segund[ao]\s+|tercer[ao]?\s+)?[a-z][a-z\s.]*?)\s*(\d[\d\s:.,\-ab]*)?$", f)
            if not m:
                raise RefError(f"no entiendo la referencia: {seg!r}")
            nombre, num = m.group(1).strip(), (m.group(2) or "").strip()
            bi = _libro_de(nombre)
        if not num:
            raise RefError(f"falta capitulo/versiculo en {seg!r}")
        bi_prev = bi
        partes.extend(_parsear_numeros(bi, num, seg))
    return partes


def _parsear_numeros(bi, num, seg):
    abrev, ncap = LIBROS[bi][1], LIBROS[bi][3]
    num = re.sub(r"\s+", "", num)
    sub = bool(re.search(r"\d[ab]\b", num))
    num = re.sub(r"(\d)[ab]\b", r"\1", num)  # «16a»: se entrega el versiculo entero (passage() lo avisa)
    num = re.sub(r"(?<=\d)\.(?=\d)", ":", num) if ":" not in num else num  # «Jn 3.16»
    out = []
    uno = ncap == 1
    if ":" not in num and not uno:
        # capitulo(s) enteros: «Gá 6», «Gá 5-6», o varios separados por coma
        for tr in num.split(","):
            m = re.fullmatch(r"(\d+)(?:-(\d+))?", tr)
            if not m:
                raise RefError(f"no entiendo {seg!r}")
            c1 = int(m.group(1)); c2 = int(m.group(2) or c1)
            out.append({"libro": bi, "c1": c1, "v1": None, "c2": c2, "v2": None, "sub": sub})
        return out
    cap_actual = 1 if uno and ":" not in num else None
    for tr in num.split(","):
        if not tr:
            continue
        m = re.fullmatch(r"(?:(\d+):)?(\d+)(?:-(?:(\d+):)?(\d+))?", tr)
        if not m:
            raise RefError(f"no entiendo {seg!r} (tramo {tr!r})")
        c_ini, v_ini, c_fin, v_fin = m.groups()
        if c_ini is not None:
            cap_actual = int(c_ini)
        if cap_actual is None:
            raise RefError(f"falta el capitulo en {seg!r}")
        c1, v1 = cap_actual, int(v_ini)
        if v_fin is None:
            c2, v2 = c1, v1
        else:
            c2, v2 = (int(c_fin) if c_fin else c1), int(v_fin)
            if c_fin:
                cap_actual = c2
        if (c2, v2) < (c1, v1):
            raise RefError(f"rango invertido en {seg!r}")
        out.append({"libro": bi, "c1": c1, "v1": v1, "c2": c2, "v2": v2, "sub": sub})
    return out


def _norm_parte(p):
    abrev = LIBROS[p["libro"]][1]
    ncap = LIBROS[p["libro"]][3]
    c1, v1, c2, v2 = p["c1"], p["v1"], p["c2"], p["v2"]
    if v1 is None:
        return f"{abrev} {c1}" if c1 == c2 else f"{abrev} {c1}-{c2}"
    if ncap == 1:
        return f"{abrev} {v1}" if v1 == v2 else f"{abrev} {v1}-{v2}"
    if c1 == c2:
        return f"{abrev} {c1}:{v1}" if v1 == v2 else f"{abrev} {c1}:{v1}-{v2}"
    return f"{abrev} {c1}:{v1}-{c2}:{v2}"


# ---------------------------------------------------------------- EXTRACCION

# Reparacion tipografica (solo en passage(), nunca en el cache): el PDF trae signos de puntuacion
# pegados a la palabra siguiente («mismo.Yo», «Dios?Al contrario») y, en Job, palabras pegadas
# en el corte de hemistiquio («antiguaQue»). Se inserta UN espacio; no se cambia ninguna letra.
_RE_ESP1 = re.compile(r"(?<=[a-záéíóúüñ])([,;:.?!])(?=[A-ZÁÉÍÓÚÑa-záéíóúüñ¿¡])")
_RE_ESP2 = re.compile(r"(?<=[a-záéíóúüñ]{2})(?=[A-ZÁÉÍÓÚÑ])")
_RE_PEGADA = re.compile(r"\w*[a-záéíóúüñ][A-ZÁÉÍÓÚÑ]\w*")


def _reparar_espacios(t):
    t, n1 = _RE_ESP1.subn(r"\1 ", t)
    t, n2 = _RE_ESP2.subn(" ", t)
    return t, n1 + n2


def _agrupar(partes):
    """Une tramos consecutivos del mismo libro y capitulo (p. ej. «Jn 3:16,18») en un grupo."""
    grupos = []
    for p in partes:
        g = grupos[-1] if grupos else None
        if (g and p["v1"] is not None and p["c1"] == p["c2"]
                and all(q["libro"] == p["libro"] and q["v1"] is not None and q["c1"] == q["c2"] == p["c1"] for q in g)):
            g.append(p)
        else:
            grupos.append([p])
    return grupos


def _norm_grupo(g):
    if len(g) == 1:
        return _norm_parte(g[0])
    p0 = g[0]
    tr = [f"{p['v1']}" if p["v1"] == p["v2"] else f"{p['v1']}-{p['v2']}" for p in g]
    return f"{LIBROS[p0['libro']][1]} {p0['c1']}:" + ",".join(tr)


def _extraer_parte(p, idx, txt):
    """Un tramo (un libro, un rango). Devuelve dict con items [(cap, v, texto, estado, impreso)],
    dudosos [(cap, v, texto, motivo)], faltan [(cap, v|None)], avisos, pags."""
    clave = LIBROS[p["libro"]][0]
    nombre, ncap = LIBROS[p["libro"]][2], LIBROS[p["libro"]][3]
    c1, c2 = p["c1"], p["c2"]
    r = {"items": [], "dudosos": [], "faltan": [], "avisos": [], "pags": []}
    if p.get("sub"):
        r["avisos"].append("se pidio una parte de versiculo (a/b): se entrega el versiculo completo")
    if not (1 <= c1 <= ncap) or not (1 <= c2 <= ncap):
        raise RefError(f"{nombre} tiene {ncap} capitulos; se pidio {c1}" + (f"-{c2}" if c1 != c2 else ""))
    for c in range(c1, c2 + 1):
        info = idx["libros"][clave]["capitulos"].get(str(c))
        vv = txt.get(clave, {}).get(str(c), {})
        if not info or not info.get("pags"):
            r["avisos"].append(f"{nombre} {c}: capitulo no extraido del PDF")
            r["faltan"].append((c, None))
            continue
        ult = info["ultimo_vv"]
        ini = p["v1"] if (c == c1 and p["v1"] is not None) else 1
        fin = p["v2"] if (c == c2 and p["v2"] is not None) else ult
        if fin > ult:
            r["avisos"].append(f"{nombre} {c} termina en el v.{ult} segun el PDF; se pidio hasta el {fin}")
        for n in range(ini, fin + 1):
            reg = vv.get(str(n))
            if reg is None:
                r["faltan"].append((c, n))
                continue
            if len(reg) > 3 and reg[3] == "d":  # numeracion/texto dudoso: se retiene, no se entrega como pasaje
                r["dudosos"].append((c, n, reg[0], reg[5] if len(reg) > 5 else "dudoso", reg[1]))
                r["faltan"].append((c, n))
                continue
            estado = reg[3] if len(reg) > 3 else None
            r["items"].append((c, n, reg[0], estado, reg[4] if len(reg) > 4 else None, reg[1]))
            r["pags"] += [reg[1], reg[2]]
    return r


def _empaquetar(g, partes_crudas, idx, abrev_en_clave=False, crudo=False):
    p0 = g[0]
    abrev, uno = LIBROS[p0["libro"]][1], LIBROS[p0["libro"]][3] == 1
    una_cap = all(p["c1"] == p["c2"] for p in g) and all(p["c1"] == p0["c1"] for p in g)
    items = [i for r in partes_crudas for i in r["items"]]
    dud = [i for r in partes_crudas for i in r["dudosos"]]
    faltan_raw = [i for r in partes_crudas for i in r["faltan"]]
    avisos = [a for r in partes_crudas for a in r["avisos"]]

    def clave(c, n):
        if abrev_en_clave:
            return f"{abrev} {n}" if uno else f"{abrev} {c}:{n}"
        return n if una_cap else f"{c}:{n}"

    ver = {}
    for c, n, t, est, imp, pag in items:
        ver[clave(c, n)] = (t, 0) if crudo else _reparar_espacios(t)
        if est == "r":
            avisos.append(f"{LIBROS[p0['libro']][2]} {c}:{n}: el PDF imprime «{imp}» donde la secuencia pide el v.{n} "
                          f"(PDFpag. {pag}); numeracion asignada por secuencia, los versiculos vecinos cuadran")
    texto = {k: v[0] for k, v in ver.items()}
    reparados_esp = sum(v[1] for v in ver.values())
    for t in texto.values():
        for m in _RE_PEGADA.finditer(t):
            w = m.group(0)
            if sum(ch.islower() for ch in w) >= 2:
                avisos.append(f"posible palabra pegada en el PDF: «{w}» (se cita tal cual)")
    dudosos = {clave(c, n): t for c, n, t, mot, pag in dud}
    for c, n, t, mot, pag in dud:
        avisos.append(f"{LIBROS[p0['libro']][2]} {c}:{n} NO SE ENTREGA: {mot}; leer a mano el PDF (PDFpag. {pag})")
    faltan = [clave(c, n) if n else (f"{abrev} {c}:*" if abrev_en_clave else f"{c}:*") for c, n in faltan_raw]
    pags = [x for r in partes_crudas for x in r["pags"]]
    pg = ""
    if pags:
        a, b = min(pags), max(pags)
        pg = f"{a}" if a == b else f"{a}-{b}"
    return {"ref_norm": _norm_grupo(g), "libro": LIBROS[p0["libro"]][2], "pdf_pag": pg,
            "versiculos": texto, "completo": not faltan, "faltan": faltan, "dudosos": dudosos,
            "avisos": list(dict.fromkeys(avisos)), "espacios_reparados": reparados_esp}



def passage(ref, crudo=False):
    """Extrae uno o varios pasajes LITERALES de RVR1960 (texto base: PDF Arco Iris, ver PDFpag.).

    Devuelve {ref_norm, libro, pdf_pag, versiculos{n: texto}, completo, faltan, dudosos, avisos,
    espacios_reparados[, error][, partes]}.
    - un solo capitulo: las claves de `versiculos` son enteros (n.o de versiculo);
    - rango entre capitulos («Ro 14:1-15:7»): claves «cap:v»;
    - varios libros o capitulos separados por «;»: claves «Libro cap:v» y `partes` con el detalle;
    - `completo` es False si falta algun versiculo, si el PDF termina antes de lo pedido o si el
      PDF trae ese versiculo con numeracion/texto dudoso (queda en `dudosos`, no en `versiculos`).
      Nunca se rellena;
    - referencia ilegible o fuera del canon: completo=False y `error` con el motivo (no lanza excepcion);
    - crudo=True devuelve el texto tal como sale del PDF; por defecto se inserta un espacio donde el
      PDF pega la puntuacion a la palabra siguiente («mismo.Yo» -> «mismo. Yo»), contado en
      `espacios_reparados`.
    """
    try:
        idx, txt = _cargar()
        partes = parsear_ref(ref)
        grupos = _agrupar(partes)
        crudas = [[_extraer_parte(p, idx, txt) for p in g] for g in grupos]
    except RefError as e:
        return {"ref_norm": str(ref).strip(), "libro": "", "pdf_pag": "", "versiculos": {},
                "completo": False, "faltan": [], "dudosos": {}, "avisos": [], "espacios_reparados": 0,
                "error": str(e)}
    if len(grupos) == 1:
        return _empaquetar(grupos[0], crudas[0], idx, crudo=crudo)
    res = [_empaquetar(g, c, idx, crudo=crudo) for g, c in zip(grupos, crudas)]
    comb = [_empaquetar(g, c, idx, abrev_en_clave=True, crudo=crudo) for g, c in zip(grupos, crudas)]
    ver, dud, faltan, avisos = {}, {}, [], []
    for r in comb:
        ver.update(r["versiculos"])
        dud.update(r["dudosos"])
        faltan += r["faltan"]
        avisos += r["avisos"]
    return {"ref_norm": "; ".join(r["ref_norm"] for r in res),
            "libro": "; ".join(dict.fromkeys(r["libro"] for r in res)),
            "pdf_pag": "; ".join(r["pdf_pag"] for r in res), "versiculos": ver, "dudosos": dud,
            "completo": all(r["completo"] for r in res), "faltan": faltan,
            "avisos": list(dict.fromkeys(avisos)), "espacios_reparados": sum(r["espacios_reparados"] for r in res),
            "partes": res}


def buscar(frase, libro=None):
    """Localiza una frase en el texto base (plegada: sin acentos ni mayusculas). Devuelve
    [{ref, libro, cap, vers, pdf_pag, texto}]. Para anclar citas sin depender de la memoria."""
    idx, txt = _cargar()
    q = _norm(_fold(frase))
    claves = [LIBROS[_libro_de(libro)][0]] if libro else [b[0] for b in LIBROS]
    hits = []
    for clave in claves:
        for c, vv in txt.get(clave, {}).items():
            for n, reg in vv.items():
                if q in _norm(_fold(reg[0])):
                    bi = POR_CLAVE[clave]
                    pg = reg[1] if reg[1] == reg[2] else f"{reg[1]}-{reg[2]}"
                    hits.append({"ref": f"{LIBROS[bi][1]} {c}:{n}", "libro": LIBROS[bi][2], "cap": int(c),
                                 "vers": int(n), "pdf_pag": str(pg), "texto": reg[0],
                                 "dudoso": len(reg) > 3 and reg[3] == "d"})
    return hits


# ---------------------------------------------------------------- CLI

def _md(res):
    out = []
    for r in res:
        out.append(f"### {r['ref_norm']} (RVR1960, PDFpag. {r['pdf_pag']}) {'' if r['completo'] else '[INCOMPLETO]'}".rstrip())
        if r.get("error"):
            out.append(f"ERROR: {r['error']}")
        for k, v in r["versiculos"].items():
            out.append(f"**{k}** {v}  ")
        if r["faltan"]:
            out.append(f"FALTAN: {r['faltan']}")
        for k, v in r.get("dudosos", {}).items():
            out.append(f"DUDOSO (no entregado como pasaje) {k}: {v}")
        for a in r.get("avisos", []):
            out.append(f"AVISO: {a}")
        out.append("")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Pasajes literales de RVR1960 (PDF Arco Iris).")
    ap.add_argument("refs", nargs="*", help="p. ej. «Gá 6:1-10» «Ro 14:1-15:7» «Hch 11:19-26; Hch 15:36-41»")
    ap.add_argument("--json", help="escribe el resultado en este .json")
    ap.add_argument("--md", help="escribe el resultado en este .md")
    ap.add_argument("--reindex", action="store_true", help="regenera el indice desde el PDF")
    ap.add_argument("--crudo", action="store_true", help="texto tal como sale del PDF (sin reparar espacios)")
    ap.add_argument("--buscar", help="busca una frase en el texto base")
    ap.add_argument("--libro", help="acota --buscar a un libro")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if a.reindex:
        meta = construir_indice()
        print(f"indice regenerado: {meta['capitulos']} capitulos, {meta['versiculos']} versiculos, "
              f"{len(meta['avisos_globales'])} avisos globales")
        _CACHE.clear()
    if a.buscar:
        for h in buscar(a.buscar, a.libro):
            print(f"{h['ref']} (PDFpag. {h['pdf_pag']}){' [DUDOSO]' if h['dudoso'] else ''}: {h['texto']}")
    res = [passage(r, crudo=a.crudo) for r in a.refs]
    for r in res:
        print(f"== {r['ref_norm']} | {r['libro']} | PDFpag. {r['pdf_pag']} | completo={r['completo']}")
        for k, v in r["versiculos"].items():
            print(f"{k}. {v}")
        if r["faltan"]:
            print(f"!! FALTAN: {r['faltan']}")
        for k, v in r.get("dudosos", {}).items():
            print(f"!! DUDOSO (no entregado como pasaje) {k}: {v}")
        if r.get("error"):
            print(f"!! ERROR: {r['error']}")
        for av in r.get("avisos", []):
            print(f"!! AVISO: {av}")
    if a.json:
        Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.md:
        Path(a.md).write_text(_md(res), encoding="utf-8")
    if res:
        return 0 if all(r["completo"] for r in res) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
