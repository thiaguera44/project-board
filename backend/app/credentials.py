"""Protected local credential storage used by desktop integrations."""
import base64
import ctypes
import json
from ctypes import wintypes
from pathlib import Path

class CredentialError(Exception):pass
class _Blob(ctypes.Structure):_fields_=[('cbData',wintypes.DWORD),('pbData',ctypes.POINTER(ctypes.c_char))]
def _blob(data):
    buffer=ctypes.create_string_buffer(data);return _Blob(len(data),ctypes.cast(buffer,ctypes.POINTER(ctypes.c_char))),buffer
def _crypt(data,protect):
    if not hasattr(ctypes,'windll'):return data
    source,keepalive=_blob(data);target=_Blob();function=ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    if not function(ctypes.byref(source),None,None,None,None,0,ctypes.byref(target)):raise OSError('Não foi possível processar as credenciais protegidas.')
    try:return ctypes.string_at(target.pbData,target.cbData)
    finally:ctypes.windll.kernel32.LocalFree(target.pbData)
class CredentialStore:
    def __init__(self,path:Path):self.path=path
    def save(self,app_key,user_token):
        raw=json.dumps({'app_key':app_key.strip(),'user_token':user_token.strip()}).encode();self.path.write_bytes(base64.b64encode(_crypt(raw,True)))
    def load(self):
        if not self.path.is_file():return None
        try:return json.loads(_crypt(base64.b64decode(self.path.read_bytes()),False).decode())
        except Exception as exc:raise CredentialError('As credenciais salvas não puderam ser lidas.') from exc
