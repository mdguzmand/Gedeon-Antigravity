import fitz, sys
sys.stdout.reconfigure(encoding='utf-8')

doc = fitz.open('runs/los-7-yo-soy-de-jesus-en-juan/output/informe_los_7_yo_soy_apa7.pdf')
print(f"Total paginas: {len(doc)}")
for pno, p in enumerate(doc):
    txt = p.get_text().strip()
    raw_lines = [l.strip() for l in txt.split('\n') if l.strip()]
    lines = [l for l in raw_lines if not l.startswith('GEDEON') and not l.startswith('E X É G E S I S') and not l.startswith('Página')]
    p_ini = lines[0][:60] if lines else "[PAGINA VACIA]"
    p_fin = lines[-1][:60] if lines else "[PAGINA VACIA]"
    print(f"PAG {pno+1:02d}: {len(lines):02d} lineas | Ini: {p_ini} | Fin: {p_fin}")
