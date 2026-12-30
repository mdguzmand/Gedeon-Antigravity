#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generador PDF Editorial para el pipeline `evaluacion-sermon` — GEDEON 1.0
Soporta los dos pasos interactivos del pipeline:
  - Paso 1 (`--modo evaluacion`): Informe de Evaluación Integral del Sermón
    (Ficha de clasificación del tipo de sermón, Tabla de Calificaciones por las 8
    secciones y Nota Final General, evaluación detallada bajo el Principio de
    Contextualización Justa, citas APA 7 y Referencias Bibliográficas).
  - Paso 2 (`--modo sermon-corregido`): El Sermón Corregido y Enriquecido
    en formato editorial atractivo similar a `data-to-report`.

Uso:
  python tools/generar_pdf_evaluacion_sermon.py --md <archivo.md> --out <archivo.pdf> \
      --modo evaluacion --pasaje "Juan 21:15-17" --tipo-sermon "Expositivo-Pastoral" \
      --nota-final "6.3 / 7.0 (90%)"
"""

import argparse
import os
import re
import subprocess
from datetime import datetime
import markdown

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def md_to_editorial_html(
    md_text: str,
    modo: str = "evaluacion",
    pasaje: str = "Perícopa en Estudio",
    titulo_doc: str = "",
    subtitulo_doc: str = "",
    tipo_sermon: str = "Expositivo / Pastoral",
    estado_sermon: str = "Finalizado",
    nota_final: str = "",
    fecha: str = "",
) -> str:
    # Limpiar posibles tags residuales de working doc si quedaran
    md_text = re.sub(r"\[INT:\s*([^|\]]+?)\s*\|\s*datos:[^\]]+\]", r"\1", md_text)
    md_text = re.sub(
        r"\[(?:TXT|MOR|LEX|XREF|COM|DOC|WEB|OFI|ILUSTRACION):[^\]]+\]", "", md_text
    )

    lines = md_text.splitlines()
    title = titulo_doc or (
        "Evaluación Integral de Sermón"
        if modo == "evaluacion"
        else "Sermón Corregido y Enriquecido"
    )
    subtitle = subtitulo_doc or (
        "Auditoría Exegética, Histórica, Lingüística, Doctrinal, Neumatológica y Homilética bajo Contextualización Justa"
        if modo == "evaluacion"
        else "Reconstrucción Homilética y Exegética Anclada al Núcleo Sellado (Paso 2)"
    )

    body_lines = []
    skip_meta = True
    for line in lines:
        if skip_meta:
            if line.startswith("# "):
                if not titulo_doc:
                    title = line[2:].strip()
                continue
            if line.startswith("## ") and not subtitulo_doc and len(body_lines) == 0:
                subtitle = line[3:].strip()
                continue
            if line.strip().startswith("**") and any(
                k in line
                for k in (
                    "Pasaje",
                    "Texto",
                    "Fecha",
                    "Pipeline",
                    "Autor",
                    "Línea",
                    "Tipo de sermón",
                    "Nota",
                )
            ):
                continue
            if line.strip() == "---":
                skip_meta = False
                continue
        body_lines.append(line)

    if not body_lines:
        body_lines = lines

    clean_md = "\n".join(body_lines)
    html_body = markdown.markdown(
        clean_md,
        extensions=["tables", "fenced_code", "sane_lists", "smarty"],
    )

    # Envolver sección de Referencias Bibliográficas con sangría francesa APA 7
    html_body = re.sub(
        r"(<h2>[^<]*(?:Referencias Bibliogr[áa]ficas|Bibliograf[íi]a)[^<]*</h2>)",
        r'<div class="apa-references">\1',
        html_body,
        flags=re.IGNORECASE,
    )
    if '<div class="apa-references">' in html_body:
        html_body += "</div>"

    fecha_str = fecha or datetime.now().strftime("%d de %B de %Y")
    linea_estudio = (
        "Evaluación Integral de Sermón (evaluacion-sermon · Paso 1)"
        if modo == "evaluacion"
        else "Sermón Corregido y Enriquecido (evaluacion-sermon · Paso 2)"
    )
    badge_super = (
        "EVALUACIÓN INTEGRAL DE SERMÓN · PASO 1"
        if modo == "evaluacion"
        else "SERMÓN CORREGIDO Y ENRIQUECIDO · PASO 2"
    )

    score_banner_html = ""
    if modo == "evaluacion" and nota_final:
        score_banner_html = f"""
        <div class="cover-score-card">
            <div class="csc-item">
                <span class="csc-label">Tipo de Sermón Identificado</span>
                <span class="csc-value">{tipo_sermon} ({estado_sermon})</span>
            </div>
            <div class="csc-divider"></div>
            <div class="csc-item">
                <span class="csc-label">Calificación Final General</span>
                <span class="csc-grade">{nota_final}</span>
            </div>
        </div>
        """
    elif modo == "sermon-corregido":
        score_banner_html = f"""
        <div class="cover-score-card">
            <div class="csc-item">
                <span class="csc-label">Género Homilético</span>
                <span class="csc-value">{tipo_sermon}</span>
            </div>
            <div class="csc-divider"></div>
            <div class="csc-item">
                <span class="csc-label">Estatus Exegético</span>
                <span class="csc-grade">Anclado al Núcleo Sellado · HC2</span>
            </div>
        </div>
        """

    html_template = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@500;600;700&family=Cormorant+Garamond:ital,wght@0,400;0,600;0,700;1,400;1,600&family=Source+Serif+4:ital,opsz,wght@0,8..60,300;0,8..60,400;0,8..60,600;0,8..60,700;1,8..60,400&family=Inter:wght@400;500;600;700&display=swap');

@page {{
    size: letter;
    margin: 22mm 20mm 22mm 20mm;
}}

@page :first {{
    margin: 0mm;
}}

* {{
    box-sizing: border-box;
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
}}

body {{
    font-family: 'Source Serif 4', Georgia, serif;
    font-size: 10.6pt;
    line-height: 1.62;
    color: #1f242d;
    margin: 0;
    padding: 0;
    background: #ffffff;
}}

/* ================= PORTADA CEREMONIAL ================= */
.cover-page {{
    width: 215.9mm;
    height: 279.4mm;
    padding: 20mm 22mm 20mm 22mm;
    background: linear-gradient(160deg, #0d1627 0%, #16243d 55%, #1e1633 100%);
    color: #f8f5ec;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    page-break-after: always;
    position: relative;
    overflow: hidden;
}}

.cover-border-outer {{
    position: absolute;
    top: 11mm; left: 11mm; right: 11mm; bottom: 11mm;
    border: 1.5px solid rgba(201, 162, 83, 0.58);
    pointer-events: none;
}}

.cover-border-inner {{
    position: absolute;
    top: 13.5mm; left: 13.5mm; right: 13.5mm; bottom: 13.5mm;
    border: 0.6px solid rgba(201, 162, 83, 0.28);
    pointer-events: none;
}}

.cover-top {{
    text-align: center;
    padding-top: 6mm;
    z-index: 2;
}}

.cover-institution {{
    font-family: 'Cinzel', serif;
    font-size: 10.5pt;
    letter-spacing: 3.5px;
    color: #d8b56c;
    text-transform: uppercase;
    margin-bottom: 4px;
    font-weight: 600;
}}

.cover-rule {{
    width: 85mm;
    height: 1.5px;
    background: linear-gradient(90deg, transparent, #c9a253, transparent);
    margin: 10px auto;
}}

.cover-center {{
    text-align: center;
    padding: 0 8mm;
    z-index: 2;
}}

.cover-badge {{
    display: inline-block;
    font-family: 'Inter', sans-serif;
    font-size: 8pt;
    font-weight: 600;
    letter-spacing: 2.2px;
    text-transform: uppercase;
    color: #e6c883;
    background: rgba(201, 162, 83, 0.14);
    border: 1px solid rgba(201, 162, 83, 0.45);
    padding: 5px 16px;
    border-radius: 20px;
    margin-bottom: 16px;
}}

.cover-title {{
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 26pt;
    font-weight: 700;
    line-height: 1.16;
    color: #ffffff;
    margin: 0 0 12px 0;
}}

.cover-subtitle {{
    font-family: 'Source Serif 4', Georgia, serif;
    font-size: 11.2pt;
    font-weight: 300;
    line-height: 1.48;
    color: #d7deeb;
    max-width: 150mm;
    margin: 0 auto 18px auto;
}}

.cover-score-card {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 18px;
    max-width: 145mm;
    margin: 0 auto;
    padding: 10px 18px;
    background: rgba(12, 20, 35, 0.72);
    border: 1px solid rgba(201, 162, 83, 0.5);
    border-radius: 8px;
}}

.csc-item {{
    display: flex;
    flex-direction: column;
    text-align: center;
}}

.csc-label {{
    font-family: 'Inter', sans-serif;
    font-size: 7.2pt;
    text-transform: uppercase;
    letter-spacing: 1.4px;
    color: #b5c0d4;
    margin-bottom: 3px;
}}

.csc-value {{
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 13pt;
    font-weight: 700;
    color: #f4efe4;
}}

.csc-grade {{
    font-family: 'Cinzel', serif;
    font-size: 13.5pt;
    font-weight: 700;
    color: #e7c579;
}}

.csc-divider {{
    width: 1px;
    height: 28px;
    background: rgba(201, 162, 83, 0.35);
}}

.cover-bottom {{
    z-index: 2;
    background: rgba(11, 19, 33, 0.76);
    border: 1px solid rgba(201, 162, 83, 0.38);
    border-radius: 6px;
    padding: 13px 18px;
    margin-bottom: 4mm;
}}

.meta-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 9px 22px;
    font-family: 'Inter', sans-serif;
    font-size: 8.4pt;
}}

.meta-item {{
    display: flex;
    flex-direction: column;
}}

.meta-label {{
    font-size: 6.8pt;
    text-transform: uppercase;
    letter-spacing: 1.3px;
    color: #c9a253;
    font-weight: 600;
    margin-bottom: 2px;
}}

.meta-value {{
    color: #f0f4f8;
    font-weight: 500;
}}

/* ================= CUERPO EDITORIAL ================= */
.content-wrapper {{
    padding: 0;
}}

h1, h2, h3, h4 {{
    font-family: 'Cormorant Garamond', Georgia, serif;
    color: #13223b;
    page-break-after: avoid;
    break-after: avoid;
}}

h2 {{
    font-size: 16pt;
    font-weight: 700;
    margin-top: 22px;
    margin-bottom: 9px;
    padding-bottom: 5px;
    border-bottom: 1.5px solid #c9a253;
    letter-spacing: 0.2px;
}}

h3 {{
    font-size: 12.8pt;
    font-weight: 700;
    color: #20375c;
    margin-top: 15px;
    margin-bottom: 6px;
}}

h4 {{
    font-family: 'Inter', sans-serif;
    font-size: 9.8pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #7c5c1a;
    margin-top: 12px;
    margin-bottom: 5px;
}}

p {{
    margin-top: 0;
    margin-bottom: 9px;
    text-align: justify;
    hyphens: auto;
}}

ul, ol {{
    margin-top: 4px;
    margin-bottom: 11px;
    padding-left: 20px;
}}

li {{
    margin-bottom: 4.5px;
    text-align: justify;
}}

li > strong:first-child {{
    color: #13223b;
}}

blockquote {{
    margin: 12px 0;
    padding: 11px 16px;
    background: #fcfaf4;
    border-left: 3.5px solid #c9a253;
    border-radius: 0 6px 6px 0;
    font-style: italic;
    color: #243044;
    page-break-inside: avoid;
}}

blockquote p:last-child {{
    margin-bottom: 0;
}}

table {{
    width: 100%;
    border-collapse: collapse;
    margin: 13px 0 16px 0;
    font-family: 'Inter', sans-serif;
    font-size: 8.6pt;
    line-height: 1.42;
    page-break-inside: auto;
}}

tr {{
    page-break-inside: avoid;
    break-inside: avoid;
}}

thead th {{
    background: #13223b;
    color: #f8f5ec;
    font-weight: 600;
    text-align: left;
    padding: 7px 9px;
    border: 1px solid #13223b;
    letter-spacing: 0.3px;
}}

tbody td {{
    padding: 6.5px 9px;
    border: 1px solid #d5dce6;
    vertical-align: top;
    color: #222934;
}}

tbody tr:nth-child(even) {{
    background: #f7f9fc;
}}

code {{
    font-family: 'Inter', sans-serif;
    font-size: 8.6pt;
    background: #f0f3f8;
    color: #1a2d4c;
    padding: 1px 5px;
    border-radius: 3px;
}}

hr {{
    border: none;
    height: 1px;
    background: linear-gradient(90deg, transparent, #c9a253, transparent);
    margin: 18px 0;
}}

/* Sangría francesa APA 7 para Referencias Bibliográficas */
.apa-references p {{
    padding-left: 1.27cm;
    text-indent: -1.27cm;
    margin-bottom: 7px;
    text-align: left;
    font-size: 9.5pt;
    line-height: 1.5;
}}
</style>
</head>
<body>

<div class="cover-page">
    <div class="cover-border-outer"></div>
    <div class="cover-border-inner"></div>

    <div class="cover-top">
        <div class="cover-institution">ENJAMBRE TEOLÓGICO GEDEON 1.0</div>
        <div class="cover-rule"></div>
    </div>

    <div class="cover-center">
        <div class="cover-badge">{badge_super}</div>
        <h1 class="cover-title">{title}</h1>
        <p class="cover-subtitle">{subtitle}</p>
        {score_banner_html}
    </div>

    <div class="cover-bottom">
        <div class="meta-grid">
            <div class="meta-item">
                <span class="meta-label">Autoría Colegiada</span>
                <span class="meta-value">Enjambre Teológico GEDEON 1.0 (18 Agentes)</span>
            </div>
            <div class="meta-item">
                <span class="meta-label">Arquitecto Gedeon</span>
                <span class="meta-value">Marcos Guzmán</span>
            </div>
            <div class="meta-item">
                <span class="meta-label">Línea de Estudio</span>
                <span class="meta-value">{linea_estudio}</span>
            </div>
            <div class="meta-item">
                <span class="meta-label">Texto Base</span>
                <span class="meta-value">{pasaje} (RVR1960 / Texto Original)</span>
            </div>
            <div class="meta-item">
                <span class="meta-label">Estado</span>
                <span class="meta-value">Núcleo Exegético Sellado (HC2) · Contextualización Justa</span>
            </div>
            <div class="meta-item">
                <span class="meta-label">Fecha</span>
                <span class="meta-value">{fecha_str}</span>
            </div>
        </div>
    </div>
</div>

<div class="content-wrapper">
{html_body}
</div>

</body>
</html>
"""
    return html_template


def find_browser_executable() -> str:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    raise FileNotFoundError("No se encontró Microsoft Edge ni Google Chrome para renderizar el PDF.")


def render_pdf(html_path: str, pdf_path: str) -> None:
    browser_exe = find_browser_executable()
    file_url = "file:///" + os.path.abspath(html_path).replace("\\", "/")
    cmd = [
        browser_exe,
        "--headless",
        "--disable-gpu",
        "--run-all-compositor-stages-before-draw",
        "--virtual-time-budget=8000",
        "--print-to-pdf-no-header",
        f"--print-to-pdf={os.path.abspath(pdf_path)}",
        file_url,
    ]
    subprocess.run(cmd, check=True)


def main():
    parser = argparse.ArgumentParser(
        description="Genera el PDF editorial para el pipeline evaluacion-sermon (Paso 1: evaluación | Paso 2: sermón corregido)."
    )
    parser.add_argument("--md", required=True, help="Ruta al archivo Markdown de entrada.")
    parser.add_argument("--out", required=True, help="Ruta al archivo PDF de salida.")
    parser.add_argument(
        "--modo",
        choices=["evaluacion", "sermon-corregido"],
        default="evaluacion",
        help="Modo de empaque: 'evaluacion' (Paso 1 con notas) o 'sermon-corregido' (Paso 2).",
    )
    parser.add_argument("--pasaje", default="Perícopa Base", help="Referencia bíblica base del sermón.")
    parser.add_argument("--titulo", default="", help="Título principal de portada.")
    parser.add_argument("--subtitulo", default="", help="Subtítulo de portada.")
    parser.add_argument(
        "--tipo-sermon",
        default="Expositivo / Pastoral",
        help="Tipo de sermón identificado (expositivo, textual, temático, narrativo, etc.).",
    )
    parser.add_argument(
        "--estado-sermon",
        default="Finalizado",
        help="Estado del sermón evaluado ('En proceso' o 'Finalizado').",
    )
    parser.add_argument(
        "--nota-final",
        default="",
        help="Nota final general ponderada para mostrar en la portada (ej. '6.2 / 7.0 (89%%)').",
    )
    parser.add_argument("--fecha", default="", help="Fecha para la portada.")
    args = parser.parse_args()

    with open(args.md, "r", encoding="utf-8") as f:
        md_text = f.read()

    html_content = md_to_editorial_html(
        md_text=md_text,
        modo=args.modo,
        pasaje=args.pasaje,
        titulo_doc=args.titulo,
        subtitulo_doc=args.subtitulo,
        tipo_sermon=args.tipo_sermon,
        estado_sermon=args.estado_sermon,
        nota_final=args.nota_final,
        fecha=args.fecha,
    )

    html_path = os.path.splitext(args.out)[0] + ".html"
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    render_pdf(html_path, args.out)
    print(f"[OK] HTML editorial generado: {html_path}")
    print(f"[OK] PDF editorial generado:  {args.out}")


if __name__ == "__main__":
    main()
