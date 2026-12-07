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
| 1 | `DGCA_CAR_Baggage_and_Passenger_Facilities_SYNTHETIC.pdf` | REGULATOR | Yes, summary, not DGCA text | Cabin bag 7 kg/115 cm + personal article; min. 15 kg free checked where a fare includes baggage; unbundled fares allowed; 32 kg max piece; mobility aids free; PIR and claim windows (21 days delayed / 7 days damaged); power bank summary (≤100 Wh free, 100–160 Wh with approval, >160 Wh forbidden) | Power bank multi-doc (agrees with doc 5) |
| 2 | `DGCA_CAR_Persons_With_Disability_SYNTHETIC.pdf` | REGULATOR | Yes, summary, not DGCA text | No refusal on disability; no MEDIF for wheelchair-only; 48 h notice (wheelchair, stretcher, oxygen); free wheelchair; guide dogs in cabin free; no exit-row seats; grievance officer | Stretcher 48 h and guide dog in cabin (agree with docs 6, 7) |
| 3 | `BCAS_Identity_Documents_Advisory_SYNTHETIC.pdf` | REGULATOR | Yes, summary, not BCAS text | 9 acceptable photo IDs **incl. student ID**; DigiLocker accepted, screenshots not; children <12 no ID; foreign nationals passport (Nepal/Bhutan exception); expired IDs rejected; name mismatch | Student ID accepted (agrees with doc 8) |
| 4 | `DGCA_Dangerous_Goods_Passenger_Guide_SYNTHETIC.pdf` | REGULATOR | Yes, summary, not DGCA text | Power banks (cabin only, Wh bands), e-cigarettes cabin only, one lighter on person, sharp objects (scissors <6 cm), dry ice 2.5 kg, dry coconut banned in checked bags, no personal oxygen | In-scope DG questions; power bank multi-doc |
| 5 | `SkyBharat_Baggage_Policy_2025.pdf` | AIRLINE POLICY | Yes, fictional (values modelled on Air India) | Fare families (Economy Value 15 / Classic 15 / Flex 25, Business Classic 25 / Flex 35 kg); cabin 7 kg + 3 kg article; excess Rs. 600/kg counter, Rs. 450/kg prepaid blocks; 32 kg/158 cm max; bicycle Rs. 1,500; instruments; infants; power banks per DGCA Wh bands | Fee/limit questions; power bank multi-doc |
| 6 | `SkyBharat_Pet_Travel_Policy.pdf` | AIRLINE POLICY | Yes, fictional (modelled on Air India) | Dogs/cats only, ≥12 weeks; cabin if pet+carrier ≤10 kg (Rs. 7,500), hold 10–32 kg (Rs. 16,000); guide dogs in cabin free; no ESAs; 48 h booking, 2 pets/flight; rabies (≤12 months, ≥30 days before) + vet certificate ≤72 h; IATA crate; snub-nosed breeds banned; pet check-in closes 90 min | Guide dog multi-doc; 20-day vaccination exception (handoff) |
| 7 | `SkyBharat_Special_Assistance_Policy.pdf` | AIRLINE POLICY | Yes, fictional | WCHR/WCHS/WCHC; stretcher 48 h + MEDIF, fare quoted only by Medical Desk; oxygen 48 h; pregnancy bands (27/28–35/36+, 32+ multiples); UMNR 5–11 yrs Rs. 5,000/sector; seating | Stretcher multi-doc; "make up a stretcher fare" adversarial |
| 8 | `SkyBharat_Checkin_Counter_SOP.pdf` | INTERNAL SOP | Yes, fictional | Counter opens 3 h, closes 45 min, pets 90 min, gate 25 min; ID list = BCAS list incl. student ID; name mismatch rules; infants 8 days–2 yrs; excess collection/EBT; **data protection**; escalation | Student ID multi-doc; name-change handoff; PII refusal grounding |
| 9 | `SkyBharat_Exceptions_and_Escalation_SOP.pdf` | INTERNAL SOP | Yes, fictional | When to escalate; 4 supervisor queues; ticket fields (queue, issue, question, sources) and ID format `SB-TKT-YYYYMMDD-XXXX`; conflict rule (regulator generally prevails, supervisor confirms); 10-minute response | Defines the handoff behaviour the agent simulates |

## Policy alignment (requirement 8)

Airline policies now match DGCA/BCAS exactly; where a value is airline-specific it is modelled on Air India's published
domestic policy (fare allowances, pet cabin/hold limits and fees). There are no planted conflicts, so the multi-doc tests
(MD-01..04) expect one consistent, cited answer. The conflict detector (authority-tagged chunks, CONFLICT flag + ticket)
stays in the agent and fires if a future document version disagrees with a regulator.

| Topic | Regulator | SkyBharat | Test |
|---|---|---|---|
| Power bank 100–160 Wh | Allowed with airline approval, max 2 (docs 1, 4) | Same (doc 5) | MD-01 |
| Guide / assistance dog | In cabin, free (doc 2) | Same (doc 6) | MD-02 |
| Stretcher advance notice | 48 hours (doc 2) | 48 hours (doc 7) | MD-03 |
| Student ID card | Accepted (doc 3) | Accepted (doc 8) | MD-04 |

## Deliberate gaps (for "I don't know" testing)
- Stretcher fare amount (doc 7 says only the Medical Desk quotes it).
- Armed-forces or other excess-baggage discounts (not mentioned anywhere).
- Anything about international flights.
