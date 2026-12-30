#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generar_pdf_devocional.py — Compilador PDF Editorial para el Pipeline `data-to-devocional`
==========================================================================================

Genera el entregable final del pipeline `data-to-devocional` (3 a 5 hojas) en formato PDF
de alta fidelidad editorial:
  - Portada ceremonial oficial de GEDEON 1.0 (Membrete: ENJAMBRE TEOLÓGICO GEDEON 1.0 y
    los 6 campos obligatorios de pie de portada).
  - Cuerpo maquetado con tipografía cálida y legible ('Lora' + 'Cinzel' + 'Montserrat'),
    diseñado para nuevos convertidos que desean aprender teología bíblica seria (contexto
    histórico, cultural, social, palabras en idioma original y análisis teológico) de
    manera comprensible y edificante para su fe.
  - Componentes visuales dedicados:
      * `.verdad-semilla-box` (Idea Central / Verdad Semilla)
      * `.cita-biblica` (Lectura Bíblica Base literal)
      * `.mundo-texto-box` (Contexto Histórico-Cultural-Social accesible)
      * `.tesoro-original-card` (Palabras en Griego/Hebreo con transliteración y Strong/Vine)
      * `.grid-ministracion` / `.card-ministracion` (Ejes Vertical y Horizontal para la fe)
      * `.oracion-box` (Pausa de Reflexión Personal y Oración Guiada)
      * `.referencias-apa` (Referencias Bibliográficas APA 7.ª ed.)

Uso:
  python tools/generar_pdf_devocional.py --md runs/<slug>/output/devocional.md \
      --titulo "TÍTULO DEL DEVOCIONAL" \
      --subtitulo "Subtítulo formativo y exegético" \
      --pasaje "Juan 10:11-14 (RVR1960 / NA28)" \
      --fecha "25 de octubre de 2026"
"""

from __future__ import annotations

import argparse
import asyncio
import re
import sys
from datetime import datetime
from pathlib import Path

CSS_PORTADA = """
  @import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;800&family=Lora:ital,wght@0,400;0,600;1,400&family=Montserrat:wght@400;500;600;700&display=swap');

  @page {
    size: letter;
    margin: 0;
  }

  body {
    margin: 0;
    padding: 0;
    width: 8.5in;
    height: 11in;
    background: linear-gradient(145deg, #0d2137 0%, #163654 50%, #0f2942 100%);
    color: #f7fafc;
    font-family: 'Lora', Georgia, serif;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-sizing: border-box;
    position: relative;
    overflow: hidden;
  }

  .marco-exterior {
    position: absolute;
    top: 28px; bottom: 28px; left: 28px; right: 28px;
    border: 1px solid rgba(212, 175, 55, 0.45);
    pointer-events: none;
  }

  .marco-interior {
    position: absolute;
    top: 34px; bottom: 34px; left: 34px; right: 34px;
    border: 2px solid rgba(212, 175, 55, 0.8);
    pointer-events: none;
  }

  .esquina {
    position: absolute;
    width: 14px; height: 14px;
    border: 1px solid #d4af37;
  }
  .esq-tl { top: 38px; left: 38px; border-right: none; border-bottom: none; }
  .esq-tr { top: 38px; right: 38px; border-left: none; border-bottom: none; }
  .esq-bl { bottom: 38px; left: 38px; border-right: none; border-top: none; }
  .esq-br { bottom: 38px; right: 38px; border-left: none; border-top: none; }

  .portada-contenido {
    height: 100%;
    padding: 65px 55px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-sizing: border-box;
    z-index: 2;
  }

  .cabecera-institucional {
    text-align: center;
    padding-top: 15px;
  }

  .institucion-nombre {
    font-family: 'Montserrat', sans-serif;
    font-size: 9.5pt;
    font-weight: 700;
    letter-spacing: 3.5px;
    text-transform: uppercase;
    color: #d4af37;
    margin-bottom: 6px;
  }

  .bloque-central {
    text-align: center;
    margin: auto 0;
    padding: 0 15px;
  }

  .cruz-emblema {
    font-size: 32pt;
    color: #d4af37;
    margin-bottom: 22px;
    letter-spacing: 2px;
  }

  .titulo-principal {
    font-family: 'Cinzel', serif;
    font-size: 21pt;
    font-weight: 700;
    line-height: 1.35;
    color: #ffffff;
    margin-bottom: 20px;
    letter-spacing: 0.8px;
    text-shadow: 0 2px 4px rgba(0,0,0,0.5);
  }

  .linea-divisoria {
    width: 120px;
    height: 2px;
    background: linear-gradient(90deg, transparent, #d4af37, transparent);
    margin: 0 auto 22px auto;
  }

  .subtitulo {
    font-family: 'Lora', serif;
    font-style: italic;
    font-size: 11.5pt;
    line-height: 1.55;
    color: #e2e8f0;
    max-width: 580px;
    margin: 0 auto 28px auto;
  }

  .badge-editorial {
    display: inline-block;
    padding: 7px 22px;
    border: 1px solid rgba(212, 175, 55, 0.65);
    border-radius: 25px;
    font-family: 'Montserrat', sans-serif;
    font-size: 7.5pt;
    font-weight: 600;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #d4af37;
    background: rgba(10, 20, 36, 0.6);
  }

  .pie-portada {
    border-top: 1px solid rgba(212, 175, 55, 0.3);
    padding-top: 20px;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    font-family: 'Montserrat', sans-serif;
    font-size: 8pt;
    color: #cbd5e0;
    line-height: 1.6;
  }

  .pie-izq { text-align: left; }
  .pie-der { text-align: right; }
  .pie-destacado { color: #ffffff; font-weight: 600; }
  .pie-oro { color: #d4af37; font-weight: 600; }
"""

CSS_CUERPO = """
  @import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;800&family=Lora:ital,wght@0,400;0,600;0,700;1,400;1,600&family=Montserrat:wght@400;500;600;700&display=swap');

  @page {
    size: letter;
    margin: 20mm 18mm 20mm 18mm;
  }

  *, *:before, *:after {
    box-sizing: border-box;
  }

  body {
    font-family: 'Lora', Georgia, serif;
    font-size: 10.3pt;
    line-height: 1.62;
    color: #1f2937;
    background-color: #ffffff;
    margin: 0;
    padding: 0;
  }

  h1, h2, h3, h4 {
    color: #0e2038;
    break-after: avoid;
    page-break-after: avoid;
  }

  .evitar-corte {
    break-inside: avoid;
    page-break-inside: avoid;
  }

  h1 {
    font-family: 'Cinzel', serif;
    font-size: 13.8pt;
    font-weight: 700;
    color: #0e2038;
    border-bottom: 2px solid #c9a23a;
    padding-bottom: 5px;
    margin-top: 22px;
    margin-bottom: 12px;
    letter-spacing: 0.4px;
  }

  h1:first-of-type {
    margin-top: 0;
  }

  h2 {
    font-family: 'Cinzel', serif;
    font-size: 11.6pt;
    font-weight: 700;
    color: #1e3a5f;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 3px;
    margin-top: 16px;
    margin-bottom: 8px;
  }

  h3 {
    font-family: 'Montserrat', sans-serif;
    font-size: 9.8pt;
    font-weight: 700;
    color: #2e6b5e;
    margin-top: 13px;
    margin-bottom: 5px;
  }

  p {
    margin-top: 0;
    margin-bottom: 9px;
    text-align: justify;
    text-justify: inter-word;
    orphans: 3;
    widows: 3;
  }

  ul, ol {
    margin-top: 4px;
    margin-bottom: 9px;
    padding-left: 20px;
    orphans: 3;
    widows: 3;
  }

  li {
    margin-bottom: 4px;
    text-align: justify;
  }

  /* Verdad Semilla / Idea Central */
  .verdad-semilla-box {
    background: #f8fafc;
    border-left: 4px solid #2e6b5e;
    border-right: 1px solid #e2e8f0;
    border-top: 1px solid #e2e8f0;
    border-bottom: 1px solid #e2e8f0;
    padding: 13px 17px;
    border-radius: 0 6px 6px 0;
    margin-bottom: 16px;
    break-inside: avoid;
    page-break-inside: avoid;
  }

  .verdad-semilla-titulo {
    font-family: 'Montserrat', sans-serif;
    font-size: 8.6pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1.4px;
    color: #2e6b5e;
    margin-bottom: 5px;
  }

  /* Cita Bíblica Base */
  .cita-biblica, blockquote.scripture {
    background: #fdfbf7;
    border-left: 4px solid #d4af37;
    padding: 10px 14px;
    font-style: italic;
    color: #2d3748;
    margin: 10px 0 14px 0;
    border-radius: 0 5px 5px 0;
    font-size: 10.1pt;
    break-inside: avoid;
    page-break-inside: avoid;
  }

  /* Tarjeta de Tesoro en el Idioma Original */
  .tesoro-original-card, blockquote.lexical {
    background: #f3f8f6;
    border: 1px solid #c6ddd6;
    border-left: 4px solid #2e6b5e;
    border-radius: 6px;
    padding: 11px 15px;
    margin: 10px 0 13px 0;
    break-inside: avoid;
    page-break-inside: avoid;
  }

  .tesoro-header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    border-bottom: 1px solid #d5e6e0;
    padding-bottom: 4px;
    margin-bottom: 7px;
  }

  .tesoro-termino {
    font-family: 'Cinzel', serif;
    font-size: 10.5pt;
    font-weight: 700;
    color: #163a32;
  }

  .tesoro-original {
    font-family: 'Lora', serif;
    font-style: italic;
    font-size: 9.8pt;
    color: #b8860b;
    font-weight: 600;
  }

  /* Cajas de Ministración (Ejes Vertical y Horizontal) */
  .grid-ministracion {
    display: flex;
    gap: 12px;
    margin: 12px 0 14px 0;
    break-inside: avoid;
    page-break-inside: avoid;
  }

  .card-ministracion {
    flex: 1;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 12px 14px;
    border-top: 3px solid #2e6b5e;
  }

  .card-ministracion-titulo {
    font-family: 'Montserrat', sans-serif;
    font-size: 8.5pt;
    font-weight: 700;
    color: #0e2038;
    margin-bottom: 6px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }

  /* Pausa de Reflexión y Oración Guiada */
  .oracion-box {
    background: #fcfaf5;
    border: 1px solid #e9dfc6;
    border-left: 4px solid #c9a23a;
    border-radius: 6px;
    padding: 13px 16px;
    margin: 14px 0;
    break-inside: avoid;
    page-break-inside: avoid;
  }

  .oracion-titulo {
    font-family: 'Montserrat', sans-serif;
    font-size: 8.6pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1.2px;
    color: #8c6d1f;
    margin-bottom: 6px;
  }

  /* Tabla accesible */
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 8.8pt;
    line-height: 1.45;
    margin: 12px 0 16px 0;
    break-inside: avoid;
    page-break-inside: avoid;
  }

  thead tr th {
    background-color: #0e2038;
    color: #ffffff;
    font-family: 'Montserrat', sans-serif;
    font-size: 7.8pt;
    font-weight: 600;
    text-align: left;
    padding: 7px 9px;
  }

  tbody tr td {
    padding: 8px 9px;
    border-bottom: 1px solid #e2e8f0;
    vertical-align: top;
    text-align: left;
  }

  tbody tr:nth-child(even) {
    background-color: #f8fafc;
  }

  /* Referencias APA 7 */
  .referencias-apa {
    font-size: 8.8pt;
    line-height: 1.5;
  }

  .referencias-apa p {
    padding-left: 26px;
    text-indent: -26px;
    margin-bottom: 7px;
    break-inside: avoid;
    page-break-inside: avoid;
    text-align: left;
  }

  /* Sello de Certificación */
  .auditoria-badge-box {
    margin-top: 16px;
    padding: 10px 14px;
    background: #f0fff4;
    border: 1px solid #9ae6b4;
    border-radius: 6px;
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: 8.1pt;
    color: #22543d;
    break-inside: avoid;
    page-break-inside: avoid;
  }
"""


def construir_html_portada(
    titulo: str,
    subtitulo: str,
    linea_estudio: str,
    texto_base: str,
    fecha: str,
) -> str:
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Portada Devocional - {titulo}</title>
<style>{CSS_PORTADA}</style>
</head>
<body>
  <div class="marco-exterior"></div>
  <div class="marco-interior"></div>
  <div class="esquina esq-tl"></div>
  <div class="esquina esq-tr"></div>
  <div class="esquina esq-bl"></div>
  <div class="esquina esq-br"></div>

  <div class="portada-contenido">
    <div class="cabecera-institucional">
      <div class="institucion-nombre">Enjambre Teológico GEDEON 1.0</div>
    </div>

    <div class="bloque-central">
      <div class="cruz-emblema">✠</div>
      <div class="titulo-principal">{titulo}</div>
      <div class="linea-divisoria"></div>
      <div class="subtitulo">{subtitulo}</div>
      <div class="badge-editorial">Estudio Devocional Exegético · Formación y Edificación de la Fe</div>
    </div>

    <div class="pie-portada">
      <div class="pie-izq">
        <span class="pie-destacado">Autoría Colegiada:</span> Enjambre GEDEON 1.0<br>
        <span class="pie-destacado">Arquitecto Gedeón:</span> Marcos Guzmán<br>
        <span class="pie-destacado">Línea de Estudio:</span> {linea_estudio}
      </div>
      <div class="pie-der">
        <span class="pie-destacado">Texto Base:</span> {texto_base}<br>
        <span class="pie-destacado">Estado:</span> <span class="pie-oro">Sellado y Verificado (HC4/HC5)</span><br>
        <span class="pie-destacado">Fecha:</span> {fecha}
      </div>
    </div>
  </div>
</body>
</html>
"""


def md_a_cuerpo_html(md_texto: str) -> str:
    """Convierte el markdown del devocional a HTML enriquecido con las clases del diseño."""
    try:
        import markdown
        cuerpo = markdown.markdown(
            md_texto,
            extensions=["extra", "sane_lists", "smarty"],
            output_format="html5",
        )
    except ImportError:
        # Fallback ligero si python-markdown no está instalado
        parrafos = [f"<p>{p.strip()}</p>" for p in md_texto.split("\n\n") if p.strip()]
        cuerpo = "\n".join(parrafos)

    def clasificar_blockquote(m: re.Match) -> str:
        inner = m.group(1)
        head = inner.lstrip()[:80]
        if "📖" in head or "Lectura" in head:
            return f'<blockquote class="scripture">{inner}</blockquote>'
        if "🔎" in head or "Tesoro" in head or "Original" in head or "Strong" in head:
            return f'<blockquote class="lexical">{inner}</blockquote>'
        if "🙏" in head or "Oración" in head or "Meditación" in head:
            return f'<div class="oracion-box">{inner}</div>'
        return f'<blockquote class="scripture">{inner}</blockquote>'

    cuerpo = re.sub(r"<blockquote>(.*?)</blockquote>", clasificar_blockquote, cuerpo, flags=re.DOTALL)

    sello = """
  <div class="auditoria-badge-box">
    <div style="font-size: 17pt;">🛡️</div>
    <div>
      <strong>Certificación de Auditoría GEDEON 1.0 (Pipeline <code>data-to-devocional</code>):</strong><br>
      Estudio devocional formativo emitido bajo régimen de sellado exegético inmutable (HC2) y verificación de integridad (HC4/HC5). Exégesis, trasfondo histórico-cultural y estudio de palabras en lengua original presentados con claridad pedagógica para edificar la fe, bajo norma editorial APA 7.ª edición.
    </div>
  </div>
"""
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<style>{CSS_CUERPO}</style>
</head>
<body>
{cuerpo}
{sello}
</body>
</html>
"""


async def compilar_pdf_devocional(
    html_portada: str,
    html_cuerpo: str,
    salida_pdf: Path,
    encabezado_corto: str,
) -> None:
    from playwright.async_api import async_playwright
    import fitz

    salida_pdf.parent.mkdir(parents=True, exist_ok=True)
    portada_html_p = salida_pdf.parent / "_dev_portada_temp.html"
    portada_pdf_p = salida_pdf.parent / "_dev_portada_temp.pdf"
    cuerpo_html_p = salida_pdf.parent / "_dev_cuerpo_temp.html"
    cuerpo_pdf_p = salida_pdf.parent / "_dev_cuerpo_temp.pdf"

    portada_html_p.write_text(html_portada, encoding="utf-8")
    cuerpo_html_p.write_text(html_cuerpo, encoding="utf-8")

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()

        await page.goto(portada_html_p.resolve().as_uri(), wait_until="networkidle")
        await page.pdf(
            path=str(portada_pdf_p),
            format="Letter",
            print_background=True,
            display_header_footer=False,
            margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
        )

        await page.goto(cuerpo_html_p.resolve().as_uri(), wait_until="networkidle")
        header_tpl = f"""
        <div style="font-family: 'Montserrat', sans-serif; font-size: 6.8pt; letter-spacing: 1.4px; color: #a0aec0; width: 100%; text-align: center; text-transform: uppercase;">
          Estudio Devocional Exegético · {encabezado_corto}
        </div>
        """
        footer_tpl = """
        <div style="font-family: 'Montserrat', sans-serif; font-size: 7.2pt; color: #718096; width: 100%; display: flex; justify-content: space-between; padding: 0 18mm;">
          <span>Enjambre Teológico GEDEON 1.0 · data-to-devocional</span>
          <span>Página <span class="pageNumber"></span> de <span class="totalPages"></span></span>
        </div>
        """
        await page.pdf(
            path=str(cuerpo_pdf_p),
            format="Letter",
            print_background=True,
            display_header_footer=True,
            header_template=header_tpl,
            footer_template=footer_tpl,
            margin={"top": "20mm", "bottom": "20mm", "left": "18mm", "right": "18mm"},
        )
        await browser.close()

    doc_final = fitz.open()
    doc_portada = fitz.open(str(portada_pdf_p))
    doc_cuerpo = fitz.open(str(cuerpo_pdf_p))
    doc_final.insert_pdf(doc_portada)
    doc_final.insert_pdf(doc_cuerpo)
    total_paginas = len(doc_final)
    doc_final.save(str(salida_pdf))
    doc_portada.close()
    doc_cuerpo.close()
    doc_final.close()

    for tmp in (portada_html_p, portada_pdf_p, cuerpo_html_p, cuerpo_pdf_p):
        try:
            tmp.unlink()
        except OSError:
            pass

    print(f"PDF Devocional generado: {salida_pdf} ({total_paginas} paginas totales)")
    if total_paginas < 3 or total_paginas > 6:
        print(
            f"AVISO: el pipeline data-to-devocional apunta a 3-5 hojas de estudio "
            f"(+ portada); el documento actual tiene {total_paginas} paginas."
        )


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Genera el PDF editorial para el pipeline data-to-devocional (3-5 hojas)."
    )
    ap.add_argument("--md", required=True, help="Archivo Markdown del devocional ya verificado.")
    ap.add_argument("--out", help="Ruta del PDF de salida (por defecto junto al .md).")
    ap.add_argument("--titulo", default="ESTUDIO DEVOCIONAL EXEGÉTICO", help="Título de portada.")
    ap.add_argument(
        "--subtitulo",
        default="Exégesis Bíblica, Contexto Histórico-Cultural y Palabras del Original para Fortalecer la Fe",
        help="Subtítulo de portada.",
    )
    ap.add_argument(
        "--linea",
        default="Formación Teológica y Devocional para Nuevos Creyentes",
        help="Línea de estudio en portada.",
    )
    ap.add_argument(
        "--pasaje",
        default="Reina-Valera 1960 / Texto Original",
        help="Texto base en portada.",
    )
    ap.add_argument(
        "--fecha",
        default=datetime.now().strftime("%d de %B de %Y"),
        help="Fecha en portada.",
    )
    args = ap.parse_args()

    md_path = Path(args.md).resolve()
    if not md_path.is_file():
        sys.exit(f"ERROR: no existe el archivo markdown {md_path}")

    out_pdf = Path(args.out).resolve() if args.out else md_path.with_suffix(".pdf")
    md_texto = md_path.read_text(encoding="utf-8")

    html_portada = construir_html_portada(
        titulo=args.titulo,
        subtitulo=args.subtitulo,
        linea_estudio=args.linea,
        texto_base=args.pasaje,
        fecha=args.fecha,
    )
    html_cuerpo = md_a_cuerpo_html(md_texto)
    asyncio.run(compilar_pdf_devocional(html_portada, html_cuerpo, out_pdf, args.titulo))


if __name__ == "__main__":
    main()
