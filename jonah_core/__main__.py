import argparse, os, sys
from .app import build, serve
def main():
    ap = argparse.ArgumentParser("jonah"); sp = ap.add_subparsers(dest="c", required=True)
    sp.add_parser("serve"); t = sp.add_parser("task"); t.add_argument("text"); sp.add_parser("run"); sp.add_parser("status")
    a = ap.parse_args(); base = os.environ.get("JONAH_HOME", os.getcwd())
    if a.c == "serve": serve(base); return
    c = build(base)
    if a.c == "task": print(c["orch"].submit(a.text))
    elif a.c == "run": print(c["orch"].run_all())
    else: print(c["store"].summary())
main()
