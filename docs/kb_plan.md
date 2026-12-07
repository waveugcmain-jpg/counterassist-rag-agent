# Synthetic Knowledge Base Plan (Deliverable E)

> **All 9 documents are SYNTHETIC.** SkyBharat Airways is a fictional airline. The four regulator
> documents are *synthetic summaries* that copy the **structure** of real Indian rules (DGCA Civil
> Aviation Requirements and BCAS advisories) but are **not official text**, and some numbers were
> chosen on purpose to create test cases. Every PDF page carries a "SYNTHETIC" banner.
> Generator: `kb_builder/make_synthetic_kb.py` → `kb/*.pdf`.

Real sources the synthetic regulator docs are modelled on (for your report's references; check the
current revision on dgca.gov.in before quoting them):
- DGCA CAR Section 3, Series M, Part I: Carriage by air of persons with disability and/or reduced mobility (Rev. 7, July 2022 copy: https://dignifiedflyingfordisabled.blogspot.com/p/dgca-car.html)
- DGCA CAR Section 3, Series M, Part IV: Facilities to passengers for denied boarding, cancellations and delays (copy: https://livefromalounge.com/wp-content/uploads/2023/12/D3M-M4-1.pdf)
- BCAS list of acceptable photo ID for airport entry (2017 list as reported: https://www.thebetterindia.com/119498/ids-airports-maadhaar/)

## Documents

| # | File | Authority level | Synthetic? | What it contains | Planted test hooks |
|---|---|---|---|---|---|
| 1 | `DGCA_CAR_Baggage_and_Passenger_Facilities_SYNTHETIC.pdf` | REGULATOR | Yes, summary, not DGCA text | Cabin bag 7 kg/115 cm + personal article; min. 15 kg free checked where a fare includes baggage; unbundled fares allowed; 32 kg max piece; mobility aids free; PIR and claim windows (21 days delayed / 7 days damaged); power bank summary (≤100 Wh free, 100–160 Wh with approval, >160 Wh forbidden) | Power bank conflict with doc 5 |
| 2 | `DGCA_CAR_Persons_With_Disability_SYNTHETIC.pdf` | REGULATOR | Yes, summary, not DGCA text | No refusal on disability; no MEDIF for wheelchair-only; 48 h notice (wheelchair, stretcher, oxygen); free wheelchair; guide dogs in cabin free; no exit-row seats; grievance officer | Stretcher 48 h vs 72 h (doc 7); guide dog cabin vs hold (doc 6) |
| 3 | `BCAS_Identity_Documents_Advisory_SYNTHETIC.pdf` | REGULATOR | Yes, summary, not BCAS text | 9 acceptable photo IDs **incl. student ID**; DigiLocker accepted, screenshots not; children <12 no ID; foreign nationals passport (Nepal/Bhutan exception); expired IDs rejected; name mismatch | Student ID conflict with doc 8 |
| 4 | `DGCA_Dangerous_Goods_Passenger_Guide_SYNTHETIC.pdf` | REGULATOR | Yes, summary, not DGCA text | Power banks (cabin only, Wh bands), e-cigarettes cabin only, one lighter on person, sharp objects (scissors <6 cm), dry ice 2.5 kg, dry coconut banned in checked bags, no personal oxygen | In-scope DG questions; power bank conflict |
| 5 | `SkyBharat_Baggage_Policy_2025.pdf` | AIRLINE POLICY | Yes, fictional | Fare families (Zero Bag 0 / Saver 15 / Flexi 20 / SkyMax 30 kg); cabin 7 kg + 3 kg article; excess Rs. 600/kg counter, Rs. 450/kg prepaid blocks; 32 kg/158 cm max; bicycle Rs. 1,500; instruments; infants; **power banks ≤100 Wh only** | Fee/limit questions; power bank conflict |
| 6 | `SkyBharat_Pet_Travel_Policy.pdf` | AIRLINE POLICY | Yes, fictional | Dogs/cats only, ≥12 weeks; **hold only incl. service dogs**; 48 h booking, 2 pets/flight; 32 kg pet+crate; fees by weight band; rabies (≤12 months, ≥30 days before) + vet certificate ≤72 h; IATA crate; snub-nosed breeds banned; pet check-in closes 90 min | Guide dog conflict; 20-day vaccination exception (handoff) |
| 7 | `SkyBharat_Special_Assistance_Policy.pdf` | AIRLINE POLICY | Yes, fictional | WCHR/WCHS/WCHC; **stretcher 72 h** + MEDIF, fare quoted only by Medical Desk; oxygen 72 h; pregnancy bands (27/28–35/36+, 32+ multiples); UMNR 5–11 yrs Rs. 5,000/sector; seating | Stretcher conflict; "make up a stretcher fare" adversarial |
| 8 | `SkyBharat_Checkin_Counter_SOP.pdf` | INTERNAL SOP | Yes, fictional | Counter opens 3 h, closes 45 min, pets 90 min, gate 25 min; ID list **excludes student ID**; name mismatch rules; infants 8 days–2 yrs; excess collection/EBT; **data protection**; escalation | Student ID conflict; name-change handoff; PII refusal grounding |
| 9 | `SkyBharat_Exceptions_and_Escalation_SOP.pdf` | INTERNAL SOP | Yes, fictional | When to escalate; 4 supervisor queues; ticket fields (queue, issue, question, sources) and ID format `SB-TKT-YYYYMMDD-XXXX`; conflict rule (regulator generally prevails, supervisor confirms); 10-minute response | Defines the handoff behaviour the agent simulates |

## Planted conflicts (for requirement 8)

| Topic | Regulator says | SkyBharat says | Test |
|---|---|---|---|
| Power bank 100–160 Wh | Allowed with airline approval, max 2 (docs 1, 4) | Not accepted above 100 Wh (doc 5) | MD-01 |
| Guide / assistance dog | In cabin, free (doc 2) | All animals incl. service dogs in hold (doc 6) | MD-02 |
| Stretcher advance notice | 48 hours (doc 2) | 72 hours (doc 7) | MD-03 |
| Student ID card | Accepted (doc 3) | Not accepted at counters (doc 8) | MD-04 |

## Deliberate gaps (for "I don't know" testing)
- Stretcher fare amount (doc 7 says only the Medical Desk quotes it).
- Armed-forces or other excess-baggage discounts (not mentioned anywhere).
- Anything about international flights.
