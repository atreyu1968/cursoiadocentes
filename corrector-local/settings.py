"""Optional per-user Windows DPAPI credential storage. No plaintext fallback."""
import ctypes as C
from ctypes import wintypes as W
import json, os, tempfile
from pathlib import Path

class Blob(C.Structure):
    _fields_=[('cbData', W.DWORD), ('pbData', C.POINTER(C.c_ubyte))]

def _crypt(data, decrypt=False):
    if os.name!='nt': raise OSError('El guardado de credenciales requiere Windows.')
    if not data or len(data)>65536: raise ValueError('Configuración no válida.')
    crypt=C.WinDLL('crypt32',use_last_error=True); kernel=C.WinDLL('kernel32',use_last_error=True)
    fn=crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    fn.argtypes=[C.POINTER(Blob), C.c_void_p, C.c_void_p, C.c_void_p, C.c_void_p, W.DWORD, C.POINTER(Blob)]
    fn.restype=W.BOOL
    kernel.LocalFree.argtypes=[C.c_void_p];kernel.LocalFree.restype=C.c_void_p
    buf=(C.c_ubyte*len(data)).from_buffer_copy(data); src=Blob(len(data),buf); dst=Blob()
    try:
        if not fn(C.byref(src),None,None,None,None,1,C.byref(dst)): raise OSError('No se pudo acceder al almacén protegido de Windows.')
        return C.string_at(dst.pbData,dst.cbData)
    finally:
        C.memset(buf,0,len(data))
        if dst.pbData:
            C.memset(dst.pbData,0,dst.cbData);kernel.LocalFree(C.cast(dst.pbData,C.c_void_p))

def validate(key,model):
    if not isinstance(key,str) or not key.strip() or len(key)>4096 or any(ord(c)<33 or ord(c)>126 for c in key):raise ValueError('Clave API no válida.')
    if not isinstance(model,str) or not model.strip() or len(model)>200 or any(ord(c)<33 or ord(c)>126 for c in model):raise ValueError('Identificador de modelo no válido.')
    return key,model

class Credentials:
    def __init__(self,path):self.path=Path(path)
    def load(self):
        if not self.path.exists():return None
        if self.path.stat().st_size>65536:raise ValueError('Configuración dañada.')
        x=json.loads(_crypt(self.path.read_bytes(),True).decode('utf-8'))
        if not isinstance(x,dict) or x.get('version')!=1:raise ValueError('Configuración desconocida.')
        return validate(x.get('key'),x.get('model'))
    def save(self,key,model):
        key,model=validate(key,model)
        encrypted=_crypt(json.dumps({'version':1,'key':key,'model':model}).encode())
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp=None
        try:
            with tempfile.NamedTemporaryFile(dir=self.path.parent,delete=False) as f:
                tmp=Path(f.name);f.write(encrypted);f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.path)
        finally:
            if tmp and tmp.exists():tmp.unlink()
    def clear(self):self.path.unlink(missing_ok=True)
