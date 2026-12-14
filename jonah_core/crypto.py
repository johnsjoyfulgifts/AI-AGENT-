"""Encrypted backups: AES-256-GCM, key from scrypt(passphrase). Passphrase only from env JONAH_BACKUP_PASSPHRASE."""
import hashlib, os
MAGIC = b"JBK1"

class CryptoUnavailable(Exception): pass

def _aes():
    try: from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError: raise CryptoUnavailable("install the 'cryptography' package: pip install cryptography")
    return AESGCM

def _key(salt, env="JONAH_BACKUP_PASSPHRASE"):
    pw = os.environ.get(env)
    if not pw or len(pw) < 12: raise CryptoUnavailable(f"set environment variable {env} (12+ characters); never put it in files or chat")
    return hashlib.scrypt(pw.encode(), salt=salt, n=2**15, r=8, p=1, dklen=32, maxmem=2**26)

def encrypt_file(src, dst):
    salt, nonce = os.urandom(16), os.urandom(12)
    with open(src, "rb") as f: data = f.read()
    blob = MAGIC + salt + nonce + _aes()(_key(salt)).encrypt(nonce, data, MAGIC)
    with open(dst, "wb") as f: f.write(blob)
    return dst

def decrypt_file(src, dst):
    with open(src, "rb") as f: blob = f.read()
    if blob[:4] != MAGIC: raise ValueError("not an encrypted JONAH backup")
    salt, nonce, ct = blob[4:20], blob[20:32], blob[32:]
    try: data = _aes()(_key(salt)).decrypt(nonce, ct, MAGIC)
    except Exception as e:
        if isinstance(e, CryptoUnavailable): raise
        raise ValueError("wrong passphrase or corrupted/tampered backup")
    with open(dst, "wb") as f: f.write(data)
    return dst
