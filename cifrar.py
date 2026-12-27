import sys, os, base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
sys.path.insert(0, "/home/claude")
try:
 from secretos import DATA_KEY_HEX as KEY_HEX
except ImportError:
 KEY_HEX = os.environ["TMS_DATA_KEY"]
def cifrar(src, dst):
 data = open(src, "rb").read()
 iv = os.urandom(12)
 open(dst, "w").write(base64.b64encode(iv + AESGCM(bytes.fromhex(KEY_HEX)).encrypt(iv, data, None)).decode())
def descifrar_texto(txt):
 raw = base64.b64decode(txt.strip())
 return AESGCM(bytes.fromhex(KEY_HEX)).decrypt(raw[:12], raw[12:], None)
def descifrar(src):
 raw = base64.b64decode(open(src).read().strip())
 return AESGCM(bytes.fromhex(KEY_HEX)).decrypt(raw[:12], raw[12:], None)
if __name__ == "__main__":
 cifrar(sys.argv[1], sys.argv[2])
 print("cifrado", sys.argv[2])
