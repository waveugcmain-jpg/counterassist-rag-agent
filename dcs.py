"""Passenger / flight lookup: the bridge between CounterAssist and an airport's or airline's live systems.

How it connects to a real airport
---------------------------------
Every airline counter already runs a Departure Control System (DCS: e.g. Amadeus Altea, SITA DCS,
Navitaire) for bookings and check-in, and every airport runs an AODB / FIDS feed for flight times and
gates. CounterAssist never talks to them directly; it talks to ONE small interface, `BookingProvider`:

    get_booking(pnr)            -> Booking | None
    get_flight(flight_no, date) -> Flight  | None

Swapping data sources = writing one adapter class. Two are provided:

* MockDCS (default)  - synthetic bookings in data/mock_dcs.json, times generated relative to "now"
                        so the demo always shows live counter status.
* HttpDCS            - generic REST adapter. Set in .env / Streamlit secrets:
                         DCS_PROVIDER=http
                         DCS_BASE_URL=https://dcs.example-airport.in/api/v1
                         DCS_API_KEY=...
                       It calls GET {base}/bookings/{pnr} and GET {base}/flights/{flight_no}?date=YYYY-MM-DD
                       and maps the JSON to the same fields (see _booking_from_json).

The boarding-pass barcode (IATA BCBP, the PDF417/QR code on every boarding pass) can also be pasted or
scanned: `parse_bcbp()` extracts PNR, flight, route and seat so staff need no typing at all.

Privacy: the passenger's name is shown to the agent at the counter (the passenger is present) but is
NEVER sent to the LLM or written to supervisor tickets. `Booking.llm_context()` contains only
operational, non-identifying fields (fare family, passenger type, SSR codes, times).
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta

import config

DATA_FILE = config.ROOT / "data" / "mock_dcs.json"

# Values copied from SkyBharat_Baggage_Policy_2025.pdf section 1 (keep in sync with the KB).
FARE_ALLOWANCE_KG = {
    "Economy Value": 15, "Economy Classic": 15, "Economy Flex": 25,
    "Business Classic": 25, "Business Flex": 35,
}
BAGGAGE_CITE = "[SkyBharat_Baggage_Policy_2025.pdf, p.1]"
EXCESS_RATE_COUNTER_RS = 600  # section 3, excess paid at the airport counter
# Timings from SkyBharat_Checkin_Counter_SOP.pdf section 1.
COUNTER_OPEN_MIN, COUNTER_CLOSE_MIN, PET_CLOSE_MIN, GATE_CLOSE_MIN = 180, 45, 90, 25
SOP_CITE = "[SkyBharat_Checkin_Counter_SOP.pdf, p.1]"
BOARDING_START_MIN = 45  # boarding start comes from the airline's gate plan in the DCS, not from the SOP
DCS_CITE = "[Live DCS flight data]"

SSR_INFO = {  # IATA special service request codes -> what the counter must do
    "WCHR": ("Wheelchair (can climb stairs)", "Special Assistance Desk"),
    "WCHS": ("Wheelchair (cannot climb stairs)", "Special Assistance Desk"),
    "WCHC": ("Wheelchair (fully immobile)", "Special Assistance Desk"),
    "STCR": ("Stretcher passenger", "Special Assistance Desk"),
    "MEDA": ("Medical case / oxygen", "Special Assistance Desk"),
    "UMNR": ("Unaccompanied minor", "Special Assistance Desk"),
    "PETC": ("Pet in cabin", "Pet and Cargo Desk"),
    "AVIH": ("Pet in hold", "Pet and Cargo Desk"),
    "SVAN": ("Service / guide dog", "Special Assistance Desk"),
    "BLND": ("Visually impaired", "Special Assistance Desk"),
    "DEAF": ("Hearing impaired", "Special Assistance Desk"),
    "PREG": ("Expectant mother", "Special Assistance Desk"),
    "INFT": ("Travelling with infant", "Duty Supervisor - Check-in"),
}


@dataclass
class Flight:
    flight_no: str
    origin: str
    destination: str
    std: datetime                    # scheduled departure (local)
    gate: str = "-"
    counter: str = "-"
    aircraft: str = "-"
    status: str = "Scheduled"
    terminal: str = "T1"
    delay_min: int = 0
    prev_gate: str = ""

    # All counter and gate times follow the estimated departure (ETD), as the SOP times are "before departure".
    @property
    def etd(self): return self.std + timedelta(minutes=self.delay_min)
    @property
    def counter_opens(self): return self.etd - timedelta(minutes=COUNTER_OPEN_MIN)
    @property
    def counter_closes(self): return self.etd - timedelta(minutes=COUNTER_CLOSE_MIN)
    @property
    def pet_closes(self): return self.etd - timedelta(minutes=PET_CLOSE_MIN)
    @property
    def boarding_starts(self): return self.etd - timedelta(minutes=BOARDING_START_MIN)
    @property
    def gate_closes(self): return self.etd - timedelta(minutes=GATE_CLOSE_MIN)

    def remark(self) -> str:
        if self.delay_min:
            return f"Delayed {self.delay_min} min · new departure {self.etd:%H:%M}"
        if self.prev_gate:
            return f"Gate changed from {self.prev_gate} to {self.gate}"
        return self.status

    def counter_status(self, now: datetime | None = None, has_pet: bool = False) -> tuple[str, str, str]:
        """(level, headline, detail). level in ok|warn|closed|early."""
        now = now or datetime.now()
        close = self.pet_closes if has_pet else self.counter_closes
        what = "Pet check-in" if has_pet else "Check-in"
        if now < self.counter_opens:
            return "early", "Counter not open yet", f"Opens at {self.counter_opens:%H:%M} (3 h before departure) {SOP_CITE}"
        if now >= close:
            return "closed", f"{what} CLOSED", (f"Closed at {close:%H:%M}. Passenger is a no-show under the SOP; "
                                                 f"only UMNR / special assistance cases may be referred to the duty supervisor {SOP_CITE}")
        left = int((close - now).total_seconds() // 60)
        lvl = "warn" if left <= 20 else "ok"
        return lvl, f"{what} open: closes in {left // 60} h {left % 60} min" if left >= 60 else f"{what} open: closes in {left} min", \
            f"{what} closes {close:%H:%M} · gate closes {self.gate_closes:%H:%M} · departs {self.etd:%H:%M} {SOP_CITE}"


@dataclass
class Booking:
    pnr: str
    passenger_name: str              # shown on screen only, never sent to the LLM
    pax_type: str                    # ADT / CHD / INF
    age: int | None
    fare_family: str
    flight: Flight
    seat: str = "-"
    ssr: list[str] = field(default_factory=list)
    bags_declared: int = 0
    bag_weight_kg: float = 0.0
    id_type: str = "-"
    notes: str = ""
    prepaid_excess_kg: float = 0.0   # excess bought online in advance (add-on)

    @property
    def allowance_kg(self) -> int | None:
        return FARE_ALLOWANCE_KG.get(self.fare_family)

    @property
    def total_allowance_kg(self) -> float | None:
        a = self.allowance_kg
        return a + self.prepaid_excess_kg if a is not None else None

    @property
    def excess_kg(self) -> float:
        a = self.total_allowance_kg
        return max(0.0, self.bag_weight_kg - a) if a is not None else 0.0

    def has_pet(self) -> bool:
        return any(s in self.ssr for s in ("PETC", "AVIH"))

    def excess_charge_rs(self) -> int:
        return int(round(self.excess_kg * EXCESS_RATE_COUNTER_RS))

    def system_facts(self) -> str:
        """Deterministic calculations done by code (not the LLM), so numbers are exact."""
        if self.allowance_kg is None:
            return ""
        s = (f"Free checked allowance for {self.fare_family}: {self.allowance_kg} kg {BAGGAGE_CITE}. "
             + (f"Prepaid excess add-on bought online: {self.prepaid_excess_kg:g} kg, so total allowance {self.total_allowance_kg:g} kg. "
                if self.prepaid_excess_kg else "")
             + f"Bags presented: {self.bag_weight_kg:g} kg. ")
        if self.excess_kg > 0:
            s += (f"Excess: {self.excess_kg:g} kg; counter excess charge Rs. {self.excess_charge_rs():,} "
                  f"({self.excess_kg:g} kg x Rs. {EXCESS_RATE_COUNTER_RS} per kg) {BAGGAGE_CITE}.")
        else:
            s += "Within allowance: no excess charge."
        return s

    def llm_context(self) -> str:
        """Non-identifying operational context for the LLM (no name, no PNR, no seat, no ID number)."""
        ssr = ", ".join(f"{s} ({SSR_INFO.get(s, (s,))[0]})" for s in self.ssr) or "none"
        lvl, head, _ = self.flight.counter_status(has_pet=self.has_pet())
        return (f"Passenger type: {self.pax_type}{f', age {self.age}' if self.age is not None and self.pax_type != 'ADT' else ''}; "
                f"fare family: {self.fare_family}; special service requests: {ssr}; "
                f"checked bags presented: {self.bags_declared} totalling {self.bag_weight_kg:g} kg; "
                f"ID presented: {self.id_type}; flight {self.flight.flight_no} {self.flight.origin}-{self.flight.destination} "
                f"terminal {self.flight.terminal}, gate {self.flight.gate}, departing {self.flight.etd:%H:%M} ({self.flight.remark()}), "
                f"boarding from {self.flight.boarding_starts:%H:%M}, gate closes {self.flight.gate_closes:%H:%M}; counter status: {head}."
                + (f" Counter note: {self.notes}" if self.notes else "")
                + (f"\nSystem-calculated: {self.system_facts()}" if self.system_facts() else ""))


# --------------------------------------------------------------------------- providers
class BookingProvider:
    name = "base"

    def get_booking(self, pnr: str) -> Booking | None: raise NotImplementedError
    def get_flight(self, flight_no: str, date: str | None = None) -> Flight | None: raise NotImplementedError
    def bookings_on_flight(self, flight_no: str) -> list[Booking]: return []


def _flight_from_json(d: dict, base: datetime | None = None) -> Flight:
    if "std_offset_min" in d:  # mock: relative to now so the demo is always "live"
        std = (base or datetime.now()).replace(second=0, microsecond=0) + timedelta(minutes=d["std_offset_min"])
    else:
        std = datetime.fromisoformat(d["std"])
    return Flight(d["flight_no"], d["origin"], d["destination"], std, d.get("gate", "-"),
                  d.get("counter", "-"), d.get("aircraft", "-"), d.get("status", "Scheduled"),
                  d.get("terminal", "T1"), int(d.get("delay_min", 0)), d.get("prev_gate", ""))


def _booking_from_json(d: dict, flight: Flight) -> Booking:
    return Booking(pnr=d["pnr"].upper(), passenger_name=d.get("passenger_name", "-"), pax_type=d.get("pax_type", "ADT"),
                   age=d.get("age"), fare_family=d.get("fare_family", "-"), flight=flight, seat=d.get("seat", "-"),
                   ssr=list(d.get("ssr", [])), bags_declared=int(d.get("bags_declared", 0)),
                   bag_weight_kg=float(d.get("bag_weight_kg", 0)), id_type=d.get("id_type", "-"), notes=d.get("notes", ""),
                   prepaid_excess_kg=float(d.get("prepaid_excess_kg", 0)))


class MockDCS(BookingProvider):
    name = "Mock DCS (synthetic data)"

    def __init__(self, path=DATA_FILE):
        self.data = json.loads(path.read_text(encoding="utf-8"))
        self._base = None
        self._refresh()

    def _refresh(self):
        # Re-anchor the synthetic schedule every 30 min so a long-running demo never has every flight closed.
        now = datetime.now()
        if self._base is None or now - self._base > timedelta(minutes=30):
            self._base = now
            self.flights = {f["flight_no"].upper(): _flight_from_json(f, now) for f in self.data["flights"]}

    def get_flight(self, flight_no, date=None):
        self._refresh()
        return self.flights.get(normalise_flight(flight_no))

    def get_booking(self, pnr):
        self._refresh()
        for b in self.data["bookings"]:
            if b["pnr"].upper() == pnr.strip().upper():
                return _booking_from_json(b, self.flights[b["flight_no"].upper()])
        return None

    def bookings_on_flight(self, flight_no):
        fn = normalise_flight(flight_no)
        return [_booking_from_json(b, self.flights[fn]) for b in self.data["bookings"] if b["flight_no"].upper() == fn]


class HttpDCS(BookingProvider):
    """Generic REST adapter for a real airline DCS / airport AODB (configure via env)."""
    name = "Live DCS (HTTP)"

    def __init__(self, base_url: str, api_key: str = ""):
        self.base, self.key = base_url.rstrip("/"), api_key

    def _get(self, path: str):
        import urllib.request
        req = urllib.request.Request(self.base + path, headers={"Authorization": f"Bearer {self.key}",
                                                                 "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.loads(r.read().decode())

    def get_flight(self, flight_no, date=None):
        d = self._get(f"/flights/{normalise_flight(flight_no)}?date={date or datetime.now():%Y-%m-%d}")
        return _flight_from_json(d) if d else None

    def get_booking(self, pnr):
        d = self._get(f"/bookings/{pnr.strip().upper()}")
        return _booking_from_json(d, _flight_from_json(d["flight"])) if d else None


def get_provider() -> BookingProvider:
    if os.getenv("DCS_PROVIDER", "mock").lower() == "http" and os.getenv("DCS_BASE_URL"):
        return HttpDCS(os.getenv("DCS_BASE_URL"), os.getenv("DCS_API_KEY", ""))
    return MockDCS()


# --------------------------------------------------------------------------- input parsing
def normalise_flight(s: str) -> str:
    m = re.match(r"^\s*([A-Z0-9]{2})\s*-?\s*(\d{1,4})\s*$", s.upper())
    return f"{m.group(1)}-{int(m.group(2))}" if m else s.strip().upper()


def parse_bcbp(code: str) -> dict | None:
    """Parse the mandatory fields of an IATA BCBP boarding-pass barcode string (format 'M')."""
    s = code.strip()
    if len(s) < 58 or s[0] != "M":
        return None
    try:
        return {"name": s[2:22].strip().replace("/", " "), "pnr": s[23:30].strip(), "origin": s[30:33],
                "destination": s[33:36], "carrier": s[36:39].strip(),
                "flight_no": f"{s[36:39].strip()}-{int(re.sub(r'[^0-9]', '', s[39:44]))}",
                "seat": s[48:52].lstrip("0"), "seq": s[52:57].lstrip("0")}
    except (ValueError, IndexError):
        return None


def make_bcbp(name: str, pnr: str, origin: str, dest: str, carrier: str, flight: int, seat: str, seq: int = 12) -> str:
    """Build a demo BCBP string (what a scanner returns when reading the boarding-pass barcode)."""
    return (f"M1{name.upper():<20.20}E{pnr:<7.7}{origin}{dest}{carrier:<3.3}{flight:04d} "
            f"341Y{seat:>04}{seq:05d}100")


def lookup(query: str, provider: BookingProvider | None = None) -> tuple[str, object]:
    """Resolve free input -> ('booking', Booking) | ('flight', (Flight, [Booking])) | ('none', message)."""
    p = provider or get_provider()
    q = query.strip()
    if not q:
        return "none", "Enter a PNR, flight number or scan a boarding pass."
    bcbp = parse_bcbp(q)
    if bcbp:
        b = p.get_booking(bcbp["pnr"])
        return ("booking", b) if b else ("none", f"Boarding pass read (PNR {bcbp['pnr']}, {bcbp['flight_no']}) but no booking found.")
    if re.fullmatch(r"[A-Za-z0-9]{6}", q) and not re.fullmatch(r"[A-Za-z]{2}\d{4}", q):
        b = p.get_booking(q)
        if b:
            return "booking", b
    f = p.get_flight(q)
    if f:
        return "flight", (f, p.bookings_on_flight(q))
    return "none", f"No booking or flight found for '{q}'."


def booking_dict(b: Booking) -> dict:
    d = asdict(b)
    d["flight"]["std"] = b.flight.std.isoformat()
    return d


# --------------------------------------------------------------------------- passenger journey (no LLM)
def journey(b: Booking, now: datetime | None = None) -> list[tuple[str, str, str, str]]:
    """The passenger's airport day as (time, step, detail, state done|now|next|missed). Pure code, Rs. 0."""
    now = now or datetime.now()
    f = b.flight
    close = f.pet_closes if b.has_pet() else f.counter_closes
    desk = sorted({SSR_INFO[s][1] for s in b.ssr if s in SSR_INFO})
    steps = [
        (f.counter_opens, "Check-in counter opens", f"{f.counter} · Terminal {f.terminal}"),
        (close, "Bag drop closes" + (" (pet)" if b.has_pet() else ""),
         (f"Collect Rs. {b.excess_charge_rs():,} excess first" if b.excess_kg > 0 else "Bags within allowance")
         + (f" · inform {', '.join(desk)}" if desk else "")),
        (close, "Security screening", "Hand baggage and body screening · power banks stay in the cabin bag"),
        (f.boarding_starts, "Boarding starts", f"Gate {f.gate}" + (f" (moved from {f.prev_gate})" if f.prev_gate else "")
         + (" · priority boarding" if desk else "")),
        (f.gate_closes, "Gate closes", "No boarding after this time"),
        (f.etd, f"Departs to {f.destination}", f.remark()),
    ]
    out, current = [], False
    for t, label, det in steps:
        if t <= now:
            state = "missed" if label.startswith("Bag drop") else "done"
        elif not current:
            state, current = "now", True
        else:
            state = "next"
        out.append((f"{t:%H:%M}", label, det, state))
    return out


_FLIGHT_Q = re.compile(r"\b(gate|board(ing)?|terminal|delay(ed)?|depart(ure|s)?|take ?off|etd|std|counter (number|row)|"
                       r"which counter|what time|when (does|is|will) (the )?(flight|it|plane)|flight status|on time)\b", re.I)
_POLICY_Q = re.compile(r"\b(bag|baggage|kg|pet|dog|cat|wheelchair|stretcher|oxygen|pregnan|infant|id\b|aadhaar|passport|"
                       r"power bank|battery|liquid|allow|fee|charge|carry|can (he|she|they|i))", re.I)


def flight_answer(b: Booking, question: str) -> str | None:
    """Answer gate / time / status questions straight from the DCS (no LLM). None if it is a policy question."""
    if not _FLIGHT_Q.search(question) or _POLICY_Q.search(question):
        return None
    f = b.flight
    lvl, head, _ = f.counter_status(has_pet=b.has_pet())
    verdict = "ACTION REQUIRED" if (f.delay_min or f.prev_gate or lvl in ("warn", "closed")) else "INFO"
    say = (f"Your flight {f.flight_no} leaves from Gate {f.gate}, Terminal {f.terminal}. Boarding starts at "
           f"{f.boarding_starts:%H:%M} and the gate closes at {f.gate_closes:%H:%M}."
           + (f" Please note the gate has changed from {f.prev_gate}." if f.prev_gate else "")
           + (f" The flight is delayed by {f.delay_min} minutes." if f.delay_min else ""))
    return (f"VERDICT: {verdict} | {f.flight_no} to {f.destination}: Terminal {f.terminal}, Gate {f.gate}, departs {f.etd:%H:%M}\n"
            f"## Answer\n- Status: **{f.remark()}** (live DCS)\n"
            f"- Boarding starts {f.boarding_starts:%H:%M}; gate closes {f.gate_closes:%H:%M} {SOP_CITE}\n"
            f"- Check-in: {head} {SOP_CITE}\n- Seat {b.seat} · aircraft {f.aircraft}\n"
            f"## Tell the passenger\n\"{say}\"")
