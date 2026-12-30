
import os
from pypdf import PdfReader
from ebooklib import epub

def create_epub():
    book = epub.EpubBook()

    # Metadata
    book.set_identifier('id123456')
    book.set_title('El Evangelio de Juan - Devocional Completo')
    book.set_language('es')
    book.add_author('Gedeon')

    # Chapters
    chapters = []
    
    # Path to pdfs
    pdf_dir = r"d:\GEDEON1.0-AG\output\serie-devocionales-juan"
    
    for i in range(1, 22):
        filename = f"Dia_{i:02d}_Juan_{i:02d}.pdf" # Need to find the exact filenames
        # Actually I need to iterate and match based on the folder listing
        pass

    # Let's list files and match
    files = sorted([f for f in os.listdir(pdf_dir) if f.endswith('.pdf') and "Dia_" in f])
    
    for f in files:
        # Extract Text
        reader = PdfReader(os.path.join(pdf_dir, f))
        text = ""
        for page in reader.pages:
            text += page.extract_text()
        
        # Create Chapter
        c = epub.EpubHtml(title=f.replace('.pdf', ''), file_name=f.replace('.pdf', '.xhtml'), lang='es')
        c.content = f"<h1>{f.replace('.pdf', '')}</h1><p>{text.replace(chr(10), '<br/>')}</p>"
        book.add_item(c)
        chapters.append(c)

    # TOC and Spine
    book.toc = tuple(chapters)
    book.spine = ['nav'] + chapters
    
    # Add navigation files
    book.add_item(epub.EpubNav())
    book.add_item(epub.EpubNcx())

    # Write EPUB
    epub.write_epub(r'd:\GEDEON1.0-AG\output\Juan_Devocional_Original_Tamaño_Normal.epub', book, {})

if __name__ == "__main__":
    create_epub()
