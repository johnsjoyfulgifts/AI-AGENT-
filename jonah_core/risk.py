"""Risk classification. Anything not 'low' needs explicit owner approval."""
import re
RULES = [
 ("deploy", r"\b(vercel|netlify|firebase|fly)\b.*\b(deploy|--prod)\b|\b(terraform|kubectl)\b\s+apply|\bgit\s+push\b.*\b(main|master|prod)|\bdocker\s+push\b"),
 ("publish", r"\bnpm\s+publish\b|\btwine\s+upload\b|\bgh\s+release\s+create\b"),
 ("message", r"\b(sendmail|mailx?)\b|smtp|twilio|sendgrid|chat\.postMessage|\bwhatsapp\b.*send"),
 ("financial", r"\b(stripe|paypal|razorpay|upi)\b.*\b(charge|payout|transfer|pay)\b"),
 ("delete", r"\brm\s+-\S*[rf]\S*\s|\brmdir\s+/s\b|\bdel\s+/[sfq]\b|\bRemove-Item\b.*-Recurse|\bshutil\.rmtree\b|\bformat\s+[a-z]:|\bmkfs\b"),
 ("database", r"\bdrop\s+(table|database|schema)\b|\btruncate\b|\bdelete\s+from\b|\balter\s+role\b|\bgrant\b"),
 ("permissions", r"\bchmod\s+-?R?\s*[0-7]*7\b|\bicacls\b|\bnet\s+user\b|\bsudo\b|\brunas\b|\bchown\b"),
 ("history", r"\bgit\s+(push\s+.*(--force|-f\b)|reset\s+--hard|clean\s+-\S*f)"),
 ("network-exec", r"\b(curl|wget|iwr|Invoke-WebRequest)\b.*\|\s*(sh|bash|iex|powershell)"),
]
def classify(command):
    return sorted({n for n, rx in RULES if re.search(rx, command, re.I)})
