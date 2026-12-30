#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_f1_rvr_validar.py - validacion de _f1_rvr.py contra pasajes YA VERIFICADOS de runs anteriores.

1) Reproduce cada pasaje distinto que hay en los JSON de otros runs (versiculo a versiculo, EXACTO
   tras normalizar espacios) y reporta coincidencias y cada fallo.
2) Comprueba que los 12 pasajes del encargo salen COMPLETOS (todos los versiculos del rango, sin
   huecos, sin texto vacio, sin restos de encabezado o de nota).
3) Pruebas de estructura (66 libros, 1.189 capitulos) y de rechazo (referencias absurdas deben
   fallar con completo=False, nunca rellenar).
Salida: stdout (resumen) y _f1_rvr_validacion.md (detalle). Codigo de salida 0 si todo pasa.
Uso: PYTHONIOENCODING=utf-8 python _f1_rvr_validar.py
"""
import json
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import _f1_rvr as R  # noqa: E402

RUNS = AQUI.parent
FUENTES = [  # (archivo relativo a runs/, formato)
    ("amar-a-los-enemigos-mateo-5-43-48/_f2_pericopas_rvr1960.json", "std"),
    ("deuteronomio-30-15-20-exegesis-y-contexto-historico/_f2_pericopas_rvr1960.json", "std"),
    ("el-concepto-de-colaboradores-en-la-biblia/_f2_pericopas_rvr1960.json", "std"),
    ("el-noviazgo-biblico-origen-y-costumbres/_f2_pericopas_rvr1960.json", "std"),
    ("juan-1-1-la-palabra-era-un-dios-tj/_f2_pericopas_rvr1960.json", "std"),
    ("la-biblia-acerca-de-los-esposos/output/_pericopas_rvr1960.json", "std"),
    ("el-ministerio-del-profeta-efesios-4-11/estudio/PASAJES_RVR1960.json", "eph"),
    ("el-ministerio-pastoral-efesios-4-11/estudio/PASAJES_RVR1960.json", "eph"),
]
REQUERIDOS = ["Gá 6:1-10", "Hch 11:19-26", "Hch 15:36-41", "Ro 15:1-7", "1 Ts 2:7-12", "1 Co 12:12-27",
              "Lc 15:1-7", "Rt 2:10-16", "Sal 142:1-7", "Ez 34:1-16", "Heb 10:19-25", "Ef 2:19-22"]
ESPERADOS = {"Gá 6:1-10": 10, "Hch 11:19-26": 8, "Hch 15:36-41": 6, "Ro 15:1-7": 7, "1 Ts 2:7-12": 6,
             "1 Co 12:12-27": 16, "Lc 15:1-7": 7, "Rt 2:10-16": 7, "Sal 142:1-7": 7, "Ez 34:1-16": 16,
             "Heb 10:19-25": 7, "Ef 2:19-22": 4}  # aritmetica del rango pedido, no memoria de contenido


def ws(s):
    return re.sub(r"\s+", " ", s).strip()


def cargar_historicos():
    """-> lista de (fuente, clave, ref, {v: texto}, pdf_pag)."""
    out, ausentes = [], []
    for rel, fmt in FUENTES:
        f = RUNS / rel
        if not f.exists():
            ausentes.append(rel)
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        for clave, r in d.items():
            if fmt == "std":
                out.append((rel.split("/")[0], clave, r["ref"], r["versiculos"], str(r.get("pdf_pag", ""))))
            else:
                out.append((rel.split("/")[0], clave, r["etiqueta"], r["versos"], str(r.get("pag", ""))))
    return out, ausentes


_DOC = {}


def _pdf():
    if "d" not in _DOC:
        import fitz
        _DOC["d"] = fitz.open(R.BIBLIA)
    return _DOC["d"]


def _plegar(t):
    return ws(R._fold(t))


def tinta_de(cola, pdf_pag):
    """Colores de los spans del PDF que contienen el inicio de `cola` (en las paginas del pasaje +-1)."""
    nums = [int(x) for x in re.findall(r"\d+", pdf_pag)]
    if not nums:
        return set()
    doc = _pdf()
    clave = _plegar(cola)[:22]
    cols = set()
    for pno in range(max(1, min(nums) - 1), min(len(doc), max(nums) + 1) + 1):
        for b in doc[pno - 1].get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                for sp in ln["spans"]:
                    if clave and clave in _plegar(sp["text"]):
                        cols.add(sp["color"])
    return cols


def explicar(viejo, nuevo, pdf_pag):
    """Si el texto viejo es el nuevo con un titulo de seccion pegado (tinta blanca) o un recorte del
    nuevo (cola en tinta de cuerpo), devuelve la razon; si no, None (fallo real)."""
    if viejo.startswith(nuevo):
        cola = viejo[len(nuevo):].strip()
        cols = tinta_de(cola, pdf_pag)
        if cols and cols <= {R.BLANCO}:
            return f"el viejo arrastra un titulo de seccion en tinta blanca: «{cola}»"
    elif nuevo.startswith(viejo):
        cola = nuevo[len(viejo):].strip()
        cols = tinta_de(cola, pdf_pag)
        if cols and R.BLANCO not in cols:
            return f"el viejo trunco el versiculo; la cola esta en tinta de cuerpo: «{cola}»"
    return None


def cotejo_independiente(P):
    """Compara TODO el texto contra _f1_indice_rvr1960.json, indice que otro agente de F1 construyo con
    una implementacion distinta sobre el mismo PDF (si existe). Devuelve (pruebas_ok, pruebas)."""
    ruta = AQUI / "_f1_indice_rvr1960.json"
    P("## 4. Cotejo con un indice independiente (otro agente de F1, otra implementacion, mismo PDF)\n")
    try:
        d = json.loads(ruta.read_text(encoding="utf-8"))
        sib = {(bi, c, v): (t, p1, p2) for bi, c, v, p1, p2, t in d["versiculos"]}
    except Exception as e:  # el archivo puede faltar o estar escribiendose en este momento
        P(f"No disponible ({type(e).__name__}); se omite.\n")
        return 0, 0
    idx, txt = R._cargar()
    mio = {}
    for clave, caps in txt.items():
        for c, vv in caps.items():
            for v, r in vv.items():
                mio[(R.POR_CLAVE[clave], int(c), int(v))] = r

    def sin_esp(t):
        return re.sub(r"\s+", "", t)
    comunes = [k for k in sib if k in mio]
    iguales = sum(1 for k in comunes if sin_esp(sib[k][0]) == sin_esp(mio[k][0]))
    cats = {"mio_dudoso": [], "hermano_fusiona_o_rotula": [], "sin_explicar": []}
    for k in comunes:
        a, b = sin_esp(sib[k][0]), sin_esp(mio[k][0])
        if a == b:
            continue
        if len(mio[k]) > 3 and mio[k][3] == "d":
            cats["mio_dudoso"].append(k)
        elif b in a:
            cats["hermano_fusiona_o_rotula"].append(k)
        else:
            cats["sin_explicar"].append(k)
    solo_h = [k for k in sib if k not in mio]
    solo_m = [k for k in mio if k not in sib]

    def nom(k):
        return f"{R.LIBROS[k[0]][1]} {k[1]}:{k[2]}"
    P(f"- Versiculos: _f1_rvr {len(mio)}; indice independiente {len(sib)}; comunes {len(comunes)}; "
      f"texto identico (ignorando espacios): **{iguales}**.")
    P(f"- Diferencias: {len(comunes) - iguales}. En _f1_rvr marcados DUDOSOS (no se entregan): {len(cats['mio_dudoso'])}; "
      f"el indice independiente contiene al mio (fusiona un versiculo vecino mal numerado en el PDF o antepone la "
      f"rotulacion de estrofa del Sal 119, p. ej. «Alef.», que en el PDF va en tinta blanca): {len(cats['hermano_fusiona_o_rotula'])}; "
      f"**sin explicar: {len(cats['sin_explicar'])}**.")
    P(f"- Solo en el independiente: {len(solo_h)} ({', '.join(nom(k) for k in solo_h[:8])}); solo en _f1_rvr: {len(solo_m)} "
      f"(versiculos que el otro indice absorbe en el vecino o numera con la errata impresa).")
    P("- Revision manual contra el PDF (ejecucion del 2026-10-06, 47 diferencias, tres familias): _f1_rvr separa los versiculos con numeracion "
      "impresa errata (Jos 10:13, Mr 7:37, Hch 13:49...), reconoce el marcador pegado «6Para» (Job 10:6) y excluye "
      "los rotulos en tinta blanca; el independiente acepta solo el numero impreso esperado.\n")
    if cats["sin_explicar"]:
        for k in cats["sin_explicar"][:20]:
            P(f"  - SIN EXPLICAR {nom(k)}: indep={sib[k][0][:80]!r} / mio={mio[k][0][:80]!r}")
        P("")
    ok = 1 if not cats["sin_explicar"] else 0
    P(f"Prueba: ninguna diferencia sin explicar -> {'OK' if ok else '**FALLA**'}.\n")
    return ok, 1


def main():
    L = []
    P = L.append
    hist, ausentes = cargar_historicos()
    P("# Validacion de _f1_rvr.py\n")
    P(f"Generada con `_f1_rvr_validar.py`. Fuentes historicas leidas: {len(FUENTES) - len(ausentes)} de {len(FUENTES)}"
      + (f" (ausentes: {ausentes})" if ausentes else "") + f"; entradas totales: {len(hist)}.\n")

    # ------------------------------------------------------------ 1. contra pasajes verificados
    # Se compara CADA entrada (incluidas las repetidas entre runs); un pasaje distinto solo cuenta
    # como coincidente si todas sus entradas coinciden.
    distintos = {}   # (ref normalizada, versiculos) -> [(fuente, clave, ref, malos, explicadas)]
    detalle_fallos, detalle_expl, pags_difieren = [], [], []
    for fuente, clave, ref, vv_old, pg_old in hist:
        nuevo = R.passage(ref)
        if nuevo.get("error"):
            detalle_fallos.append(f"- [{fuente}:{clave}] {ref}: NO SE PUDO PARSEAR: {nuevo['error']}")
            distintos.setdefault((ref, ()), []).append((fuente, clave, ref, ["parseo"], []))
            continue
        malos, expl = [], []
        for k, t_old in vv_old.items():
            t_new = nuevo["versiculos"].get(int(k))
            if t_new is None:
                malos.append((k, "AUSENTE en la salida nueva", t_old, ""))
            elif ws(t_new) != ws(t_old):
                razon = explicar(ws(t_old), ws(t_new), nuevo["pdf_pag"])
                (expl if razon else malos).append((k, razon or "DIFIERE", t_old, t_new))
        kd = (nuevo["ref_norm"], tuple(sorted(int(k) for k in vv_old)))
        distintos.setdefault(kd, []).append((fuente, clave, ref, malos, expl))
        if malos:
            detalle_fallos.append(f"- [{fuente}:{clave}] {ref} ({nuevo['ref_norm']}): {len(malos)} versiculo(s) distinto(s)")
            for k, motivo, a_, b_ in malos:
                detalle_fallos.append(f"    v.{k} {motivo}\n      viejo: {a_!r}\n      nuevo: {b_!r}")
        for k, razon, a_, b_ in expl:
            detalle_expl.append(f"- [{fuente}:{clave}] {ref} v.{k}: {razon}\n    viejo: {a_!r}\n    nuevo: {b_!r}")
        if not malos and not expl and pg_old and pg_old != nuevo["pdf_pag"]:
            pags_difieren.append(f"{ref}: viejo PDFpag. {pg_old} / nuevo {nuevo['pdf_pag']}")
    vistos = {kd: (ents[0][0], ents[0][1], ents[0][2], not any(e[3] for e in ents), len(kd[1]),
                   any(e[4] for e in ents))
              for kd, ents in distintos.items()}
    n_dist = len(vistos)
    ok_hist = sum(1 for v in vistos.values() if v[3])            # sin fallos reales (exactos o explicados)
    n_expl = sum(1 for v in vistos.values() if v[3] and v[5])    # coinciden salvo diferencias explicadas
    n_exac = ok_hist - n_expl
    nv = sum(v[4] for v in vistos.values())
    libros_cubiertos = sorted({R.LIBROS[R.parsear_ref(v[2])[0]["libro"]][1] for v in vistos.values() if v[4]})
    P("## 1. Pasajes verificados de runs anteriores\n")
    P(f"- Pasajes DISTINTOS comparados: **{n_dist}** ({nv} versiculos) de {len(hist)} entradas en {len(FUENTES)} archivos de {len(FUENTES)} runs.")
    P(f"- Coinciden EXACTOS (versiculo a versiculo tras normalizar espacios): **{n_exac}**.")
    P(f"- Coinciden salvo una diferencia EXPLICADA por un defecto del extractor antiguo, comprobada contra la tinta del PDF: **{n_expl}**.")
    P(f"- FALLOS reales de _f1_rvr.py: **{n_dist - ok_hist}**.")
    P(f"- Libros cubiertos ({len(libros_cubiertos)}): {', '.join(libros_cubiertos)}.\n")
    if detalle_fallos:
        P("### Fallos\n")
        L.extend(detalle_fallos)
        P("")
    else:
        P("Sin fallos reales.\n")
    if detalle_expl:
        P("### Diferencias explicadas (el texto NUEVO es el correcto; el viejo esta defectuoso)\n")
        L.extend(detalle_expl)
        P("")
    if pags_difieren:
        P("### Paginas distintas (informativo: los runs previos citan la pagina del ancla; aqui es el rango real del texto)\n")
        for x in pags_difieren[:15]:
            P(f"- {x}")
        if len(pags_difieren) > 15:
            P(f"- ... y {len(pags_difieren) - 15} mas")
        P("")

    # ------------------------------------------------------------ 2. los 12 pasajes del encargo
    P("## 2. Pasajes del encargo (deben salir completos)\n")
    P("| Referencia | Versiculos | Esperados | PDFpag. | completo | faltan |")
    P("|---|---|---|---|---|---|")
    ok_req = 0
    for ref in REQUERIDOS:
        r = R.passage(ref)
        n = len(r["versiculos"])
        vv = r["versiculos"]
        claves = sorted(vv)
        contiguo = claves == list(range(claves[0], claves[0] + n)) if n else False
        vacios = [k for k, t in vv.items() if len(t) < 5]
        sucio = [k for k, t in vv.items() if re.search(r"\bCap\s+\d+\b|[A-Z]{6,}", t)]
        bien = r["completo"] and n == ESPERADOS[ref] and contiguo and not vacios and not sucio and not r["faltan"]
        ok_req += bien
        P(f"| {ref} | {n} | {ESPERADOS[ref]} | {r['pdf_pag']} | {r['completo']} | {r['faltan'] or '-'} |"
          + ("" if bien else f" **FALLA** vacios={vacios} sucio={sucio} contiguo={contiguo}"))
    P(f"\nCompletos y limpios: **{ok_req} de {len(REQUERIDOS)}**.\n")

    # ------------------------------------------------------------ 3. estructura y rechazos
    P("## 3. Estructura del indice y rechazos\n")
    idx, txt = R._cargar()
    meta = idx["meta"]
    ncap_ok = all(
        sum(1 for c in b["capitulos"].values() if c.get("pags")) == b["n_cap"] for b in idx["libros"].values())
    pruebas = [
        ("66 libros en el indice", len(idx["libros"]) == 66),
        (f"1.189 capitulos extraidos ({meta['capitulos']})", meta["capitulos"] == 1189 and ncap_ok),
        (f"avisos globales de secuencia solo los esperados ({len(meta['avisos_globales'])})",
         all(("errata del PDF" in a or "sin encabezado" in a or "dice cap." in a) for a in meta["avisos_globales"])),
    ]
    rechazos = [
        ("Gá 7:1", "capitulo inexistente"), ("Gá 6:1-30", "versiculos mas alla del final"),
        ("Hch 99:1", "capitulo inexistente"), ("Foo 3:16", "libro desconocido"),
        ("Jn 3:", "referencia mal formada"), ("Jn 3:16-2", "rango invertido"),
        ("Dt 32:46-52", "versiculos con numeracion dudosa en el PDF (no se rellena)"),
        ("2 Co 9:13-15", "versiculos con numeracion dudosa en el PDF (no se rellena)"),
    ]
    for ref, que in rechazos:
        r = R.passage(ref)
        pruebas.append((f"{ref!r} debe fallar claro ({que}): completo={r['completo']}, "
                        f"error={'si' if r.get('error') else 'no'}, faltan={len(r['faltan'])}", not r["completo"]))
    # variantes de escritura de una misma referencia deben dar el mismo texto
    base = R.passage("Ro 14:1-15:7")
    for v in ["Ro 14:1—15:7", "Romanos 14:1-15:7", "romanos 14:1–15:7", "Ro 14.1-15.7"]:
        r = R.passage(v)
        pruebas.append((f"variante {v!r} == «Ro 14:1-15:7»", r["versiculos"] == base["versiculos"] and r["completo"]))
    for v, ref in [("Génesis 1:1", "Gn 1:1"), ("Éx 20:1", "Ex 20:1"), ("San Juan 3:16", "Jn 3:16"),
                   ("1 Corintios 13:4", "1 Co 13:4"), ("I Co 13:4", "1 Co 13:4"), ("Filemón 4-6", "Flm 4-6"),
                   ("Cantares 2:1", "Cnt 2:1"), ("Apocalipsis 22:21", "Ap 22:21"), ("Hechos 2:1", "Hch 2:1")]:
        pruebas.append((f"variante {v!r} == {ref!r}", R.passage(v)["versiculos"] == R.passage(ref)["versiculos"]
                        and bool(R.passage(v)["versiculos"])))
    multi = R.passage("Gá 6:1-2; Hch 11:19-20")
    pruebas.append(("lista con «;» (dos libros) completa y con claves «Libro cap:v»",
                    multi["completo"] and list(multi["versiculos"]) == ["Gá 6:1", "Gá 6:2", "Hch 11:19", "Hch 11:20"]))
    com = R.passage("Jn 3:16,18")
    pruebas.append(("lista con coma en un capitulo (Jn 3:16,18)", list(com["versiculos"]) == [16, 18] and com["completo"]))
    pruebas.append(("capitulo entero «Gá 6» da 18 versiculos", len(R.passage("Gá 6")["versiculos"]) == 18))
    # abreviaturas oficiales y nombres completos (con y sin acentos) de los 66 libros
    mal_ab = [b[1] for b in R.LIBROS if R.parsear_ref(f"{b[1]} 1:1")[0]["libro"] != R.POR_CLAVE[b[0]]]
    mal_nom = [b[2] for b in R.LIBROS
               if R.parsear_ref(f"{b[2]} 1:1")[0]["libro"] != R.POR_CLAVE[b[0]]
               or R.parsear_ref(f"{R._fold(b[2])} 1:1")[0]["libro"] != R.POR_CLAVE[b[0]]]
    pruebas.append((f"66 abreviaturas oficiales resuelven al libro correcto (fallan: {mal_ab or 'ninguna'})", not mal_ab))
    pruebas.append((f"66 nombres completos, con y sin acentos, resuelven (fallan: {mal_nom or 'ninguno'})", not mal_nom))
    extra = {"Gal 6:1": "ga", "Ex 20:1": "ex", "Éx 20:1": "ex", "1 S 3:1": "1s", "2 R 2:1": "2r", "1 Cr 1:1": "1cr",
             "Mr 1:1": "mr", "Hch 1:1": "hch", "Stg 1:1": "stg", "3 Jn 1": "3jn", "Cantar de los Cantares 1:1": "cnt",
             "Hechos de los Apóstoles 1:1": "hch", "Eclesiastés 1:1": "ec", "San Marcos 1:1": "mr"}
    mal_ex = [k for k, v in extra.items() if R.parsear_ref(k)[0]["libro"] != R.POR_CLAVE[v]]
    pruebas.append((f"variantes de libro del encargo (Ex/Éx, Gá/Gal, 1 S, 2 R, Hch, Mr...) (fallan: {mal_ex or 'ninguna'})", not mal_ex))
    # texto: reparacion tipografica, guion de fin de linea, continuacion de libro, subversiculo
    lv = R.passage("Lv 19:18")
    lvc = R.passage("Lv 19:18", crudo=True)
    pruebas.append(("«mismo.Yo» del PDF se entrega «mismo. Yo» y crudo=True lo conserva",
                    "mismo. Yo Jehová." in lv["versiculos"][18] and "mismo.Yo" in lvc["versiculos"][18]
                    and lv["espacios_reparados"] == 1))
    pruebas.append(("nombre compuesto partido en fin de linea: «Quiriat-jearim» (1 S 6:21)",
                    "Quiriat-jearim" in R.passage("1 S 6:21")["versiculos"][21]))
    c1 = R.passage("Mt 5:3; 6:9")
    pruebas.append(("tramo sin libro («Mt 5:3; 6:9») continua Mateo", c1["completo"] and list(c1["versiculos"]) == ["Mt 5:3", "Mt 6:9"]))
    sv = R.passage("Jn 3:16a")
    pruebas.append(("subversiculo «Jn 3:16a» entrega el versiculo entero y avisa",
                    sv["completo"] and any("parte de versiculo" in a for a in sv["avisos"])))
    # erratas de numeracion del PDF
    jos = R.passage("Jos 10:12-14")
    pruebas.append(("Jos 10:13 (PDF imprime 14): completo, reparado por secuencia y avisado",
                    jos["completo"] and len(jos["versiculos"]) == 3 and any("imprime «14»" in a for a in jos["avisos"])
                    and jos["versiculos"][13].startswith("Y el sol se detuvo")))
    d33 = R.passage("Dt 33:19-22")
    pruebas.append(("Dt 33:20 (texto duplicado del v.22 en el PDF): no se entrega, queda en `dudosos`",
                    not d33["completo"] and 20 in d33["dudosos"] and 20 not in d33["versiculos"] and 22 in d33["versiculos"]))
    jb = R.passage("Job 31:13-15")
    pruebas.append(("Job 31:14 (cifras dentro del texto): no se entrega, queda en `dudosos`",
                    not jb["completo"] and 14 in jb["dudosos"] and 13 in jb["versiculos"] and 15 in jb["versiculos"]))
    pruebas.append(("capitulo sin encabezado en el PDF: Éx 32:1 y Lv 7:1 y 1 S 7:1 salen completos",
                    all(R.passage(x)["completo"] and R.passage(x)["versiculos"] for x in ("Éx 32:1", "Lv 7:1", "1 S 7:1"))))
    pruebas.append(("estructura: 31.106 versiculos, 11 reparados, 29 dudosos (acotado)",
                    meta["versiculos"] == 31106 and meta["versiculos_reparados"] == 11 and meta["versiculos_dudosos"] == 29))
    P("| Prueba | Resultado |\n|---|---|")
    ok_est = 0
    for desc, ok in pruebas:
        ok_est += bool(ok)
        P(f"| {desc} | {'OK' if ok else '**FALLA**'} |")
    P(f"\nPruebas de estructura/rechazo: **{ok_est} de {len(pruebas)}**.\n")

    # ------------------------------------------------------------ 4. cotejo con un indice independiente
    ok_sib, n_sib = cotejo_independiente(P)
    total = n_dist + len(REQUERIDOS) + len(pruebas) + n_sib
    pasadas = ok_hist + ok_req + ok_est + ok_sib
    P(f"## Resumen\n\n**{pasadas} de {total}** pruebas pasadas "
      f"({ok_hist}/{n_dist} historicos, {ok_req}/{len(REQUERIDOS)} del encargo, {ok_est}/{len(pruebas)} estructura/rechazo, "
      f"{ok_sib}/{n_sib} cotejo independiente).\n")
    (AQUI / "_f1_rvr_validacion.md").write_text("\n".join(L), encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(L))
    return 0 if pasadas == total else 1


if __name__ == "__main__":
    sys.exit(main())
