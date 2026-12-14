import argparse, os, sys
from .app import build, serve
def main():
    ap = argparse.ArgumentParser("jonah"); sp = ap.add_subparsers(dest="c", required=True)
    sp.add_parser("serve"); t = sp.add_parser("task"); t.add_argument("text"); sp.add_parser("run"); sp.add_parser("status"); sc = sp.add_parser("schedule"); sc.add_argument("action", choices=["add", "list", "on", "off", "daemon"]); sc.add_argument("arg", nargs="?"); sc.add_argument("--every", type=int, default=1440)
    a = ap.parse_args(); base = os.environ.get("JONAH_HOME", os.getcwd())
    if a.c == "serve": serve(base); return
    c = build(base)
    if a.c == "task": print(c["orch"].submit(a.text))
    elif a.c == "run": print(c["orch"].run_all())
    elif a.c == "schedule":
        import threading
        from .scheduler import Scheduler
        s = Scheduler(c["store"], c["orch"])
        if a.action == "add": print(s.add(a.arg, a.every))
        elif a.action == "list": print(s.list())
        elif a.action in ("on", "off"): s.set_enabled(a.arg, a.action == "on")
        else:
            ev = threading.Event()
            try: s.loop(ev)
            except KeyboardInterrupt: ev.set()
    else: print(c["store"].summary())
main()
