"""Twelve specialist agents: spec data + keyword router (English / Tamil / Tanglish)."""
import re

def A(name, resp, inp, out, tools, perms, done, kw):
    return dict(name=name, responsibilities=resp, input=inp, output=out, tools=tools, permissions=perms, completion=done, keywords=kw)

FILE_T = ["read_file", "write_file", "search_files"]
AGENTS = {
 "orchestrator": A("Chief AI Orchestrator", "Understand instruction, pick project, plan, assign agents, enforce approvals, assemble final delivery",
    "Owner instruction + project memory", "Task plan, status, final summary", FILE_T + ["run_command", "memory"], "plan+coordinate only; no direct risky actions",
    "All tasks done or blocked-with-reason; summary written", []),
 "business_manager": A("Business Manager", "Business workflows, rate/price policies (from supplied data only), operations documents",
    "Business data files, owner rules", "Workflow docs, process sheets", FILE_T, "read approved data; write to dev workspace",
    "Documents match supplied rules; open questions listed", ["business", "workflow", "process", "policy", "வணிக"]),
 "software_developer": A("Software Developer", "Build/fix code, refactor, release prep",
    "Spec + working copy", "Source changes + passing tests", FILE_T + ["run_command"], "edit working copies; allow-listed commands",
    "Tests pass; diff documented", ["code", "bug", "fix", "build", "module", "app", "system", "develop", "feature", "release", "pannu", "பிழை"]),
 "excel_pdf": A("Excel and PDF Specialist", "Generate and validate .xlsx/.pdf (quotations, reports, templates)",
    "Data + template spec", ".xlsx/.pdf files, validation log", FILE_T + ["run_command"], "write to dev workspace",
    "Files reopen cleanly; totals/formulas verified", ["excel", "xlsx", "pdf", "quotation", "quote", "invoice", "report", "template", "estimate"]),
 "database_engineer": A("Database Engineer", "Schema, migrations, queries, integrity; local/disposable DBs only",
    "Data model", "Schema, migration scripts, DB tests", FILE_T + ["run_command"], "NO production DB changes without approval",
    "Migrations apply and roll back on test DB", ["database", "postgres", "sql", "schema", "migration", "inventory", "stock", "table"]),
 "security_engineer": A("Security Engineer", "Audit, vulnerability fixes, secret scanning, hardening",
    "Codebase/config", "SECURITY_REPORT entries + fixes", FILE_T + ["run_command"], "read-only audit by default; fixes in working copy",
    "Findings logged with severity+status; fixes tested", ["security", "audit", "vulnerab", "secure", "auth", "pentest", "பாதுகாப்பு"]),
 "qa_engineer": A("QA Automation Engineer", "Unit/integration/regression/browser/install tests; report defects",
    "Code + test plan", "TEST_RESULTS entries, defect list", FILE_T + ["run_command"], "never weaken or delete tests",
    "All planned suites executed and recorded", ["test", "qa", "regression", "verify", "validate", "check"]),
 "creative_designer": A("Creative Designer", "Posters, thumbnails, layouts, brand assets (as files)",
    "Brief + brand rules", "Design files (SVG/PNG/PDF/HTML)", FILE_T, "write to dev workspace; no publishing",
    "Assets meet brief; sizes/formats correct", ["design", "poster", "thumbnail", "logo", "banner", "creative", "layout"]),
 "marketing": A("Digital Marketing Agent", "Content calendars, captions, campaign prep (drafts only; publishing needs approval)",
    "Brief, audience, dates", "Calendar, drafts, schedules", FILE_T, "drafts only; NO external publishing/sending",
    "Calendar covers period; every post marked 'draft - approval pending'", ["content", "calendar", "social", "marketing", "campaign", "ministry", "post", "youtube", "instagram"]),
 "research": A("Research Agent", "Gather and cite information from supplied files/approved sources",
    "Question + sources", "Cited brief; unknowns listed", FILE_T, "read approved sources; no fabrication",
    "Every claim sourced or flagged unverified", ["research", "compare", "study", "find out", "analysis", "analyse"]),
 "finance": A("Finance and Accounts Agent", "GST/tax calculations, billing documents, ledgers from supplied data (no payments)",
    "Transactions, rates supplied by owner", "Calculations, statements, bills", FILE_T + ["run_command"], "NO financial transactions; calculations only",
    "Totals reconcile; rates traceable to owner input", ["gst", "tax", "finance", "account", "billing", "bill", "ledger", "price", "pricing", "rate"]),
 "project_manager": A("Project and Delivery Manager", "Track tasks, blockers, approvals; package and document deliverables",
    "Task store", "Dashboard data, delivery ZIP + checksum, completion report", FILE_T + ["run_command"], "package in dev workspace; no deployment",
    "Deliverables listed with checksums; pending approvals listed", ["deliver", "package", "zip", "status", "progress", "plan", "handover"]),
}
# Tanglish/Tamil cues that map to agents
CUES = {"audit": "security_engineer", "bugs": "software_developer", "inventory": "database_engineer", "content": "marketing",
        "quotation": "excel_pdf", "வடிவமை": "creative_designer"}
DEPENDS = {"qa_engineer": ["software_developer", "excel_pdf", "database_engineer"], "project_manager": ["*"], "security_engineer": []}

def route(instruction):
    """Return ordered unique agent ids for an instruction; always ends with qa (if building) and project_manager."""
    t = instruction.lower(); scores = {}
    for aid, a in AGENTS.items():
        s = sum(1 for k in a["keywords"] if k and k in t)
        if s: scores[aid] = s
    chosen = sorted(scores, key=lambda x: -scores[x])[:4] or ["software_developer"]
    if any(a in chosen for a in ("software_developer", "excel_pdf", "database_engineer")) and "qa_engineer" not in chosen: chosen.append("qa_engineer")
    if "project_manager" not in chosen: chosen.append("project_manager")
    return chosen

def stages(agent_ids):
    """Group into stages: independent agents run in parallel within a stage; dependents wait (sequential)."""
    first = [a for a in agent_ids if a not in ("qa_engineer", "project_manager")]
    out = [first] if first else []
    if "qa_engineer" in agent_ids: out.append(["qa_engineer"])
    if "project_manager" in agent_ids: out.append(["project_manager"])
    return out
