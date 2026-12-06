"""Find BAB IV in DOCX and report its structure."""
import docx, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

doc = docx.Document('skripsi-jeli.docx')
print(f"Total paragraphs: {len(doc.paragraphs)}")
print(f"Total tables: {len(doc.tables)}")

# Find BAB IV
bab4_start = None
for i, p in enumerate(doc.paragraphs):
    txt = p.text.strip()
    if 'BAB IV' in txt.upper() and 'Heading' in (p.style.name if p.style else ''):
        bab4_start = i
        print(f"BAB IV found at paragraph[{i}]: '{txt}'")
        break

if bab4_start is not None:
    print(f"\nContent after BAB IV (paragraphs {bab4_start} to {min(bab4_start+30, len(doc.paragraphs))}):")
    for i in range(bab4_start, min(bab4_start+30, len(doc.paragraphs))):
        p = doc.paragraphs[i]
        txt = p.text.strip()
        if txt or p.style.name != 'Normal' if p.style else txt:
            style = p.style.name if p.style else 'None'
            print(f"  [{i:4d}] [{style:20s}] {txt[:120]}")
else:
    print("BAB IV not found. Checking heading names for clues...")
    for i, p in enumerate(doc.paragraphs):
        if p.style and 'Heading' in p.style.name:
            print(f"  [{i:4d}] {p.style.name}: {p.text[:100]}")
