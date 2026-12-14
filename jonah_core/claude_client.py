"""Claude integration via the official Messages API (HTTPS, tool use). Key only from environment."""
import json, os, time, urllib.request, urllib.error

class ClaudeUnavailable(Exception): pass
class UsageLimit(Exception): pass

def default_transport(url, headers, body, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, json.loads(r.read()), dict(r.headers)
    except urllib.error.HTTPError as e:
        try: payload = json.loads(e.read())
        except Exception: payload = {}
        return e.code, payload, dict(e.headers)

class Claude:
    def __init__(self, config_path, usage_path, transport=default_transport, sleep=time.sleep):
        with open(config_path) as f: self.cfg = json.load(f)
        self.usage_path, self.transport, self.sleep = usage_path, transport, sleep
        self.messages_url = self.cfg["endpoint"]

    def has_credential(self): return bool(os.environ.get(self.cfg["api_key_env"]))
    # --- usage tracking / limit awareness
    def usage(self):
        today = time.strftime("%Y-%m-%d")
        try:
            with open(self.usage_path) as f: u = json.load(f)
        except (OSError, ValueError): u = {}
        return u.get(today, {"input": 0, "output": 0, "calls": 0}), u
    def _record(self, usage):
        day, all_ = self.usage(); today = time.strftime("%Y-%m-%d")
        day["input"] += usage.get("input_tokens", 0); day["output"] += usage.get("output_tokens", 0); day["calls"] += 1
        all_[today] = day
        os.makedirs(os.path.dirname(os.path.abspath(self.usage_path)), exist_ok=True)
        with open(self.usage_path, "w") as f: json.dump(all_, f)
    def remaining_budget(self):
        d, _ = self.usage(); return self.cfg["daily_token_budget"] - d["input"] - d["output"]

    def message(self, messages, system=None, tools=None, tier="routine"):
        key = os.environ.get(self.cfg["api_key_env"])
        if not key: raise ClaudeUnavailable("No API credential configured (set the environment variable; never paste keys in chat)")
        if self.remaining_budget() <= 0: raise UsageLimit("daily token budget reached; progress is checkpointed")
        order = [tier] + [t for t in self.cfg["fallback_order"] if t != tier]; last = None
        for t in order:
            model = self.cfg["models"][t]
            body = {"model": model, "max_tokens": self.cfg["max_tokens"], "messages": messages}
            if system: body["system"] = system
            if tools: body["tools"] = tools
            for attempt in range(self.cfg["retries"]):
                status, data, hdr = self.transport(self.messages_url, {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}, body)
                if status == 200: self._record(data.get("usage", {})); return data
                last = (status, (data.get("error") or {}).get("message", ""))
                if status in (401, 403): raise ClaudeUnavailable(f"credential rejected ({status})")
                if status == 429:
                    wait = int(hdr.get("retry-after", 0) or 0)
                    if wait > 60: raise UsageLimit(f"rate/usage limit; retry after {wait}s")
                    self.sleep(wait or 2 ** attempt); continue
                if status in (500, 502, 503, 529): self.sleep(2 ** attempt); continue
                if status == 404 or (status == 400 and "model" in last[1].lower()): break   # try next model
                raise ClaudeUnavailable(f"API error {status}: {last[1]}")
        raise ClaudeUnavailable(f"all models failed: {last}")

TOOL_DEFS = [
 {"name": "read_file", "description": "Read a text file in an approved folder", "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
 {"name": "write_file", "description": "Create/overwrite a file in the dev workspace (auto-backup)", "input_schema": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}},
 {"name": "search_files", "description": "Search file names/contents", "input_schema": {"type": "object", "properties": {"root": {"type": "string"}, "query": {"type": "string"}}, "required": ["query"]}},
 {"name": "run_command", "description": "Run an allow-listed command in the workspace (risky ones need owner approval)", "input_schema": {"type": "object", "properties": {"command": {"type": "string"}, "cwd": {"type": "string"}}, "required": ["command"]}},
]

def agent_loop(claude, executor, system, user_text, task_id, tools=None, max_steps=25, tier="routine"):
    """Run Claude with tools until it finishes. Returns (final_text, steps). Approval-required actions surface as results, not bypasses."""
    from .executor import ApprovalRequired
    from .sandbox import AccessDenied
    msgs = [{"role": "user", "content": user_text}]; tools = tools or TOOL_DEFS
    for step in range(max_steps):
        r = claude.message(msgs, system=system, tools=tools, tier=tier)
        msgs.append({"role": "assistant", "content": r["content"]})
        uses = [b for b in r["content"] if b["type"] == "tool_use"]
        if not uses: return "".join(b.get("text", "") for b in r["content"] if b["type"] == "text"), step + 1
        results = []
        for u in uses:
            i = u["input"]
            try:
                if u["name"] == "read_file": out = executor.read(i["path"])
                elif u["name"] == "write_file": out = "wrote " + executor.write(i["path"], i["content"], task_id)
                elif u["name"] == "search_files": out = "\n".join(executor.search(i.get("root", "."), i["query"]))
                elif u["name"] == "run_command": c, o = executor.run(i["command"], i.get("cwd"), task_id); out = f"exit={c}\n{o}"
                else: out = "unknown tool"
            except ApprovalRequired as e: out = f"BLOCKED: owner approval {e.approval_id} required ({e.risks}). Continue with other independent work."
            except (AccessDenied, ValueError, OSError) as e: out = f"ERROR: {e}"
            results.append({"type": "tool_result", "tool_use_id": u["id"], "content": str(out)[:20000]})
        msgs.append({"role": "user", "content": results})
    return "step limit reached; checkpoint saved", max_steps
