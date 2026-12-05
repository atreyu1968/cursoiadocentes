"""Extract text only from bounded, non-executable document types. No OCR, formula calculation or network."""
import sys, json, io, zipfile, re
try: import resource
except ImportError: resource = None
from defusedxml import ElementTree as ET
MAX=24000

def extract(raw, ext):
    if ext=='.zip':
        import product
        return product.inspect(raw)
    chunks=[]; warnings=[]
    if ext=='.pdf':
        from pypdf import PdfReader
        r=PdfReader(io.BytesIO(raw),strict=False)
        if r.is_encrypted: raise ValueError('PDF cifrado no admitido')
        if len(r.pages)>60: raise ValueError('Máximo 60 páginas PDF')
        for i,p in enumerate(r.pages):
            t=p.extract_text() or '';chunks.append(f'Página {i+1}:\n{t}')
            if not t.strip(): warnings.append(f'Página {i+1} sin texto extraíble; revisar visualmente.')
    else:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            entries=z.infolist(); names=set(z.namelist())
            if len(entries)>500 or sum(x.file_size for x in entries)>20_000_000 or any(x.flag_bits&1 for x in entries):raise ValueError('Archivo comprimido excesivo o cifrado')
            if any('vbaproject' in n.lower() or '/embeddings/' in n.lower() for n in names):raise ValueError('Macros u objetos incrustados no admitidos')
            def xml(n):return ET.fromstring(z.read(n))
            if ext=='.docx':
                if 'word/document.xml' not in names:raise ValueError('No es un DOCX válido')
                root=xml('word/document.xml');ns='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
                for p in root.iter(ns+'p'):chunks.append(''.join(t.text or '' for t in p.iter(ns+'t')))
                warnings.append('Se extrae texto principal y tablas; no se valoran imágenes, maquetación ni objetos.')
            elif ext=='.xlsx':
                ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
                if 'xl/workbook.xml' not in names:raise ValueError('No es un XLSX válido')
                ss=[]
                if 'xl/sharedStrings.xml' in names:
                    ss=[''.join(t.text or '' for t in si.iter(ns+'t')) for si in xml('xl/sharedStrings.xml').iter(ns+'si')]
                sheets=sorted(n for n in names if re.fullmatch(r'xl/worksheets/sheet\d+\.xml',n))
                if len(sheets)>20:raise ValueError('Máximo 20 hojas')
                for n in sheets:
                    chunks.append(n)
                    for row in xml(n).iter(ns+'row'):
                        vals=[]
                        for c in row.findall(ns+'c'):
                            v=c.findtext(ns+'v','');f=c.findtext(ns+'f');typ=c.get('t');ref=c.get('r','?')
                            if typ=='s' and v:v=ss[int(v)]
                            if typ=='inlineStr':v=''.join(t.text or '' for t in c.iter(ns+'t'))
                            if f is not None:v='FÓRMULA: '+f+' | valor guardado: '+v
                            if v:vals.append(ref+': '+v)
                        if vals:chunks.append(' | '.join(vals))
                warnings.append('Fórmulas y valores guardados solamente; no se recalculan, ni se abren vínculos externos.')
            else:raise ValueError('Formato no admitido')
    t='\n'.join(chunks).strip()
    if len(t)>MAX:warnings.append('Texto limitado a 24.000 caracteres por archivo; revisar el resto manualmente.')
    if not t:warnings.append('No hay texto extraíble. Necesita revisión humana.')
    return {'text':t[:MAX], 'warnings':warnings}

if __name__=='__main__':
    if resource is not None:
        resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CPU,(8,9))
    try: sys.stdout.buffer.write(json.dumps(extract(sys.stdin.buffer.read(2_000_001),sys.argv[1]),ensure_ascii=False).encode('utf-8'))
    except Exception: print(json.dumps({'error':'No se ha podido extraer el contenido de forma segura.'}));sys.exit(1)
