"""File-access sandbox: explicit allowed roots, traversal/symlink defence, secret-file denylist."""
import fnmatch, os, re

DENY_NAMES = ["*.pem", "*.key", "*.pfx", "*.p12", ".env", ".env.*", "id_rsa*", "id_ed25519*", "*.kdbx", "credentials*",
              "secrets*", "*password*", "*.keystore", "login data", "cookies*", "web data", ".netrc", ".npmrc", ".pgpass"]
DENY_DIRS = {".ssh", ".aws", ".gnupg", ".git", "appdata", "$recycle.bin", "system volume information"}

class AccessDenied(Exception): pass

def is_drive_relative(p):
    """'C:x.txt' = relative to that drive's *current directory* (per-process state): unpredictable, so never allowed on Windows."""
    return bool(re.match(r"^[A-Za-z]:(?![\\/])", p))

WIN_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}

class Sandbox:
    def __init__(self, roots, read_only=()):
        self.roots = [os.path.realpath(r) for r in roots]
        self.read_only = [os.path.realpath(r) for r in read_only]
        if not self.roots: raise ValueError("at least one approved folder is required")

    @staticmethod
    def _inside(path, root):
        p, r = os.path.normcase(path), os.path.normcase(root).rstrip("\\/")   # Windows paths are case-insensitive
        return p == r or p.startswith(r + os.sep)

    def resolve(self, path, write=False, allow_git=False):
        if "\x00" in path: raise AccessDenied("invalid path")
        if os.name == "nt" and is_drive_relative(path): raise AccessDenied(f"drive-relative path not allowed: {path}")
        base = self.roots[0]
        rp = os.path.realpath(path if os.path.isabs(path) else os.path.join(base, path))  # follows symlinks/junctions
        root = next((r for r in self.roots if self._inside(rp, r)), None)
        if root is None: raise AccessDenied(f"outside approved folders: {path}")
        rel = os.path.relpath(rp, root)                      # protected-dir rules apply INSIDE the approved root only
        parts = [x.lower() for x in rel.split(os.sep) if x not in (".", "")]
        if any(d in parts for d in DENY_DIRS if not (allow_git and d == ".git")):
            raise AccessDenied(f"protected directory: {path}")
        parts = [x.rstrip(". ") or x for x in parts]
        for part in parts:                                    # Windows: alternate data streams, device names
            if ":" in part: raise AccessDenied(f"stream/drive syntax not allowed: {path}")
            if part.split(".")[0].rstrip(" ") in WIN_RESERVED: raise AccessDenied(f"reserved device name: {path}")
        name = os.path.basename(rp).lower().rstrip(". ")          # Windows ignores trailing dots/spaces (".env." opens ".env")
        if any(fnmatch.fnmatch(name, pat) for pat in DENY_NAMES):
            raise AccessDenied(f"credential-like file blocked: {name}")
        if write and any(self._inside(rp, r) for r in self.read_only):
            raise AccessDenied(f"read-only (original) location: {path}")
        return rp
