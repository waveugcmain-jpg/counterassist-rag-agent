"""Visual layer for the Streamlit app: CSS + small HTML helpers (kept apart from app logic)."""
from __future__ import annotations

import html
import re

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, .stButton button, input, textarea, select {
  font-family: 'Plus Jakarta Sans', system-ui, sans-serif !important; }
#MainMenu, footer, [data-testid="stToolbar"] [data-testid="stToolbarActions"] {visibility: hidden;}
:root { --g9:#0b3d2a; --g7:#0f7a4a; --g6:#12924f; --g5:#22a75f; --g2:#bfe8cf; --g1:#e9f7ef; --g0:#f4fbf7;
        --ink:#101828; --muted:#667085; --line:#eaecf0; --bg:#f3f4f6; }
.stApp {background-color: var(--bg);
  background-image: linear-gradient(rgba(16,24,40,.035) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(16,24,40,.035) 1px, transparent 1px);
  background-size: 56px 56px;}
.block-container {padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1420px;}

/* sidebar: premium white rail */
section[data-testid="stSidebar"] > div {padding-top:.4rem;}
[data-testid="stSidebarHeader"] {padding:1.1rem 1.1rem .4rem 1.1rem;}
[data-testid="stSidebarHeader"] img {height:44px !important; max-width:220px;}
[data-testid="stSidebarNav"] {padding:0 .55rem;}
[data-testid="stNavSectionHeader"] {font-size:.66rem !important; font-weight:800 !important; letter-spacing:1px;
  text-transform:uppercase; color:#98a2b3 !important; padding:14px 12px 6px 12px !important;}
[data-testid="stNavSectionHeader"] * {color:#98a2b3 !important;}
[data-testid="stSidebarNav"] a {padding:4px 12px !important; min-height:38px; border-radius:12px !important; margin:2px 0 !important;
  border:1px solid transparent; transition:all .15s;}
[data-testid="stSidebarNav"] a:hover {background:#f9fafb; border-color:var(--line);}
[data-testid="stSidebarNav"] a span {font-weight:600; color:#475467 !important; font-size:.88rem;}
[data-testid="stSidebarNav"] a [data-testid="stIconMaterial"] {color:#98a2b3 !important;}
[data-testid="stSidebarNav"] a[aria-current="page"] [data-testid="stIconMaterial"] {color:var(--g6) !important;}
[data-testid="stSidebarNav"] a[aria-current="page"] {background:var(--g1) !important; border-color:var(--g2);
  box-shadow:inset 3px 0 0 var(--g6);}
[data-testid="stSidebarUserContent"] {padding:.6rem 1rem 1.2rem 1rem;}
.sb-card {background:linear-gradient(160deg,#0f7a4a 0%,#12924f 55%,#22a75f 100%); border-radius:18px; padding:14px;
  color:#fff; box-shadow:0 10px 24px rgba(18,146,79,.28); margin:6px 0 10px 0; position:relative; overflow:hidden;}
.sb-card:after {content:"✈"; position:absolute; right:-6px; top:-14px; font-size:5.2rem; opacity:.09; transform:rotate(-18deg);}
.sb-card * {color:#fff !important;}
.sb-user {display:flex; align-items:center; gap:10px;}
.sb-user .av {width:38px; height:38px; border-radius:12px; background:rgba(255,255,255,.2); display:flex;
  align-items:center; justify-content:center; font-weight:800; font-size:.85rem; border:1px solid rgba(255,255,255,.35);}
.sb-user .nm {font-weight:700; font-size:.86rem;} .sb-user .rl {font-size:.72rem; opacity:.85;}
.sb-user .dot {width:9px; height:9px; border-radius:50%; background:#a6f4c5; margin-left:auto; box-shadow:0 0 0 3px rgba(166,244,197,.3);}
.sb-stats {display:grid; grid-template-columns:repeat(3,1fr); gap:6px; margin-top:12px;}
.sb-stats > div {background:rgba(255,255,255,.14); border-radius:12px; padding:7px 4px; text-align:center;}
.sb-stats b {display:block; font-size:1.05rem; font-weight:800;} .sb-stats span {font-size:.64rem; opacity:.85;}
.sb-sys {border:1px solid var(--line); border-radius:16px; padding:12px 14px; margin-top:10px; background:#fcfcfd;}
.sb-sys .h {font-size:.66rem; font-weight:800; letter-spacing:1px; color:#98a2b3 !important; text-transform:uppercase; margin-bottom:6px;}
.sb-sys .r {display:flex; justify-content:space-between; gap:8px; font-size:.74rem; padding:4px 0; border-bottom:1px dashed var(--line);}
.sb-sys .r:last-of-type {border-bottom:none;}
.sb-sys .r span {color:#667085 !important;} .sb-sys .r b {color:#101828 !important; font-weight:700; text-align:right;}
.sb-sys .ft {font-size:.66rem; color:#98a2b3 !important; margin-top:6px;}
section[data-testid="stSidebar"] {background:#fff; border-right:1px solid var(--line);}
section[data-testid="stSidebar"] * {color:#344054;}
[data-testid="stSidebarNav"] a {border-radius:10px; margin:1px 0;}
[data-testid="stSidebarNav"] a[aria-current="page"] {background:var(--g1);}
[data-testid="stSidebarNav"] a[aria-current="page"] span {color:var(--g7) !important; font-weight:700;}
[data-testid="stSidebarNavSeparator"] {border-color:var(--line);}
section[data-testid="stSidebar"] .stButton button[kind="primary"] {background:#101828; border-color:#101828; color:#fff !important;}
section[data-testid="stSidebar"] .stButton button[kind="primary"] * {color:#fff !important;}
section[data-testid="stSidebar"] .stButton button[kind="primary"]:hover {background:#1d2939;}

/* buttons & inputs */
.stButton button, .stFormSubmitButton button {border-radius:12px; border:1px solid var(--line); background:#fff;
  color:var(--ink); font-weight:600; min-height:42px; box-shadow:0 1px 2px rgba(16,24,40,.04); transition:all .15s;}
.stButton button:hover, .stFormSubmitButton button:hover {border-color:var(--g5); color:var(--g7); background:var(--g0);}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primaryFormSubmit"] {
  background:var(--g6); border-color:var(--g6); color:#fff;}
.stButton button[kind="primary"]:hover, .stFormSubmitButton button[kind="primaryFormSubmit"]:hover {background:var(--g7); color:#fff;}
.stTextInput input, [data-baseweb="select"] > div {border-radius:12px !important; background:#fff;}
[data-testid="stChatInput"] {border-radius:16px; border:1px solid var(--line); background:#fff;
  box-shadow:0 4px 14px rgba(16,24,40,.06);}
[data-testid="stChatInput"] button {background:var(--g6) !important; border-radius:10px;}
[data-testid="stChatInput"] button svg {fill:#fff; color:#fff;}
div[data-testid="stChatMessage"] {background:#fff; border:1px solid var(--line); border-radius:18px;
  padding:14px 18px; box-shadow:0 2px 8px rgba(16,24,40,.04); margin-bottom:10px;}
[data-testid="stExpander"] details {border-radius:14px; border:1px solid var(--line); background:#fff;}

/* top bar: white card, airline style */
.ca-topbar {display:flex; align-items:center; justify-content:space-between; gap:16px; background:#fff;
  border:1px solid var(--line); padding:18px 22px; border-radius:20px; margin-bottom:16px;
  box-shadow:0 2px 10px rgba(16,24,40,.05); position:relative; overflow:hidden;}
.ca-topbar:before {content:""; position:absolute; left:0; top:0; bottom:0; width:6px; background:linear-gradient(180deg,var(--g5),var(--g7));}
.ca-topbar .brand {display:flex; align-items:center; gap:14px;}
.ca-topbar .logo {width:44px; height:44px; border-radius:14px; background:var(--g6); color:#fff; display:flex;
  align-items:center; justify-content:center; font-size:1.3rem; box-shadow:0 6px 14px rgba(18,146,79,.3);}
.ca-topbar h1 {font-size:1.3rem; margin:0; padding:0; color:var(--ink); font-weight:800; letter-spacing:-.2px;}
.ca-topbar .sub {font-size:.82rem; color:var(--muted); margin-top:2px;}
.ca-chips {display:flex; gap:6px; flex-wrap:wrap; justify-content:flex-end;}
.ca-chip {background:#f9fafb; border:1px solid var(--line); color:#344054; padding:4px 11px; border-radius:999px;
  font-size:.74rem; font-weight:600; white-space:nowrap;}
.ca-chip.live {background:var(--g1); border-color:var(--g2); color:var(--g7);}

/* cards */
.ca-card {background:#fff; border:1px solid var(--line); border-radius:18px; padding:16px 18px; margin-bottom:12px;
  box-shadow:0 2px 10px rgba(16,24,40,.05);}
.ca-card h4 {margin:0 0 10px 0; padding:0; font-size:.92rem; color:var(--ink); font-weight:700; display:flex;
  justify-content:space-between; align-items:center;}
.ca-kv {display:grid; grid-template-columns:1fr 1fr; gap:8px; font-size:.86rem;}
.ca-kv > div {background:#f9fafb; border-radius:12px; padding:8px 10px;}
.ca-kv .k {color:var(--muted); font-size:.7rem; font-weight:500;}
.ca-kv .v {font-weight:700; color:var(--ink);}
.ca-route {font-size:1.35rem; font-weight:800; color:var(--ink);}
.ca-muted {color:var(--muted); font-size:.8rem;}
.ca-pill {display:inline-block; background:var(--g1); color:var(--g7); border-radius:999px; padding:3px 10px;
  font-size:.72rem; font-weight:700;}

/* boarding-pass style booking card */
.ca-pass {background:#fff; border:1px solid var(--line); border-radius:20px; margin-bottom:12px; overflow:hidden;
  box-shadow:0 4px 16px rgba(16,24,40,.07);}
.ca-pass .top {padding:16px 18px 12px 18px;}
.ca-pass .hd {display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;}
.ca-pass .air {display:flex; gap:8px; align-items:center; font-weight:700; font-size:.85rem; color:var(--ink);}
.ca-pass .air i {width:22px; height:22px; border-radius:50%; background:var(--g6); display:inline-block;}
.ca-pass .legs {display:flex; justify-content:space-between; align-items:center;}
.ca-pass .code {font-size:1.9rem; font-weight:800; color:var(--ink); line-height:1;}
.ca-pass .mid {flex:1; margin:0 12px; text-align:center; color:var(--muted); font-size:.7rem;}
.ca-pass .mid .ln {border-top:2px dashed #d0d5dd; position:relative; margin:12px 0 10px 0;}
.ca-pass .mid .ln span {position:absolute; left:50%; top:-12px; transform:translateX(-50%); background:#fff;
  padding:0 6px; color:var(--g6); font-size:1rem;}
.ca-pass .tear {border-top:2px dashed var(--line); position:relative; margin:0 14px;}
.ca-pass .tear:before, .ca-pass .tear:after {content:""; position:absolute; top:-11px; width:20px; height:20px;
  border-radius:50%; background:var(--bg); border:1px solid var(--line);}
.ca-pass .tear:before {left:-26px;} .ca-pass .tear:after {right:-26px;}
.ca-pass .bot {padding:14px 18px 16px 18px;}
.ca-pass .name {font-weight:800; font-size:1.02rem; color:var(--ink);}

/* gauge (credit guard) */
.ca-gauge {text-align:center; margin:-4px 0 4px 0;}
.ca-gauge .n {font-size:1.7rem; font-weight:800; color:var(--ink); margin-top:-46px;}
.ca-gauge .l {font-size:.72rem; color:var(--muted);}
.ca-bar {height:8px; background:#f2f4f7; border-radius:99px; overflow:hidden; margin:4px 0 8px 0;}
.ca-bar > div {height:100%; background:var(--g5); border-radius:99px;}
.ca-row {display:flex; justify-content:space-between; font-size:.78rem; color:#475467;}
.ca-row b {color:var(--ink);}

/* status / verdict banners */
.ca-banner {border-radius:14px; padding:12px 14px; margin:2px 0 12px 0; display:flex; gap:12px; align-items:flex-start;}
.ca-banner .tag {font-weight:800; font-size:.68rem; letter-spacing:.6px; padding:4px 10px; border-radius:999px;
  color:#fff; white-space:nowrap; margin-top:1px;}
.ca-banner .msg {font-weight:700; font-size:1rem; color:var(--ink); line-height:1.4;}
.ca-banner .det {font-size:.78rem; color:#475467; margin-top:3px;}
.v-green {background:var(--g1); border:1px solid var(--g2);} .v-green .tag {background:var(--g6);}
.v-red {background:#fef3f2; border:1px solid #fecdca;} .v-red .tag {background:#d92d20;}
.v-amber {background:#fffaeb; border:1px solid #fedf89;} .v-amber .tag {background:#dc6803;}
.v-blue {background:#f0f9ff; border:1px solid #b9e6fe;} .v-blue .tag {background:#0086c9;}
.v-gray {background:#f9fafb; border:1px solid var(--line);} .v-gray .tag {background:#667085;}
.v-purple {background:#f4f3ff; border:1px solid #d9d6fe;} .v-purple .tag {background:#6938ef;}

/* answer sections */
.ca-sec {background:#fcfcfd; border:1px solid #f2f4f7; border-left:4px solid #d0d5dd; border-radius:12px;
  padding:10px 14px 6px 14px; margin:8px 0 10px 0;}
.ca-sec .t {font-size:.72rem; font-weight:800; letter-spacing:.7px; text-transform:uppercase; color:#344054; margin-bottom:4px;}
.ca-sec.answer {border-left-color:var(--g6);} .ca-sec.steps {border-left-color:#0086c9;}
.ca-sec.fees {border-left-color:#dc6803;} .ca-sec.next {border-left-color:#6938ef;}
.ca-say {background:var(--g0); border:1px solid var(--g1); border-radius:14px; padding:12px 16px; color:var(--ink); margin:6px 0 8px 0;}
.ca-say b {font-size:.7rem; letter-spacing:.6px; color:var(--g7); display:block; margin-bottom:3px;}
.cite {display:inline-block; background:var(--g1); color:var(--g7); border-radius:999px; font-size:.66rem;
  padding:1px 8px; margin-left:3px; font-weight:700; font-style:normal; white-space:nowrap; vertical-align:1px;}
.ca-src {display:flex; gap:8px; align-items:center; font-size:.8rem; padding:6px 0; border-bottom:1px dashed var(--line);}
.ca-src:last-child {border-bottom:none;}
.auth {font-size:.62rem; font-weight:800; padding:2px 7px; border-radius:999px; letter-spacing:.4px;}
.auth.REG {background:#fee4e2; color:#b42318;} .auth.AIR {background:var(--g1); color:var(--g7);} .auth.SOP {background:#f0f9ff; color:#026aa2;}
.ca-ticket {background:#fffaeb; border:1px solid #fedf89; border-radius:14px; padding:12px 14px; font-size:.85rem; margin:6px 0;}
.ca-ticket .id {font-family:ui-monospace,monospace; font-weight:700; color:#b54708;}
.ssr {display:inline-block; background:var(--g1); color:var(--g7); border-radius:999px; font-size:.7rem; font-weight:800;
  padding:2px 9px; margin:2px 4px 2px 0;}
.ca-applied {font-size:.74rem; color:var(--g7); background:var(--g1); border-radius:999px; padding:3px 11px; display:inline-block; margin-bottom:8px; font-weight:600;}
.ca-empty {text-align:center; padding:34px 10px 14px 10px; color:var(--muted);}
.ca-empty .ic {width:56px; height:56px; margin:0 auto 12px auto; border-radius:18px; background:var(--g1); color:var(--g6);
  display:flex; align-items:center; justify-content:center; font-size:1.6rem;}
.ca-empty .big {font-size:1.25rem; font-weight:800; color:var(--ink); margin-bottom:4px;}
.ca-metric {background:#fff; border:1px solid var(--line); border-radius:18px; padding:14px 16px; box-shadow:0 2px 10px rgba(16,24,40,.05);}
.ca-metric .n {font-size:1.6rem; font-weight:800; color:var(--ink);} .ca-metric .l {font-size:.75rem; color:var(--muted);}
.ca-sec .t {display:flex; align-items:center; gap:8px;}
.ca-sec .si {width:24px; height:24px; border-radius:8px; background:#f2f4f7; display:inline-flex; align-items:center;
  justify-content:center; font-size:.8rem;}
.ca-list {margin:4px 0 6px 0; padding-left:20px; font-size:.9rem; color:#344054; line-height:1.55;}
.ca-list li {margin:3px 0; padding-left:2px;}
ol.ca-list li::marker {color:var(--g6); font-weight:800;}
ul.ca-list li::marker {color:var(--g5);}
.ca-sec p {font-size:.9rem; color:#344054; margin:4px 0;}
.ca-verdict {display:flex; gap:14px; align-items:center; border-radius:18px; padding:16px 18px; margin-bottom:12px;}
.ca-verdict .ic {width:46px; height:46px; border-radius:14px; display:flex; align-items:center; justify-content:center;
  font-size:1.3rem; color:#fff; flex-shrink:0;}
.ca-verdict .tag {font-size:.68rem; font-weight:800; letter-spacing:.8px; background:none !important; padding:0 !important;}
.ca-verdict .msg {font-size:1.08rem; font-weight:700; color:var(--ink); line-height:1.4; margin-top:2px;}
.ca-verdict.v-green .ic {background:var(--g6);} .ca-verdict.v-green .tag {color:var(--g7);}
.ca-verdict.v-red .ic {background:#d92d20;} .ca-verdict.v-red .tag {color:#b42318;}
.ca-verdict.v-amber .ic {background:#dc6803;} .ca-verdict.v-amber .tag {color:#b54708;}
.ca-verdict.v-blue .ic {background:#0086c9;} .ca-verdict.v-blue .tag {color:#026aa2;}
.ca-verdict.v-gray .ic {background:#667085;} .ca-verdict.v-gray .tag {color:#475467;}
.ca-verdict.v-purple .ic {background:#6938ef;} .ca-verdict.v-purple .tag {color:#5925dc;}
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
    return (f'<div class="ca-topbar"><div class="brand"><div class="logo">✈</div><div><h1>{html.escape(title)}</h1>'
            f'<div class="sub">{html.escape(sub)}</div></div></div><div class="ca-chips">{c}</div></div>')


def gauge(pct: float, big: str, label: str) -> str:
    """Semicircle gauge (SVG) like the dashboard reference."""
    pct = max(0.0, min(1.0, pct))
    import math
    a = math.pi * (1 - pct)
    x, y = 100 + 80 * math.cos(a), 95 - 80 * math.sin(a)
    arc = (f'<path d="M20 95 A80 80 0 {1 if pct > 1 else 0} 1 {x:.1f} {y:.1f}" stroke="#12924f" stroke-width="16" '
           f'fill="none" stroke-linecap="round"/>' if pct > 0.001 else "")
    return (f'<div class="ca-gauge"><svg viewBox="0 0 200 105" width="100%" style="max-width:230px">'
            f'<path d="M20 95 A80 80 0 0 1 180 95" stroke="#d6f2e1" stroke-width="16" fill="none" stroke-linecap="round"/>'
            f'{arc}</svg><div class="n">{html.escape(big)}</div><div class="l">{html.escape(label)}</div></div>')


_BOLD = re.compile(r"\*\*(.+?)\*\*")


def md_block(text: str) -> str:
    """Tiny markdown -> HTML for answer sections (bullets, numbered steps, bold, citation pills)."""
    out, mode = [], None
    for raw in text.strip().splitlines():
        line = raw.strip()
        if not line:
            continue
        m_ol = re.match(r"^\d+[.)]\s+(.*)", line)
        m_ul = re.match(r"^[-*•]\s+(.*)", line)
        want = "ol" if m_ol else "ul" if m_ul else None
        if want != mode:
            if mode:
                out.append(f"</{mode}>")
            if want:
                out.append(f'<{want} class="ca-list">')
            mode = want
        body = (m_ol or m_ul).group(1) if want else line
        body = _BOLD.sub(r"<b>\1</b>", md_with_cites(body))
        out.append(f"<li>{body}</li>" if want else f"<p>{body}</p>")
    if mode:
        out.append(f"</{mode}>")
    return "".join(out)


def section_card(cls: str, icon: str, title: str, body_md: str) -> str:
    return (f'<div class="ca-sec {cls}"><div class="t"><span class="si">{icon}</span>{html.escape(title)}</div>'
            f'{md_block(body_md)}</div>')


VERDICT_ICON = {"v-green": "✓", "v-red": "✕", "v-amber": "!", "v-blue": "i", "v-gray": "–", "v-purple": "⛨"}


def verdict(cls: str, tag: str, msg_html: str, detail: str = "") -> str:
    d = f'<div class="ca-muted" style="margin-top:3px">{detail}</div>' if detail else ""
    return (f'<div class="ca-verdict {cls}"><div class="ic">{VERDICT_ICON.get(cls, "i")}</div>'
            f'<div><div class="tag">{html.escape(tag)}</div><div class="msg">{msg_html}</div>{d}</div></div>')
