#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
md_to_pdf.py — Markdown -> HTML estético -> PDF (Chrome headless) para GEDEON 1.0.

Convierte un entregable en markdown a un PDF de estudio, elegante y listo para
imprimir. Estiliza de forma distintiva los bloques de cita bíblica (líneas de
blockquote que empiezan con 📖) y las notas léxicas/exegéticas (🔎).

Uso:
    python tools/md_to_pdf.py "<archivo.md>" [--out "<archivo.pdf>"]
                              [--subtitulo "..."] [--html-only]

Requiere: python-markdown, y Google Chrome (headless) para el render final.
"""
import argparse
import os
import re
import subprocess
import sys

import markdown

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

CSS = r"""
@page { size: A4; margin: 20mm 18mm 22mm 18mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body {
  font-family: "Constantia", "Cambria", Georgia, "Times New Roman", serif;
  font-size: 11.5pt; line-height: 1.62; color: #23272e;
  text-align: justify; hyphens: auto; -webkit-hyphens: auto; margin: 0;
}
p { margin: 0 0 .62em 0; orphans: 2; widows: 2; }
strong { color: #1b2a4a; }
em { color: inherit; }

h1 {
  font-family: "Cambria", Georgia, serif; font-size: 25pt; font-weight: 700;
  color: #16233f; text-align: center; line-height: 1.15;
  margin: .2em 0 .1em 0; letter-spacing: .2px;
}
h1 + p, p.subtitulo {
  text-align: center; color: #7a6021; font-style: italic;
  font-size: 12.5pt; margin: 0 0 .2em 0;
}
.rule {
  border: 0; height: 0; border-top: 2px solid #16233f;
  border-bottom: 1px solid #b8860b; width: 46%; margin: .5em auto 1.6em auto;
}
h2 {
  font-family: "Cambria", Georgia, serif; font-size: 16pt; color: #16233f;
  margin: 1.5em 0 .5em 0; padding-bottom: .18em;
  border-bottom: 1.5px solid #c9a23a; page-break-after: avoid;
}
h3 {
  font-size: 12.6pt; color: #2e6b5e; margin: 1.05em 0 .35em 0;
  page-break-after: avoid;
}
ul, ol { margin: .2em 0 .7em 1.3em; padding: 0; }
li { margin: .18em 0; }

blockquote { margin: .85em 0; page-break-inside: avoid; }
blockquote p { margin: .2em 0; }

/* Cita bíblica verbatim */
blockquote.scripture {
  background: #faf6ec; border-left: 4px solid #b8860b;
  padding: .55em .9em; border-radius: 2px;
}
blockquote.scripture p { font-size: 11.5pt; color: #322a17; }
blockquote.scripture strong { color: #7a5b12; }

/* Nota léxica / exegética */
blockquote.lexical {
  background: #eef4f2; border-left: 4px solid #2e6b5e;
  padding: .5em .9em; border-radius: 2px; font-size: 10.4pt; color: #1f3a34;
}
blockquote.lexical strong { color: #21584c; }

/* Nota editorial u otras citas */
blockquote.plain {
  border-left: 3px solid #c3c7cf; padding: .35em .85em; color: #4a4f57;
  font-size: 10.6pt;
}

hr { border: 0; border-top: 1px solid #d7dae0; margin: 1.4em 0; }
h2 + hr, hr + h2 { display: none; }
"""


def tag_blockquotes(html: str) -> str:
    """Asigna clases a los blockquote según su marcador inicial."""
    def repl(m):
        inner = m.group(1)
        head = inner.lstrip()[:60]
        if "📖" in head:
            cls = "scripture"
        elif "🔎" in head:
            cls = "lexical"
        else:
            cls = "plain"
        return f'<blockquote class="{cls}">{inner}</blockquote>'
    return re.sub(r"<blockquote>(.*?)</blockquote>", repl, html, flags=re.DOTALL)


def find_chrome():
    for p in CHROME_CANDIDATES:
        if os.path.isfile(p):
            return p
    return None


def build_html(md_text: str, subtitulo: str | None) -> str:
    body = markdown.markdown(
        md_text, extensions=["extra", "sane_lists", "smarty", "nl2br"],
        output_format="html5",
    )
    body = tag_blockquotes(body)
    # Inserta una regla decorativa tras el primer h1 (y su subtítulo si existe).
    if "<h1" in body:
        # tras el primer </h1> o tras el primer <p> subtítulo que le siga
        body = re.sub(r"(</h1>\s*(?:<p>.*?</p>\s*)?)", r"\1<hr class='rule'>", body, count=1)
    sub = f'<p class="subtitulo">{subtitulo}</p>' if subtitulo else ""
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><style>{CSS}</style></head>
<body>{sub}{body}</body></html>"""


def main():
    ap = argparse.ArgumentParser(description="Markdown -> PDF estético (GEDEON).")
    ap.add_argument("md", help="Archivo markdown de entrada.")
    ap.add_argument("--out", default=None, help="PDF de salida (def: junto al .md).")
    ap.add_argument("--subtitulo", default=None, help="Subtítulo bajo el título.")
    ap.add_argument("--html-only", action="store_true", help="Solo generar el HTML.")
    args = ap.parse_args()

    md_text = open(args.md, encoding="utf-8").read()
    html = build_html(md_text, args.subtitulo)

    base = os.path.splitext(os.path.abspath(args.md))[0]
    html_path = base + ".html"
    pdf_path = args.out or (base + ".pdf")
    open(html_path, "w", encoding="utf-8").write(html)
    print(f"HTML -> {html_path}")

    if args.html_only:
        return

    chrome = find_chrome()
    if not chrome:
        print("[ERROR] No se encontró Chrome/Edge para el render PDF.")
        print("Genera el PDF desde el HTML manualmente, o instala Chrome.")
        sys.exit(2)

    url = "file:///" + html_path.replace("\\", "/")
    cmd = [chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer",
           f"--print-to-pdf={pdf_path}", url]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if os.path.isfile(pdf_path):
        kb = os.path.getsize(pdf_path) / 1024
        print(f"PDF  -> {pdf_path}  ({kb:.0f} KB)")
    else:
        print("[ERROR] Chrome no produjo el PDF.")
        print(r.stderr[-800:])
        sys.exit(3)


if __name__ == "__main__":
    main()
