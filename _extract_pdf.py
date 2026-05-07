import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import pypdf
r = pypdf.PdfReader('subjects/social_science/corpus/gees109.pdf')
print('pages:', len(r.pages))
for i, p in enumerate(r.pages):
    print(f'===PAGE {i+1}===')
    print(p.extract_text())
