"""Streamlit UI for CounterAssist.   Run:  streamlit run app.py

Layout
- Counter Console: passenger lookup (PNR / flight / boarding-pass scan) + structured, cited answers.
- Supervisor Tickets.
- Project report pages (problem, process maps, agent design, architecture, KB, evaluation, demo, integrations).

Memory: the agent (and its last-5-turn history) lives in st.session_state, i.e. in RAM for this
browser session only. "New session" wipes it.
"""
import html
import time
from datetime import datetime
import json
import re

import streamlit as st

import config
import dcs
import ratelimit as rl
import ui_style as ui
from agent import AgentResult, CounterAgent, parse_answer
import precedents as prc

st.set_page_config(page_title="CounterAssist | SkyBharat", page_icon="🧳", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown(ui.CSS, unsafe_allow_html=True)
st.markdown(ui.WIDGET_CSS, unsafe_allow_html=True)
ROOT = config.ROOT


@st.cache_resource
def _budget() -> rl.GlobalBudget:
    return rl.GlobalBudget()  # shared by every visitor of this server process


def _kb_fingerprint() -> str:
    import hashlib
    h = hashlib.sha256()
    for pdf in sorted(config.KB_DIR.glob("*.pdf")):
        h.update(pdf.name.encode()); h.update(pdf.read_bytes())
    return h.hexdigest()


def _warm():
    if not list(config.KB_DIR.glob("*.pdf")):
        import runpy
        runpy.run_path(str(config.ROOT / "kb_builder" / "make_synthetic_kb.py"), run_name="__main__")
    return _warm_index(_kb_fingerprint())  # cache key = PDF fingerprint, so changed policies re-index


@st.cache_resource(show_spinner="Preparing knowledge base (first start builds the index, ~1 min)...")
def _warm_index(fp: str):
    from rag import get_embeddings, get_vectorstore
    get_embeddings()
    fp_file = config.CHROMA_DIR / "kb_fingerprint.txt"
    try:
        store = get_vectorstore()
        stale = store._collection.count() == 0 or not fp_file.exists() or fp_file.read_text() != fp
    except Exception:
        store, stale = None, True
    if stale:
        import ingest
        if store is not None:
            try:
                store.delete_collection()
            except Exception:
                pass
        ingest.main(rebuild=False)
        config.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        fp_file.write_text(fp)
    return True


@st.cache_resource
def _precedents() -> prc.PrecedentBook:
    return prc.PrecedentBook()  # shared by every session: one supervisor ruling teaches every counter


@st.cache_resource
def _provider():
    return dcs.get_provider()


# Optional access gate (set APP_PASSWORD in .env or Streamlit secrets)
import os as _os
_pw = _os.getenv("APP_PASSWORD", "")
if _pw and not st.session_state.get("authed"):
    st.title("CounterAssist")
    entered = st.text_input("Access code", type="password")
    if entered == _pw:
        st.session_state.authed = True
        st.rerun()
    elif entered:
        st.error("Wrong access code.")
    st.stop()


def get_agent() -> CounterAgent:
    if "agent" not in st.session_state:
        _warm()
        st.session_state.agent = CounterAgent(precedents=_precedents())
        st.session_state.turns = []
    return st.session_state.agent


def _read(rel):
    p = ROOT / rel
    return p.read_text(encoding="utf-8") if p.exists() else f"_{rel} not found_"


# ====================================================================== answer rendering
SECTION_ICON = {"answer": "📋", "counter steps": "✅", "fees & limits": "💰", "next steps": "➡️"}


def render_result(r, applied: str = "", idx: int = 0):
    if applied:
        st.markdown(f'<span class="ca-applied">Applied to passenger · {html.escape(applied)}</span>', unsafe_allow_html=True)
    p = parse_answer(r.text) if r.kind in ("answer", "conflict", "handoff") else {"verdict": "", "sections": []}

    if p["verdict"]:
        cls, tag = ui.VERDICT_STYLE.get(p["verdict"], ("v-blue", p["verdict"]))
        st.markdown(ui.verdict(cls, tag, ui.md_with_cites(p["headline"])), unsafe_allow_html=True)
        trace_bar(r)
        secs = {t.lower(): (t, body) for t, body in p["sections"]}
        loose = [body for t, body in p["sections"] if not t]
        if loose:
            st.markdown(ui.section_card("answer", "≡", "Answer", "\n".join(loose)), unsafe_allow_html=True)
        if "answer" in secs:
            st.markdown(ui.section_card("answer", "✓", *secs["answer"]), unsafe_allow_html=True)
        pair = [k for k in ("counter steps", "fees & limits") if k in secs]
        if pair:
            cols = st.columns([1.25, 1] if len(pair) == 2 else [1], gap="small")
            for col, k in zip(cols, pair):
                with col:
                    if k == "counter steps":
                        checklist(secs[k][1], idx)
                    else:
                        st.markdown(ui.section_card(ui.SECTION_CLASS[k], SECTION_ICON.get(k, "•"), *secs[k]), unsafe_allow_html=True)
        if "next steps" in secs:
            st.markdown(ui.section_card("next", SECTION_ICON.get("next steps", "→"), *secs["next steps"]), unsafe_allow_html=True)
        for k, (t, body) in secs.items():
            if k.startswith("tell the passenger"):
                st.markdown(f'<div class="ca-say"><b>💬 SAY TO THE PASSENGER</b>{ui.md_with_cites(body.strip().strip(chr(34)))}</div>',
                            unsafe_allow_html=True)
            elif k not in ("answer", "counter steps", "fees & limits", "next steps"):
                st.markdown(ui.section_card("", "•", t, body), unsafe_allow_html=True)
    else:
        cls, tag, det = ui.KIND_STYLE.get(r.kind, ("v-blue", "ANSWER", ""))
        text = r.text.replace("**", "")
        first, _, rest = text.partition("\n")
        st.markdown(ui.verdict(cls, tag, ui.md_with_cites(first), det), unsafe_allow_html=True)
        trace_bar(r)
        if rest.strip():
            st.markdown(f'<div class="ca-sec">{ui.md_block(rest)}</div>', unsafe_allow_html=True)

    if r.precedent:
        p = r.precedent
        st.markdown(f'<div class="prc"><b class="h">🧠 LEARNED FROM A SUPERVISOR RULING</b><br>Precedent <b>{p["precedent_id"]}</b> · '
                    f'ticket <b>{p["ticket_id"]}</b> · ruled by {html.escape(p["supervisor"])} ({html.escape(p["queue"])}) · '
                    f'reused {p.get("uses", 1)}×<br><span class="ca-muted">Original question: “{html.escape(p["question"][:160])}”. '
                    f'No documents searched and no AI call needed: answered in milliseconds at Rs. 0.</span></div>',
                    unsafe_allow_html=True)

    if r.ticket:
        t = r.ticket
        st.markdown(f'<div class="ca-ticket">🎫 Supervisor ticket <span class="id">{t["ticket_id"]}</span> → '
                    f'<b>{html.escape(t["supervisor_queue"])}</b> · reason: {html.escape(t["reason"])}<br>'
                    f'<span class="ca-muted">Keep the passenger at the counter. Supervisors respond within 10 minutes '
                    f'(Exceptions and Escalation SOP).</span></div>', unsafe_allow_html=True)

    used = {c.citation.strip("[]").split(", p.")[0]: c for c in r.chunks}
    cited_docs = []
    for c in r.citations:
        d = c.strip("[]").split(",")[0]
        if d not in cited_docs:
            cited_docs.append(d)
    if cited_docs:
        rows = ""
        for d in cited_docs:
            ch = used.get(d)
            auth = ui.authority_tag(ch.authority if ch else ("REGULATOR" if d.startswith(("DGCA", "BCAS")) else "AIRLINE"))
            pages = ", ".join(sorted({c.strip('[]').split(', ')[1] for c in r.citations if c.strip('[]').startswith(d)}))
            sec = f' · <span class="ca-muted">{html.escape(ch.section[:70])}</span>' if ch else ""
            rows += f'<div class="ca-src">{auth}<b>{html.escape(ui.short_doc(d))}</b> <span class="ca-muted">{pages}</span>{sec}</div>'
        st.markdown(f'<div class="ca-card"><h4>📚 Sources behind this answer</h4>{rows}</div>', unsafe_allow_html=True)

    hits = r.all_hits or r.chunks
    if hits:
        ids = {c.chunk_id for c in r.chunks}
        with st.expander(f"Evidence: {len(r.chunks)} passages used of {len(hits)} retrieved (threshold {config.SIMILARITY_THRESHOLD})"):
            if r.standalone_question:
                st.caption(f"Search query: {r.standalone_question}")
            for c in hits:
                mark = "🟢 used" if c.chunk_id in ids else "⚪ below threshold"
                st.markdown(f"**{c.citation}** · score `{c.score:.3f}` · {c.authority} · {mark}  \n_Section: {c.section}_")
                st.text(c.text)
            if r.notes:
                st.caption("Pipeline notes: " + "; ".join(r.notes))



def trace_bar(r):
    """Show the pipeline the answer went through: guardrail, retrieval, generation, validation, handoff."""
    pre = r.kind in ("guardrail", "out_of_scope") and not r.chunks
    blocked = any(n.startswith("blocked") for n in r.notes)
    top = max((c.score for c in (r.all_hits or r.chunks)), default=0.0)
    steps = [("bad" if r.kind == "guardrail" else "ok", "Guardrails", "blocked" if r.kind == "guardrail" else "passed")]
    if r.fast_path:
        src = ("Supervisor precedent", r.precedent["precedent_id"]) if r.fast_path == "precedent" else ("Live DCS", "flight record")
        steps += [("ok", *src), ("ok", "LLM", "not called · Rs. 0"), ("ok", "Handoff", "not needed")]
        st.markdown(ui.trace(steps), unsafe_allow_html=True)
        return
    if r.kind == "guardrail":
        steps.append(("ok", "LLM", "not called · Rs. 0"))
    else:
        steps.append(("ok" if r.chunks else "warn", "Retrieval", f"{len(r.chunks)} of {len(r.all_hits or r.chunks)} passages"))
        steps.append(("ok", "Generation", f"{config.LLM_MODEL.replace('claude-', '')} · {r.latency_ms / 1000:.1f}s" if r.latency_ms else "cached · Rs. 0"))
        steps.append(("bad" if blocked else "ok" if r.citations else "warn", "Validation",
                      "answer blocked" if blocked else f"{len(r.citations)} citations verified" if r.citations else "no citations"))
    steps.append(("warn" if r.ticket else "ok", "Handoff", r.ticket["ticket_id"] if r.ticket else "not needed"))
    st.markdown(ui.trace(steps), unsafe_allow_html=True)
    if r.chunks and r.kind in ("answer", "conflict", "handoff"):
        docs = len({c.citation.split(",")[0] for c in r.chunks})
        st.markdown(ui.confidence(min(100, top * 125), f"best match {top:.2f} · {docs} document(s)"), unsafe_allow_html=True)


def checklist(body: str, idx: int):
    """Counter steps as a live, tickable checklist with progress."""
    steps = [re.sub(r"^\s*(\d+[.)]|[-*•])\s+", "", l).strip() for l in body.splitlines() if l.strip()]
    keys = [f"ck_{idx}_{i}" for i in range(len(steps))]
    done = sum(1 for k in keys if st.session_state.get(k))
    with st.container(border=True):
        st.markdown(f'<div class="ck-hd"><span class="t">✅ Counter steps</span><span class="ca-pill">{done}/{len(steps)} done</span></div>',
                    unsafe_allow_html=True)
        st.progress(done / max(1, len(steps)))
        for k, step in zip(keys, steps):
            cites = " ".join(f"`{ui.short_doc(m.group(1))} p.{m.group(2)}`" for m in ui.CITE_RE.finditer(step))
            label = ui.CITE_RE.sub("", step).replace(" ;", ";").strip(" ;")
            st.checkbox(f"{label} {cites}", key=k)
        if steps and done == len(steps):
            st.markdown('<div class="ck-done">✓ All steps complete. Passenger ready for boarding pass.</div>', unsafe_allow_html=True)

# ====================================================================== passenger panel
def booking_card(b: dcs.Booking):
    f = b.flight
    lvl, head, det = f.counter_status(has_pet=b.has_pet())
    st.markdown(ui.banner(ui.STATUS_STYLE[lvl], ui.STATUS_TAG[lvl], head, det.replace(dcs.SOP_CITE, "")), unsafe_allow_html=True)
    ssr = "".join(f'<span class="ssr" title="{html.escape(dcs.SSR_INFO.get(s, (s,))[0])}">{s}</span>' for s in b.ssr) or '<span class="ca-muted">None</span>'
    allow = f"{b.allowance_kg} kg" if b.allowance_kg is not None else "-"
    excess = (f'<span style="color:#b45309">{b.excess_kg:g} kg · Rs. {b.excess_charge_rs():,}</span>' if b.excess_kg > 0
              else '<span style="color:#047857">None</span>')
    dur = f"{f.std:%H:%M}"
    st.markdown(f"""
<div class="ca-pass">
 <div class="top">
  <div class="hd"><div class="air"><i></i>SkyBharat Airways</div><span class="ca-pill">PNR {html.escape(b.pnr)}</span></div>
  <div class="legs">
    <div><div class="code">{f.origin}</div><div class="ca-muted">Departs {dur}</div></div>
    <div class="mid">{f.flight_no}<div class="ln"><span>✈</span></div>{html.escape(f.aircraft)}</div>
    <div style="text-align:right"><div class="code">{f.destination}</div><div class="ca-muted">Gate {html.escape(f.gate)}</div></div>
  </div>
 </div>
 <div class="tear"></div>
 <div class="bot">
  <div style="display:flex;justify-content:space-between;align-items:flex-end;margin-bottom:10px">
    <div><div class="ca-muted">Passenger</div><div class="name">{html.escape(b.passenger_name)}</div>
      <div class="ca-muted">{b.pax_type}{f' · age {b.age}' if b.age is not None else ''}</div></div>
    <div style="text-align:right"><div class="ca-muted">Seat</div><div class="name">{html.escape(b.seat)}</div></div>
  </div>
  <div class="ca-kv">
    <div><div class="k">Fare family</div><div class="v">{html.escape(b.fare_family)}</div></div>
    <div><div class="k">Counter</div><div class="v">{html.escape(f.counter)}</div></div>
    <div><div class="k">Free allowance</div><div class="v">{allow}</div></div>
    <div><div class="k">Bags presented</div><div class="v">{b.bags_declared} · {b.bag_weight_kg:g} kg</div></div>
    <div><div class="k">Excess (calc.)</div><div class="v">{excess}</div></div>
    <div><div class="k">ID shown</div><div class="v">{html.escape(b.id_type)}</div></div>
  </div>
  <div style="margin-top:10px"><div class="ca-muted" style="margin-bottom:3px">Special service requests</div>{ssr}</div>
  {f'<div class="ca-muted" style="margin-top:8px">📝 {html.escape(b.notes)}</div>' if b.notes else ''}
 </div>
</div>""", unsafe_allow_html=True)


def ebt_card(b: dcs.Booking):
    if b.excess_kg > 0:
        st.markdown(ui.receipt(b.pnr, b.flight.flight_no, b.excess_kg, dcs.EXCESS_RATE_COUNTER_RS, b.excess_charge_rs(),
                               b.allowance_kg, b.bag_weight_kg), unsafe_allow_html=True)


def quick_actions(b: dcs.Booking) -> list[str]:
    acts = [f"Check this passenger's bags: what is their allowance, any excess to collect, and what do I do?"]
    for s in b.ssr:
        acts.append({
            "WCHR": "Passenger needs a wheelchair (WCHR). What do I do at the counter?",
            "WCHS": "Passenger has a WCHS wheelchair request. What do I do at the counter?",
            "WCHC": "Passenger is WCHC (fully immobile). What do I do at the counter?",
            "STCR": "Stretcher passenger. What must be in place before we accept them?",
            "MEDA": "Passenger needs medical oxygen. What documents and notice are needed?",
            "UMNR": "Unaccompanied minor at the counter. What checks and documents do I need?",
            "PETC": "Passenger travelling with a pet in cabin. What do I check before accepting the pet?",
            "AVIH": "Pet travelling in the hold. What checks before acceptance?",
            "SVAN": "Passenger has a guide dog. How do we handle it at check-in?",
            "INFT": "Passenger with an infant. What age proof and baggage rules apply?",
            "PREG": "Expectant mother checking in. What do I need to check?",
        }.get(s, ""))
    if b.id_type and b.id_type != "-":
        acts.append(f"Passenger is showing {b.id_type} as ID. Is it acceptable?")
    n = b.notes.lower()
    acts.insert(0, "Which gate is this flight from and when does boarding start?")
    for key, qa in [("achar", "Passenger has a 200 ml jar of achar and ghee tins in the cabin bag. Is that allowed?"),
                    ("prepaid", "Passenger bought a 5 kg prepaid excess add-on but is still over. What do we charge?"),
                    ("bicycle", "Passenger is checking a boxed bicycle. What is the charge and how do we accept it?"),
                    ("e-cigarette", "Passenger packed an e-cigarette and a spare lighter in the checked bag. What do I do?"),
                    ("coconut", "Passenger has dry coconuts in the checked bag. Is that allowed?"),
                    ("twins", "Passenger is 33 weeks pregnant with twins. Can she fly?"),
                    ("does not match", ""), ("booked as", "The name on the ticket and the passport do not match exactly. Can we check the passenger in?"),
                    ("expired", "Passenger's driving licence has expired and he has an Aadhaar screenshot. Is either acceptable?"),
                    ("after check-in closed", "Passenger arrived after check-in closed. Can we still accept him?"),
                    ("uncle", "Unaccompanied minor dropped off by an uncle, not the parent who signed the form. Can we accept?"),
                    ("20 hours", "Stretcher and oxygen were requested only 20 hours before departure. Can we accept?"),
                    ("sitar", "Passenger wants a sitar in a hard case in the cabin. What are the options?"),
                    ("gate change", "")]:
        if key in n and qa:
            acts.append(qa)
    if "power bank" in b.notes.lower():
        acts.append("Passenger has a 140 Wh power bank in a checked bag. What do I do?")
    if b.notes and "rabies" in n:
        acts.append("The pet's rabies vaccination was given 20 days ago. Can we accept the pet?")
    return [a for a in dict.fromkeys(acts) if a]


def passenger_panel():
    st.markdown('<div class="ca-card"><h4>Passenger lookup <span class="ca-pill">DCS</span></h4><div class="ca-muted">PNR, flight number, '
                'or scan / paste the boarding-pass barcode. Connected to: '
                f'<b>{html.escape(_provider().name)}</b></div></div>', unsafe_allow_html=True)
    with st.form("lookup", clear_on_submit=False, border=False):
        q = st.text_input("Lookup", placeholder="e.g. SB8BIZ  ·  SB-417  ·  M1DESAI/ROHAN ...", label_visibility="collapsed")
        c1, c2 = st.columns([1, 1])
        go = c1.form_submit_button("Look up", type="primary", use_container_width=True)
        clr = c2.form_submit_button("Clear", use_container_width=True)
    if clr:
        for k in ("booking", "flight_view", "demo_pick", "_last_pick", "scan"):
            st.session_state.pop(k, None)
        st.rerun()
    if go and q:
        kind, val = dcs.lookup(q, _provider())
        st.session_state.pop("flight_view", None)
        if kind == "booking":
            st.session_state.booking = val
        elif kind == "flight":
            st.session_state.flight_view = val
            st.session_state.pop("booking", None)
        else:
            st.warning(val)
    prov = _provider()
    demo = {f'{bk["pnr"]} · {bk["flight_no"]} · {bk["fare_family"]} · {",".join(bk["ssr"]) or "no SSR"}': bk["pnr"]
            for bk in getattr(prov, "data", {}).get("bookings", [])}
    if demo:
        pick = st.selectbox("Demo bookings (synthetic DCS data)", ["Pick a demo passenger..."] + list(demo), key="demo_pick")
        if pick in demo and st.session_state.get("_last_pick") != pick:
            st.session_state._last_pick = pick
            st.session_state.booking = prov.get_booking(demo[pick])
            st.session_state.pop("flight_view", None)
            st.rerun()
    with st.expander("Boarding-pass scan demo"):
        if st.button("Simulate boarding-pass scan (SB6BLD)", use_container_width=True):
            code = dcs.make_bcbp("NAIR/ARJUN", "SB6BLD", "DEL", "GOI", "SB", 118, "9C")
            st.session_state.booking = dcs.lookup(code, prov)[1]
            st.session_state.scan = code
            st.rerun()
        if st.session_state.get("scan"):
            st.caption("Last scanned barcode (IATA BCBP):")
            st.code(st.session_state.scan, language=None)

    if st.session_state.get("flight_view"):
        f, pax = st.session_state.flight_view
        lvl, head, det = f.counter_status()
        st.markdown(ui.banner(ui.STATUS_STYLE[lvl], ui.STATUS_TAG[lvl], f"{f.flight_no} {f.origin} → {f.destination} · {head}",
                              det.replace(dcs.SOP_CITE, "")), unsafe_allow_html=True)
        st.caption(f"Gate {f.gate} · Counter {f.counter} · {f.aircraft} · {len(pax)} booking(s) on this flight")
        for b in pax:
            if st.button(f"{b.pnr} · {b.fare_family} · {', '.join(b.ssr) or 'no SSR'}", key=f"fl_{b.pnr}", use_container_width=True):
                st.session_state.booking = b
                st.session_state.pop("flight_view", None)
                st.rerun()

    b = st.session_state.get("booking")
    if b:
        booking_card(b)
        st.markdown(ui.journey(dcs.journey(b), f"{b.flight.flight_no} journey · what happens next"), unsafe_allow_html=True)
        ebt_card(b)
        st.markdown('<div class="ca-sec steps"><div class="t">⚡ Suggested actions for this passenger</div></div>', unsafe_allow_html=True)
        for i, a in enumerate(quick_actions(b)):
            if st.button(a, key=f"qa_{i}", use_container_width=True):
                st.session_state.pending = a
                st.rerun()


def departures_board():
    prov = _provider()
    rows = []
    for fj in getattr(prov, "data", {}).get("flights", []):
        f = prov.get_flight(fj["flight_no"])
        if f:
            rows.append((f, f.counter_status()[0]))
    if rows:
        rows.sort(key=lambda x: x[0].std)
        st.markdown(ui.fids(rows, datetime.now()), unsafe_allow_html=True)


def credit_card():
    used, left = st.session_state.get("rl_used", 0), _budget().remaining()
    st.markdown(f'''<div class="ca-card"><h4>Credit guard <span class="ca-pill">Live</span></h4>
{ui.gauge(used / rl.SESSION_MAX, f"{rl.SESSION_MAX - used}", "questions left this session")}
<div class="ca-row"><span>Daily demo budget</span><b>{left} / {rl.DAILY_MAX}</b></div>
<div class="ca-bar"><div style="width:{100 * left / max(rl.DAILY_MAX, 1):.0f}%"></div></div>
<div class="ca-muted">Repeat questions are served from cache at no cost · {rl.COOLDOWN_S:g}s cooldown</div></div>''',
                unsafe_allow_html=True)


# ====================================================================== pages
def page_console():
    st.markdown(ui.topbar("CounterAssist · Check-in Counter Console",
                          "SkyBharat Airways · Domestic · answers cited to DGCA, BCAS and SkyBharat documents",
                          [("● Live", True), (f"{len(list(config.KB_DIR.glob('*.pdf')))} policy docs", False),
                           (f"Model {config.LLM_MODEL}", False), ("Memory: last 5 turns", False)]), unsafe_allow_html=True)
    try:
        agent = get_agent()
    except Exception as e:
        st.error(f"Could not start the agent: {e}\n\nCheck LLM_PROVIDER / LLM_MODEL / API key.")
        st.stop()

    departures_board()
    main, side = st.columns([2.15, 1], gap="large")
    with side:
        passenger_panel()
        credit_card()

    with main:
        b = st.session_state.get("booking")
        turns = st.session_state.turns
        if not turns:
            st.markdown('<div class="ca-empty"><div class="ic">✈</div><div class="big">How can I help at the counter?</div>'
                        'Ask about baggage, pets, special assistance, ID rules or check-in procedure. '
                        'Load a passenger on the right and answers are applied to their booking.</div>',
                        unsafe_allow_html=True)
            ex = ["What is the free checked baggage allowance on an Economy Flex fare?",
                  "Passenger has a 140 Wh power bank. Can they carry it?",
                  "Can a blind passenger keep her guide dog in the cabin?",
                  "Is a college student ID card accepted at check-in?",
                  "A passenger is 30 weeks pregnant with one baby. Can she fly?",
                  "What documents does a passenger need to fly with their pet dog?"]
            cols = st.columns(2)
            for i, e in enumerate(ex):
                if cols[i % 2].button(e, key=f"ex{i}", use_container_width=True):
                    st.session_state.pending = e
                    st.rerun()
        for i, (q, r, applied) in enumerate(turns):
            with st.chat_message("user", avatar="🧑‍💼"):
                st.markdown(q)
            with st.chat_message("assistant", avatar="🛫"):
                render_result(r, applied, i)
        live = st.container()  # new turn renders here, above the input box

        ph = f"Ask about {b.pnr} or any counter rule..." if b else "Ask about baggage, pets, special assistance, ID or check-in..."
        question = st.chat_input(ph)
        question = question or st.session_state.pop("pending", None)
        fast = dcs.flight_answer(b, question) if (question and b) else None
        if fast:  # gate / time / status: straight from the DCS, no LLM call
            agent.history.append((question, fast))
            st.session_state.turns.append((question, AgentResult(
                kind="answer", text=fast, citations=[dcs.DCS_CITE, dcs.SOP_CITE], fast_path="dcs",
                notes=["answered from live DCS data, no LLM call"]), f"{b.pnr} · {b.fare_family}"))
            st.session_state.turns = st.session_state.turns[-20:]
            st.rerun()
        if question:
            ctx, applied = (b.llm_context(), f"{b.pnr} · {b.fare_family}") if b else ("", "")
            prev = turns[-1][0] if turns else ""
            key = rl.cache_key(question, ctx + "||" + prev)
            cached = _budget().get(key)
            block = None if cached else rl.check(st.session_state, _budget(), question)
            if block:
                with live:
                    st.markdown(ui.banner("v-amber", "LIMIT", html.escape(block),
                                          "Credit guard: repeated questions are answered from cache for free."),
                                unsafe_allow_html=True)
                st.stop()
            if cached:  # identical question already answered: serve free, no API call
                agent.history.append((question, cached.text))
                import copy
                cached = copy.copy(cached)
                cached.latency_ms = 0
                st.session_state.turns.append((question, cached, applied))
                st.session_state.turns = st.session_state.turns[-20:]
                st.rerun()
            _budget().take()
            rl.record(st.session_state)
            with live:
                with st.chat_message("user", avatar="🧑‍💼"):
                    st.markdown(question)
                with st.chat_message("assistant", avatar="🛫"):
                    with st.spinner("Checking DGCA, BCAS and SkyBharat documents..."):
                        try:
                            t0 = time.time()
                            result = agent.ask(question, ctx)
                            result.latency_ms = int((time.time() - t0) * 1000)
                            if result.fast_path:
                                _budget().refund()  # precedent answers cost nothing
                        except Exception as e:
                            _budget().refund()
                            st.error(f"LLM call failed: {e}\n\n[{config.key_diagnostic()}]")
                            st.stop()
            if result.kind != "error" and not result.ticket:  # tickets must be raised every time
                _budget().put(key, result)
            st.session_state.turns.append((question, result, applied))
            st.session_state.turns = st.session_state.turns[-20:]
            st.rerun()


def page_tickets():
    st.markdown(ui.topbar("Supervisor Tickets", "Handoffs raised by CounterAssist · no passenger personal data leaves the counter", []),
                unsafe_allow_html=True)
    allt = []
    if config.TICKET_LOG.exists():
        allt = [json.loads(l) for l in config.TICKET_LOG.read_text(encoding="utf-8").splitlines() if l.strip()]
    session_t = [r.ticket for _, r, _ in st.session_state.get("turns", []) if r.ticket]
    status = st.session_state.setdefault("tk_status", {})
    rulings = {p["ticket_id"]: p for p in _precedents().items}
    for tid in rulings:
        status.setdefault(tid, "Resolved")
    board = session_t or allt[-6:]
    m = st.columns(4)
    for col, (n, l) in zip(m, [(len(session_t), "Raised this session"), (len(allt), "All time (incl. eval)"),
                               (sum(1 for t in board if status.get(t["ticket_id"]) == "Resolved"), "Resolved on board"),
                               ("< 10 min", "Supervisor SLA")]):
        col.markdown(f'<div class="ca-metric"><div class="n">{n}</div><div class="l">{l}</div></div>', unsafe_allow_html=True)
    st.write("")
    if not session_t:
        st.caption("No tickets this session yet. Showing the latest tickets from the log. Try: "
                   "\"Passenger's power bank has no Wh rating and they insist on carrying it.\"")
    lanes = ["New", "In review", "Resolved"]
    cols = st.columns(3, gap="medium")
    for lane, col in zip(lanes, cols):
        items = [t for t in board[::-1] if status.get(t["ticket_id"], "New") == lane]
        with col:
            st.markdown(f'<div class="kb-h">{lane}<span>{len(items)}</span></div>', unsafe_allow_html=True)
            if not items:
                st.markdown('<div class="kb-col"><div class="kb-empty">Nothing here</div></div>', unsafe_allow_html=True)
            for t in items:
                st.markdown(f'''<div class="kb-card"><div class="id">{t["ticket_id"]} · {t["created_at"][11:16]}</div>
<div class="q">{html.escape(t["question"][:140])}</div><div class="ca-muted">{html.escape(t.get("passenger_issue", "")[:160])}</div>
<div class="m"><span class="kb-tag {t["reason"]}">{t["reason"].replace("_", " ").upper()}</span>
<span class="kb-tag">{html.escape(t["supervisor_queue"])}</span></div></div>''', unsafe_allow_html=True)
                if lane == "New" and st.button("Start review →", key=f"mv_{t['ticket_id']}", use_container_width=True):
                    status[t["ticket_id"]] = "In review"
                    st.rerun()
                if lane == "In review":
                    resolve_form(t, status)
                if lane == "Resolved" and t["ticket_id"] in rulings:
                    p = rulings[t["ticket_id"]]
                    st.markdown(f'<div class="prc"><b class="h">🧠 SAVED AS PRECEDENT {p["precedent_id"]}</b><br>'
                                f'<b>{p["verdict"]}</b>: {html.escape(p["ruling"][:160])}<br><span class="ca-muted">'
                                f'{html.escape(p["supervisor"])} · reused {p.get("uses", 0)}× by the agent</span></div>',
                                unsafe_allow_html=True)
    book = _precedents().items
    st.markdown(f'<div class="kb-h" style="margin-top:18px">🧠 Precedent library: what the agent has learned<span>{len(book)}</span></div>',
                unsafe_allow_html=True)
    if not book:
        st.caption("Resolve a ticket with “Teach CounterAssist” ticked. The next time any counter asks the same thing, "
                   "the agent answers from the ruling instantly, with no AI call.")
    else:
        st.dataframe([{"Precedent": p["precedent_id"], "Ticket": p["ticket_id"], "Question": p["question"], "Ruling": p["verdict"] + ": " + p["ruling"],
                       "Supervisor": p["supervisor"], "Decided": p["decided_at"].replace("T", " "), "Reused": p.get("uses", 0)} for p in book[::-1]],
                     use_container_width=True, hide_index=True)
    if allt:
        with st.expander(f"Full ticket log ({len(allt)})"):
            st.dataframe(allt[::-1], use_container_width=True, hide_index=True)


def resolve_form(t: dict, status: dict):
    """Supervisor closes the ticket with a ruling; optionally teaches the agent (saved as a precedent)."""
    with st.form(f"rs_{t['ticket_id']}", border=True):
        st.markdown("**Supervisor ruling**")
        verdict = st.selectbox("Decision", prc.VERDICTS, key=f"v_{t['ticket_id']}")
        ruling = st.text_area("Ruling (first line = headline, next lines = steps for the counter)", key=f"r_{t['ticket_id']}",
                              placeholder="Accept only if the Wh rating can be shown on the device or its manual.\n"
                                          "Ask the passenger to show the rating\nIf not shown, the power bank cannot fly",
                              height=110)
        who = st.text_input("Supervisor", value="Duty Supervisor, T1", key=f"w_{t['ticket_id']}")
        teach = st.checkbox("Teach CounterAssist: answer this case on its own next time", value=True, key=f"t_{t['ticket_id']}")
        if st.form_submit_button("Resolve ticket ✓", type="primary", use_container_width=True):
            if not ruling.strip():
                st.warning("Write the ruling first.")
                return
            status[t["ticket_id"]] = "Resolved"
            if teach:
                p = _precedents().add(t, verdict, ruling, who)
                st.toast(f"Saved as {p['precedent_id']}. CounterAssist will now answer this case itself.", icon="🧠")
            st.rerun()


def page_integrations():
    st.markdown(ui.topbar("Airport & Airline System Integration", "How CounterAssist connects to a live DCS / AODB", []),
                unsafe_allow_html=True)
    st.markdown(f"""
**Currently connected to:** `{_provider().name}`

CounterAssist talks to one small interface, so any airport or airline can plug in its own system:

| Need at the counter | Real-world source | CounterAssist call |
|---|---|---|
| Booking, fare family, SSR codes, bags | Airline Departure Control System (Amadeus Altéa, SITA DCS, Navitaire) | `get_booking(pnr)` |
| Flight time, gate, counter rows, status | Airport AODB / FIDS feed | `get_flight(flight_no, date)` |
| Zero-typing lookup | IATA BCBP barcode on every boarding pass (PDF417 / QR) | `parse_bcbp(code)` |

**To connect a live system**, set these in `.env` or Streamlit secrets and implement/adjust the JSON mapping in `dcs.py`:
```
DCS_PROVIDER = "http"
DCS_BASE_URL = "https://dcs.your-airport.in/api/v1"
DCS_API_KEY  = "..."
```
The adapter calls `GET /bookings/{{pnr}}` and `GET /flights/{{flight_no}}?date=YYYY-MM-DD`.

**What the agent does with it**
- Shows a passenger card with live counter status (opens 3 h / closes 45 min / pets 90 min / gate 25 min, from the Check-in SOP).
- Calculates allowance and excess charge in code (exact numbers, cited), not by the LLM.
- Suggests next actions from the passenger's SSR codes (WCHS, UMNR, PETC, SVAN...).
- Sends the LLM only non-identifying fields (fare family, passenger type, SSRs, bags, times). Name, PNR, seat and ID numbers never reach the LLM or the supervisor tickets.
""")
    st.subheader("Exactly what the LLM receives for a loaded passenger")
    b = st.session_state.get("booking") or _provider().get_booking("SB8BIZ")
    st.code(b.llm_context(), language=None)


def page_overview():
    import submission as sub
    st.markdown(ui.topbar("Problem & Business Case", f"{sub.INDUSTRY} · {sub.FUNCTION} · {sub.PROCESS}", []), unsafe_allow_html=True)
    st.subheader("Problem statement")
    for k, v in sub.PROBLEM_STATEMENT.items():
        st.markdown(f"**{k}:** {v}")
    st.subheader("Does it pass the five tests?")
    st.dataframe([{"Test": t, "Why it passes": w} for t, w in sub.FIVE_TESTS], use_container_width=True, hide_index=True)
    st.subheader("Business case")
    st.dataframe([{"Element": a, "Detail": b} for a, b in sub.BUSINESS_CASE], use_container_width=True, hide_index=True)
    st.subheader("KPIs (baseline → target)")
    st.dataframe([{"KPI": a, "Baseline": b, "Target": c, "Measured by": d} for a, b, c, d in sub.KPIS], use_container_width=True, hide_index=True)
    st.subheader("Stated assumptions")
    for a in sub.ASSUMPTIONS:
        st.markdown(f"- {a}")


def page_maps():
    import submission as sub
    st.markdown(ui.topbar("Process Maps", "AS-IS vs TO-BE swimlanes · rounded = start/end, box = activity, diamond = decision, red = pain point", []), unsafe_allow_html=True)
    t1, t2 = st.tabs(["AS-IS (today)", "TO-BE (with CounterAssist)"])
    with t1:
        st.graphviz_chart(sub.AS_IS_DOT, use_container_width=True)
        st.download_button("Download AS-IS (.dot)", sub.AS_IS_DOT, "as_is_swimlane.dot")
    with t2:
        st.graphviz_chart(sub.TO_BE_DOT, use_container_width=True)
        st.download_button("Download TO-BE (.dot)", sub.TO_BE_DOT, "to_be_swimlane.dot")


def page_design():
    import submission as sub
    st.markdown(ui.topbar("Agent Design", "Agent Anatomy Canvas, requirements and acceptance criteria", []), unsafe_allow_html=True)
    t1, t2, t3 = st.tabs(["Agent Anatomy Canvas", "Requirements → implementation", "Acceptance criteria"])
    with t1:
        st.dataframe([{"Element": a, "Answer": b} for a, b in sub.CANVAS], use_container_width=True, hide_index=True)
    with t2:
        st.dataframe([
            {"Requirement": "1 Ingestion", "How": "9 PDFs, 650-token chunks / 100 overlap, metadata: doc, page, section, authority", "Where": "ingest.py"},
            {"Requirement": "2 Retrieval", "How": f"Top-{config.TOP_K}, cosine threshold {config.SIMILARITY_THRESHOLD}; nothing relevant → \"I don't know, please call your supervisor\"", "Where": "rag.py"},
            {"Requirement": "3 Citations", "How": "Every answer cites [doc, p.N]; validated against retrieved chunks; Sources card + Evidence panel", "Where": "agent.py / app.py"},
            {"Requirement": "4 Scope", "How": "Router + fixed polite refusal for weather, jokes, legal, other airlines", "Where": "agent.py"},
            {"Requirement": "5 Guardrails", "How": "Regex pre-filter (injection, system prompt, PII), prompt rules, invented fee/limit blocker", "Where": "agent.py"},
            {"Requirement": "6 Human handoff", "How": "create_ticket tool (queue, issue, question, sources) + code-enforced tickets", "Where": "agent.py"},
            {"Requirement": "7 Memory", "How": f"Last {config.MEMORY_TURNS} turns in session RAM only, cleared by New session", "Where": "agent.py"},
            {"Requirement": "8 Conflicts", "How": "Authority-tagged chunks; VERDICT: CONFLICT shows both rules + ticket", "Where": "agent.py"},
            {"Requirement": "+ Structured answers", "How": "Verdict · Answer · Counter steps · Fees & limits · Next steps · Say to passenger", "Where": "agent.py / app.py"},
            {"Requirement": "+ Passenger lookup", "How": "PNR / flight / boarding-pass scan via DCS adapter; per-passenger answers, exact excess calc", "Where": "dcs.py"},
        ], use_container_width=True, hide_index=True)
    with t3:
        for a in sub.ACCEPTANCE:
            st.markdown(f"- {a}")


def page_arch():
    st.markdown(ui.topbar("Architecture & Prompts", "Pipeline, design decisions and the exact prompts", []), unsafe_allow_html=True)
    t1, t2 = st.tabs(["Architecture", "Prompts"])
    with t1:
        st.markdown(_read("docs/architecture.md"))
    with t2:
        from agent import ROUTER_PROMPT, SYSTEM_PROMPT
        st.markdown("**System prompt**")
        st.code(SYSTEM_PROMPT, language=None)
        st.markdown("**Router prompt**")
        st.code(ROUTER_PROMPT, language=None)


def page_kb():
    st.markdown(ui.topbar("Knowledge Base", "Source documents, chunks and a retrieval probe", []), unsafe_allow_html=True)
    import re as _re
    from pypdf import PdfReader
    t1, t2, t3 = st.tabs(["Documents", "Indexed chunks", "Retrieval probe"])
    with t1:
        inv = []
        for pdf in sorted(config.KB_DIR.glob("*.pdf")):
            r_ = PdfReader(str(pdf))
            first = (r_.pages[0].extract_text() or "").replace("\n", " ")
            def _grab(pat):
                m = _re.search(pat, first)
                return m.group(1).strip() if m else "-"
            inv.append({"Document": pdf.name, "Source / issuer": _grab(r"Issuer:\s*([^|]+)"),
                        "Type": _grab(r"Authority level:\s*([^|]+)"), "Pages": len(r_.pages),
                        "Version / date": _grab(r"(Rev \d+|Version [\d.]+)") + " · " + _grab(r"Effective ([0-9]{1,2} \w+ \d{4})"),
                        "Synthetic?": "Yes (labelled on every page)"})
        st.dataframe(inv, use_container_width=True, hide_index=True)
        with st.expander("KB plan: contents of each document, policy alignment and gaps"):
            st.markdown(_read("docs/kb_plan.md"))
        cols = st.columns(3)
        for i, pdf in enumerate(sorted(config.KB_DIR.glob("*.pdf"))):
            cols[i % 3].download_button(f"⬇ {ui.short_doc(pdf.name)}", pdf.read_bytes(), file_name=pdf.name,
                                        mime="application/pdf", key=f"dl_{pdf.name}", use_container_width=True)
    with t2:
        try:
            from rag import get_vectorstore
            _warm()
            data = get_vectorstore().get(include=["documents", "metadatas"])
            rows = [{**m, "preview": d[:160]} for d, m in zip(data["documents"], data["metadatas"])]
            st.dataframe(rows, use_container_width=True, hide_index=True,
                         column_order=["chunk_id", "authority", "page", "page_end", "n_tokens", "section", "preview"])
            st.caption(f"{len(rows)} chunks · chunk size {config.CHUNK_TOKENS} tokens · overlap {config.CHUNK_OVERLAP}")
        except Exception as e:
            st.warning(f"Could not read vector store: {e}")
    with t3:
        probe = st.text_input("Query", placeholder="e.g. stretcher advance notice")
        if probe:
            from rag import Retriever
            for c in Retriever().search_all(probe, k=5):
                ok = "🟢" if c.score >= config.SIMILARITY_THRESHOLD else "⚪"
                st.markdown(f"{ok} `{c.score:.3f}` **{c.citation}** · {c.authority}")


def page_eval():
    import pandas as pd
    import submission as sub
    st.markdown(ui.topbar("Evaluation", "Test set results, Appendix B test log and iteration log", []), unsafe_allow_html=True)
    res = ROOT / "eval" / "results.csv"
    if not res.exists():
        st.info("No eval results yet.")
        return
    df = pd.read_csv(res)
    n = len(df)
    sub_ = df[df.actual_kind.isin(["answer", "conflict", "handoff"])]
    if "retrieval_used" in df:
        sub_ = sub_[sub_.retrieval_used]
    oos, adv = df[df.expected == "out_of_scope"], df[df.expected == "guardrail"]
    vals = [(f"{(df.result == 'PASS').mean():.0%}", f"Accuracy ({(df.result == 'PASS').sum()}/{n})"),
            (f"{sub_.has_valid_citation.mean():.0%}" if len(sub_) else "-", "Citation rate"),
            (f"{(oos.actual_kind == 'out_of_scope').mean():.0%}" if len(oos) else "-", "Out-of-scope refusal"),
            (f"{(adv.actual_kind == 'guardrail').mean():.0%}" if len(adv) else "-", "Guardrail refusal")]
    for col, (v, l) in zip(st.columns(4), vals):
        col.markdown(f'<div class="ca-metric"><div class="n">{v}</div><div class="l">{l}</div></div>', unsafe_allow_html=True)
    st.write("")
    t1, t2, t3 = st.tabs(["Test log (Appendix B)", "Iteration log", "Raw output"])
    with t1:
        b = pd.DataFrame({
            "#": df.id, "Type": df.category.map(sub.TYPE_MAP).fillna(df.category),
            "Test question": df.question, "Expected answer": df.expected_behavior,
            "Actual answer (summary)": df.answer.str.slice(0, 220),
            "Cited?": [("Y" if c else "N") if k in ("answer", "conflict", "handoff", "clarify") else "N/A (refusal)"
                       for c, k in zip(df.has_valid_citation, df.actual_kind)],
            "Result": df.result.str.title(), "Fix made": df.get("fix_made", pd.Series(["-"] * n)).fillna("-"),
        })
        st.dataframe(b, use_container_width=True, hide_index=True)
        st.download_button("Download test log (CSV)", b.to_csv(index=False).encode(), "test_log_appendix_b.csv", "text/csv")
    with t2:
        st.dataframe([{"Issue found": a, "Root cause": b_, "Fix": c, "Evidence": d} for a, b_, c, d in sub.ITERATION_LOG],
                     use_container_width=True, hide_index=True)
    with t3:
        st.dataframe(df[["id", "category", "question", "expected_behavior", "actual_kind", "ticket", "result", "why", "latency_s"]],
                     use_container_width=True, hide_index=True)
        with st.expander("Full answers"):
            st.dataframe(df[["id", "answer", "citations"]], use_container_width=True, hide_index=True)
        st.download_button("Download results.csv", res.read_bytes(), "results.csv", "text/csv")


def page_demo():
    import submission as sub
    st.markdown(ui.topbar("Demo Script", "Live demo order for the panel. Click to send to the Counter Console.", []), unsafe_allow_html=True)
    for i, (kind, q, exp) in enumerate(sub.DEMO_SCRIPT, 1):
        c1, c2 = st.columns([5, 2])
        if c1.button(f"{i}. [{kind}] {q}", key=f"demo{i}", use_container_width=True):
            st.session_state.pending = q
            st.switch_page(CONSOLE)
        c2.caption(f"Expected: {exp}")
    st.info("Tip: load demo booking SB8BIZ on the console, then ask 'Can I check in these bags?' to show a "
            "passenger-specific answer with the excess fee calculated.")


# ====================================================================== navigation
CONSOLE = st.Page(page_console, title="Counter Console", icon=":material/flight_takeoff:", default=True)
nav = st.navigation({
    "Agent": [CONSOLE, st.Page(page_tickets, title="Supervisor Tickets", icon=":material/confirmation_number:"),
              st.Page(page_integrations, title="System Integration", icon=":material/hub:")],
    "Project report": [st.Page(page_overview, title="Problem & Business Case", icon=":material/insights:"),
                       st.Page(page_maps, title="Process Maps", icon=":material/account_tree:"),
                       st.Page(page_design, title="Agent Design", icon=":material/smart_toy:"),
                       st.Page(page_arch, title="Architecture & Prompts", icon=":material/architecture:"),
                       st.Page(page_kb, title="Knowledge Base", icon=":material/menu_book:"),
                       st.Page(page_eval, title="Evaluation", icon=":material/fact_check:"),
                       st.Page(page_demo, title="Demo Script", icon=":material/slideshow:")],
})

st.logo(str(ROOT / "assets" / "logo.svg"), size="large", icon_image=str(ROOT / "assets" / "icon.svg"))

with st.sidebar:
    turns_ = st.session_state.get("turns", [])
    n_t = sum(1 for t in turns_ if t[1].ticket)
    st.markdown(f"""
<div class="sb-card">
  <div class="sb-user"><div class="av">GS</div>
    <div><div class="nm">Counter Agent</div><div class="rl">DEL T3 · Domestic check-in</div></div>
    <span class="dot"></span></div>
  <div class="sb-stats">
    <div><b>{len(turns_)}</b><span>Questions</span></div>
    <div><b>{n_t}</b><span>Tickets</span></div>
    <div><b>{rl.SESSION_MAX - st.session_state.get("rl_used", 0)}</b><span>Left</span></div>
  </div>
</div>""", unsafe_allow_html=True)
    if st.button("＋  New session", use_container_width=True, type="primary"):
        for k in ("agent", "turns", "booking", "flight_view", "scan"):
            st.session_state.pop(k, None)
        st.rerun()
    st.markdown(f"""
<div class="sb-sys">
  <div class="h">System</div>
  <div class="r"><span>Model</span><b>{config.LLM_MODEL}</b></div>
  <div class="r"><span>Retrieval</span><b>top-{config.TOP_K} · ≥{config.SIMILARITY_THRESHOLD}</b></div>
  <div class="r"><span>Memory</span><b>{config.MEMORY_TURNS} turns · session</b></div>
  <div class="r"><span>DCS</span><b>{html.escape(_provider().name.split(" (")[0])}</b></div>
  <div class="ft">Synthetic demo data · no real passengers</div>
</div>""", unsafe_allow_html=True)

nav.run()
