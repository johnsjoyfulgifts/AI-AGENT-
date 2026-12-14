"""File-access sandbox: explicit allowed roots, traversal/symlink defence, secret-file denylist."""
import fnmatch, os

DENY_NAMES = ["*.pem", "*.key", "*.pfx", "*.p12", ".env", ".env.*", "id_rsa*", "id_ed25519*", "*.kdbx", "credentials*",
              "secrets*", "*password*", "*.keystore", "login data", "cookies*", "web data", ".netrc", ".npmrc", ".pgpass"]
DENY_DIRS = {".ssh", ".aws", ".gnupg", ".git", "appdata", "$recycle.bin", "system volume information"}

class AccessDenied(Exception): pass

class Sandbox:
    def __init__(self, roots, read_only=()):
        self.roots = [os.path.realpath(r) for r in roots]
        self.read_only = [os.path.realpath(r) for r in read_only]
        if not self.roots: raise ValueError("at least one approved folder is required")

    @staticmethod
    def _inside(path, root):
        return path == root or path.startswith(root.rstrip(os.sep) + os.sep)

    def resolve(self, path, write=False, allow_git=False):
        if "\x00" in path: raise AccessDenied("invalid path")
        base = self.roots[0]
        rp = os.path.realpath(path if os.path.isabs(path) else os.path.join(base, path))  # follows symlinks
        if not any(self._inside(rp, r) for r in self.roots):
            raise AccessDenied(f"outside approved folders: {path}")
        parts = [x.lower() for x in rp.split(os.sep)]
        if any(d in parts for d in DENY_DIRS if not (allow_git and d == ".git")):
            raise AccessDenied(f"protected directory: {path}")
        name = os.path.basename(rp).lower()
        if any(fnmatch.fnmatch(name, pat) for pat in DENY_NAMES):
            raise AccessDenied(f"credential-like file blocked: {name}")
        if write and any(self._inside(rp, r) for r in self.read_only):
            raise AccessDenied(f"read-only (original) location: {path}")
        return rp
