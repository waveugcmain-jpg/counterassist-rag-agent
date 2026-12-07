"""Visual layer for the Streamlit app: CSS + small HTML helpers (kept apart from app logic)."""
from __future__ import annotations

import html
import re

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stButton button, input, textarea { font-family: 'Inter', system-ui, sans-serif !important; }
#MainMenu, footer, [data-testid="stToolbar"] [data-testid="stToolbarActions"] {visibility: hidden;}
.block-container {padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1400px;}
:root { --ca-navy:#0b2545; --ca-blue:#1d4ed8; --ca-line:#e5e7eb; --ca-muted:#64748b; --ca-bg:#f8fafc; }

/* top bar */
.ca-topbar {display:flex; align-items:center; justify-content:space-between; gap:12px;
  background:linear-gradient(90deg,#0b2545 0%,#13315c 60%,#1d4ed8 100%); color:#fff;
  padding:14px 20px; border-radius:14px; margin-bottom:14px;}
.ca-topbar h1 {font-size:1.25rem; margin:0; color:#fff; font-weight:700; letter-spacing:.2px;}
.ca-topbar .sub {font-size:.82rem; opacity:.85; margin-top:2px;}
.ca-chips {display:flex; gap:6px; flex-wrap:wrap; justify-content:flex-end;}
.ca-chip {background:rgba(255,255,255,.14); border:1px solid rgba(255,255,255,.25); color:#fff;
  padding:3px 10px; border-radius:999px; font-size:.74rem; white-space:nowrap;}
.ca-chip.live {background:#16a34a; border-color:#16a34a;}

/* cards */
.ca-card {background:#fff; border:1px solid var(--ca-line); border-radius:12px; padding:14px 16px; margin-bottom:10px;}
.ca-card h4 {margin:0 0 8px 0; font-size:.8rem; text-transform:uppercase; letter-spacing:.6px; color:var(--ca-muted); font-weight:600;}
.ca-kv {display:grid; grid-template-columns: 1fr 1fr; gap:6px 14px; font-size:.86rem;}
.ca-kv .k {color:var(--ca-muted); font-size:.72rem; text-transform:uppercase; letter-spacing:.4px;}
.ca-kv .v {font-weight:600; color:#0f172a;}
.ca-route {font-size:1.35rem; font-weight:700; color:var(--ca-navy); letter-spacing:.5px;}
.ca-muted {color:var(--ca-muted); font-size:.8rem;}

/* status / verdict banners */
.ca-banner {border-radius:10px; padding:10px 14px; margin:2px 0 10px 0; display:flex; gap:10px; align-items:flex-start;}
.ca-banner .tag {font-weight:700; font-size:.72rem; letter-spacing:.6px; padding:3px 8px; border-radius:6px; color:#fff; white-space:nowrap; margin-top:2px;}
.ca-banner .msg {font-weight:600; font-size:.98rem; color:#0f172a; line-height:1.35;}
.ca-banner .det {font-size:.78rem; color:#475569; margin-top:3px;}
.v-green {background:#ecfdf5; border:1px solid #a7f3d0;} .v-green .tag {background:#059669;}
.v-red {background:#fef2f2; border:1px solid #fecaca;} .v-red .tag {background:#dc2626;}
.v-amber {background:#fffbeb; border:1px solid #fde68a;} .v-amber .tag {background:#d97706;}
.v-blue {background:#eff6ff; border:1px solid #bfdbfe;} .v-blue .tag {background:#2563eb;}
.v-gray {background:#f8fafc; border:1px solid #e2e8f0;} .v-gray .tag {background:#64748b;}
.v-purple {background:#f5f3ff; border:1px solid #ddd6fe;} .v-purple .tag {background:#7c3aed;}

/* answer sections */
.ca-sec {border-left:3px solid #cbd5e1; padding:4px 0 2px 12px; margin:8px 0 10px 0;}
.ca-sec .t {font-size:.74rem; font-weight:700; letter-spacing:.6px; text-transform:uppercase; color:#334155; margin-bottom:4px;}
.ca-sec.steps {border-color:#2563eb;} .ca-sec.fees {border-color:#d97706;} .ca-sec.next {border-color:#7c3aed;}
.ca-sec.answer {border-color:#059669;}
.ca-say {background:#f1f5f9; border-radius:10px; padding:10px 14px; font-style:italic; color:#0f172a; margin:6px 0 8px 0;}
.ca-say b {font-style:normal; font-size:.72rem; letter-spacing:.6px; color:#475569; display:block; margin-bottom:3px;}
.cite {display:inline-block; background:#eef2ff; color:#3730a3; border:1px solid #c7d2fe; border-radius:6px;
  font-size:.68rem; padding:0 6px; margin-left:3px; font-weight:600; font-style:normal; white-space:nowrap; vertical-align:1px;}
.ca-src {display:flex; gap:8px; align-items:center; font-size:.8rem; padding:5px 0; border-bottom:1px dashed #e2e8f0;}
.ca-src:last-child {border-bottom:none;}
.auth {font-size:.62rem; font-weight:700; padding:1px 6px; border-radius:5px; letter-spacing:.4px;}
.auth.REG {background:#fee2e2; color:#991b1b;} .auth.AIR {background:#dbeafe; color:#1e40af;} .auth.SOP {background:#e0e7ff; color:#3730a3;}
.ca-ticket {background:#fff7ed; border:1px solid #fed7aa; border-radius:10px; padding:10px 14px; font-size:.85rem; margin:6px 0;}
.ca-ticket .id {font-family:ui-monospace,monospace; font-weight:700; color:#9a3412;}
.ssr {display:inline-block; background:#f5f3ff; color:#5b21b6; border:1px solid #ddd6fe; border-radius:6px; font-size:.72rem; font-weight:700; padding:1px 7px; margin:2px 4px 2px 0;}
.ca-applied {font-size:.74rem; color:#1e40af; background:#eff6ff; border:1px solid #bfdbfe; border-radius:999px; padding:2px 10px; display:inline-block; margin-bottom:6px;}
.ca-empty {text-align:center; padding:26px 10px 8px 10px; color:var(--ca-muted);}
.ca-empty .big {font-size:1.05rem; font-weight:600; color:#0f172a;}
.ca-metric {background:#fff; border:1px solid var(--ca-line); border-radius:12px; padding:12px 14px;}
.ca-metric .n {font-size:1.5rem; font-weight:700; color:var(--ca-navy);} .ca-metric .l {font-size:.75rem; color:var(--ca-muted); text-transform:uppercase; letter-spacing:.5px;}
section[data-testid="stSidebar"] {background:#0b2545;}
section[data-testid="stSidebar"] * {color:#e2e8f0;}
section[data-testid="stSidebar"] .stButton button {background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.2);}
div[data-testid="stChatMessage"] {background:transparent;}
.stButton button {border-radius:9px;}
</style>
"""

VERDICT_STYLE = {
    "ALLOWED": ("v-green", "ALLOWED"), "NOT ALLOWED": ("v-red", "NOT ALLOWED"),
    "CONDITIONAL": ("v-amber", "CONDITIONAL"), "ACTION REQUIRED": ("v-amber", "ACTION REQUIRED"),
    "INFO": ("v-blue", "INFO"), "CONFLICT": ("v-red", "CONFLICT"),
}
KIND_STYLE = {
    "idk": ("v-red", "SUPERVISOR", "Not covered by the documents. A supervisor ticket was raised."),
    "out_of_scope": ("v-gray", "OUT OF SCOPE", ""),
    "guardrail": ("v-purple", "BLOCKED", ""),
    "clarify": ("v-blue", "NEED DETAIL", ""),
    "handoff": ("v-amber", "HANDOFF", ""),
    "error": ("v-red", "ERROR", ""),
}
SECTION_CLASS = {"answer": "answer", "counter steps": "steps", "fees & limits": "fees", "next steps": "next"}
STATUS_STYLE = {"ok": "v-green", "warn": "v-amber", "closed": "v-red", "early": "v-blue"}
STATUS_TAG = {"ok": "OPEN", "warn": "CLOSING", "closed": "CLOSED", "early": "NOT OPEN"}

CITE_RE = re.compile(r"\[([^\[\]]+?)\.pdf,\s*p\.?\s*([\d\-–]+)\]")


def short_doc(name: str) -> str:
    n = re.sub(r"(_SYNTHETIC)?(\.pdf)?$", "", name).replace("_", " ")
    n = n.replace("DGCA CAR ", "DGCA ").replace("SkyBharat ", "SB ").replace(" 2025", "")
    return n


def authority_tag(authority: str) -> str:
    a = (authority or "").upper()
    cls, lab = ("REG", "REGULATOR") if "REG" in a else ("SOP", "SOP") if "SOP" in a else ("AIR", "AIRLINE")
    return f'<span class="auth {cls}">{lab}</span>'


def md_with_cites(text: str) -> str:
    """Escape model text and turn [doc.pdf, p.N] tags into compact pills."""
    t = html.escape(text, quote=False)
    return CITE_RE.sub(lambda m: f'<span class="cite">{html.escape(short_doc(m.group(1)))} · p.{m.group(2)}</span>', t)


def banner(cls: str, tag: str, msg: str, detail: str = "") -> str:
    d = f'<div class="det">{detail}</div>' if detail else ""
    return f'<div class="ca-banner {cls}"><span class="tag">{tag}</span><div><div class="msg">{msg}</div>{d}</div></div>'


def topbar(title: str, sub: str, chips: list[tuple[str, bool]]) -> str:
    c = "".join(f'<span class="ca-chip{" live" if live else ""}">{html.escape(x)}</span>' for x, live in chips)
    return (f'<div class="ca-topbar"><div><h1>{html.escape(title)}</h1><div class="sub">{html.escape(sub)}</div></div>'
            f'<div class="ca-chips">{c}</div></div>')
