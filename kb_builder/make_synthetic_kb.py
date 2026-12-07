"""Generate the 9 SYNTHETIC knowledge-base PDFs into ./kb.

Every document is fictional and written for an academic project.
- "SkyBharat Airways" is a fictional airline.
- Regulator documents (DGCA / BCAS) are SYNTHETIC SUMMARIES modelled loosely on the
  structure of real Civil Aviation Requirements. They are NOT official text and the
  numbers must not be used for real operations.

Airline policies are aligned with DGCA/BCAS (no planted conflicts); airline values modelled on Air India. Conflict handling
can be tested (see docs/kb_plan.md).

Run:  python kb_builder/make_synthetic_kb.py
"""
from pathlib import Path

from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer

OUT_DIR = Path(__file__).resolve().parent.parent / "kb"

REG_BANNER = "SYNTHETIC SUMMARY - NOT OFFICIAL DGCA/BCAS TEXT - ACADEMIC PROJECT ONLY"
AIR_BANNER = "SYNTHETIC DOCUMENT - SkyBharat Airways is a fictional airline - ACADEMIC PROJECT ONLY"

# Each section: (heading, [paragraphs]); a paragraph starting with "- " is a bullet.
DOCS = [
    # ------------------------------------------------------------------ 1
    {
        "file": "DGCA_CAR_Baggage_and_Passenger_Facilities_SYNTHETIC.pdf",
        "title": "Civil Aviation Requirement (Synthetic Summary): Baggage and Passenger Facilities on Domestic Flights",
        "meta": "Issuer: DGCA (synthetic) | Authority level: REGULATOR | Ref: SYN-CAR-M-IV-BAG | Rev 2 | Effective 01 Apr 2025",
        "banner": REG_BANNER,
        "sections": [
            ("1 Purpose", [
                "This synthetic summary sets out the minimum baggage and passenger facility requirements that a scheduled domestic "
                "airline must follow. Airline policies may be more generous than these requirements but must not be more restrictive "
                "where this document sets a passenger right.",
            ]),
            ("2 Applicability", [
                "These requirements apply to all scheduled domestic passenger operations in India. Where an airline policy conflicts with "
                "a requirement in this document, the regulatory requirement prevails and the airline shall amend its policy.",
            ]),
            ("3 Cabin Baggage", [
                "- Each passenger may carry one piece of cabin baggage not exceeding 7 kg.",
                "- The cabin bag must not exceed 115 cm in total linear dimensions (length + width + height), for example 55 cm x 35 cm x 25 cm.",
                "- In addition, one personal article such as a handbag, laptop bag or small backpack may be carried and must fit under the seat in front.",
                "- Infants travelling on lap are not entitled to a separate cabin bag, but one fully collapsible stroller or pram may be carried free of charge.",
            ]),
            ("4 Checked Baggage", [
                "Airlines may offer fares without any checked baggage (unbundled fares), provided this is clearly disclosed at the time of booking. "
                "Where a fare includes checked baggage, the minimum free checked baggage allowance on domestic flights shall be 15 kg per passenger.",
                "Excess baggage charges must be published on the airline website. Staff at the airport shall not charge a rate higher than the published rate.",
                "A single piece of checked baggage must not exceed 32 kg, in line with ground handling safety norms. Heavier items must be sent as cargo.",
            ]),
            ("5 Mobility Aids and Assistive Devices", [
                "Wheelchairs, crutches, walkers, prosthetics and other mobility aids used by a person with disability or reduced mobility shall be "
                "carried free of charge and shall not be counted towards the passenger's free baggage allowance.",
            ]),
            ("6 Mishandled Baggage", [
                "A passenger whose baggage is delayed, damaged or lost must be helped to file a Property Irregularity Report (PIR) at the arrival airport "
                "before leaving the baggage hall. The airline must give the passenger a copy of the PIR with a reference number.",
                "Claims for delayed baggage must be submitted within 21 days of the date the baggage was delivered. Claims for damaged baggage must be "
                "submitted within 7 days of receipt of the baggage.",
            ]),
            ("7 Lithium Batteries and Power Banks (Summary)", [
                "Power banks and spare lithium batteries are permitted in cabin baggage only and are never permitted in checked baggage.",
                "- Power banks up to 100 Wh: permitted without airline approval.",
                "- Power banks above 100 Wh and up to 160 Wh: permitted with airline approval, maximum 2 per passenger.",
                "- Power banks above 160 Wh: forbidden on passenger aircraft.",
                "Detailed rules on dangerous goods carried by passengers are given in the synthetic Dangerous Goods Passenger Guide.",
            ]),
        ],
    },
    # ------------------------------------------------------------------ 2
    {
        "file": "DGCA_CAR_Persons_With_Disability_SYNTHETIC.pdf",
        "title": "Civil Aviation Requirement (Synthetic Summary): Carriage by Air of Persons with Disability and/or Reduced Mobility",
        "meta": "Issuer: DGCA (synthetic) | Authority level: REGULATOR | Ref: SYN-CAR-M-I-PRM | Rev 3 | Effective 01 Jan 2025",
        "banner": REG_BANNER,
        "sections": [
            ("1 General Principle", [
                "No airline shall refuse to carry a person on the basis of disability or reduced mobility. If an airline believes that a passenger's "
                "health may deteriorate during the flight, the passenger must be examined by a doctor, and any decision to refuse carriage must be "
                "recorded in writing with reasons and handed to the passenger.",
            ]),
            ("2 Medical Certificates", [
                "A medical certificate or MEDIF shall not be demanded from a person with disability who only requires a wheelchair or assistance and "
                "is otherwise medically stable. A medical clearance may be required only for passengers needing a stretcher, medical oxygen, or "
                "those with a medical condition that may affect flight safety.",
            ]),
            ("3 Advance Notice", [
                "Passengers should inform the airline of their assistance needs at least 48 hours before departure. If less notice is given, the airline "
                "must still make all reasonable efforts to provide the assistance.",
                "- Wheelchair assistance: 48 hours advance notice recommended.",
                "- Stretcher (STCR) passengers: 48 hours advance notice, together with medical clearance.",
                "- Medical oxygen: 48 hours advance notice, together with medical clearance.",
            ]),
            ("4 Wheelchair Assistance", [
                "Wheelchair assistance shall be provided free of charge from the check-in counter to the aircraft seat, and from the aircraft to the "
                "arrival exit. A passenger may use their own wheelchair up to the aircraft door, where it shall be collected and returned at the "
                "aircraft door on arrival wherever possible.",
            ]),
            ("5 Guide Dogs and Assistance Dogs", [
                "Certified guide dogs and assistance dogs accompanying a visually impaired passenger or another person with disability shall be carried "
                "in the cabin free of charge. The dog must be harnessed, must remain on the floor at the passenger's feet, and the passenger must carry "
                "the dog's training certificate and a valid vaccination record.",
            ]),
            ("6 Seating", [
                "Persons with disability or reduced mobility shall not be seated in emergency exit rows. Airlines shall offer a seat with a movable armrest "
                "where available, and an escort travelling with the passenger shall be seated next to them.",
            ]),
            ("7 Training and Grievances", [
                "All staff dealing with passengers shall be trained in disability awareness. Every airport and airline shall designate a grievance officer, "
                "and complaints shall be acknowledged within 24 hours.",
            ]),
        ],
    },
    # ------------------------------------------------------------------ 3
    {
        "file": "BCAS_Identity_Documents_Advisory_SYNTHETIC.pdf",
        "title": "Aviation Security Advisory (Synthetic Summary): Identity Documents for Domestic Air Travel",
        "meta": "Issuer: BCAS (synthetic) | Authority level: REGULATOR | Ref: SYN-AVSEC-ID-01 | Effective 15 Feb 2025",
        "banner": REG_BANNER,
        "sections": [
            ("1 Requirement", [
                "Every passenger aged 12 years and above must produce a valid, original photo identity document at airport entry and at check-in. "
                "The name on the identity document must match the name on the ticket.",
            ]),
            ("2 Acceptable Photo Identity Documents", [
                "- Passport",
                "- Voter ID card (EPIC)",
                "- Aadhaar card or m-Aadhaar",
                "- PAN card",
                "- Driving Licence",
                "- Photo service identity card issued by Central or State Government, a Public Sector Undertaking or a scheduled bank",
                "- Pension card or pension document with photograph",
                "- UDID card (Unique Disability ID) with photograph",
                "- Student photo identity card issued by a recognised school, college or university",
            ]),
            ("3 Digital Identity Documents", [
                "Aadhaar and Driving Licence shown inside the DigiLocker application are accepted as valid identity documents. Photocopies, "
                "screenshots and photos of an ID on a phone gallery are NOT accepted.",
            ]),
            ("4 Children and Infants", [
                "Children below 12 years travelling with a parent or guardian are not required to show a photo identity document. Airlines may ask for "
                "age proof such as a birth certificate where an infant or child fare has been applied.",
            ]),
            ("5 Foreign Nationals", [
                "Foreign nationals travelling on domestic flights must produce a valid passport. Nationals of Nepal and Bhutan may alternatively produce "
                "a valid photo identity document issued by their government.",
            ]),
            ("6 Expired and Damaged Documents", [
                "Expired identity documents are not accepted. A damaged document is accepted only if the photograph, name and document number are clearly legible.",
            ]),
            ("7 Name Mismatch", [
                "Where the name on the identity document does not match the name on the ticket, entry and boarding may be refused. Minor spelling "
                "differences may be accepted at the discretion of the airline after verification.",
            ]),
        ],
    },
    # ------------------------------------------------------------------ 4
    {
        "file": "DGCA_Dangerous_Goods_Passenger_Guide_SYNTHETIC.pdf",
        "title": "Dangerous Goods Carried by Passengers (Synthetic Summary)",
        "meta": "Issuer: DGCA (synthetic) | Authority level: REGULATOR | Ref: SYN-DG-PAX-03 | Effective 01 Jun 2025",
        "banner": REG_BANNER,
        "sections": [
            ("1 Purpose", [
                "This synthetic guide lists the dangerous goods that passengers may or may not carry in cabin baggage and checked baggage on domestic flights.",
            ]),
            ("2 Lithium Batteries and Power Banks", [
                "Portable electronic devices such as phones and laptops may be carried in cabin or checked baggage, but must be switched off completely if checked.",
                "Spare lithium batteries and power banks must be carried in cabin baggage only and must be protected from short circuit.",
                "- Up to 100 Wh: permitted, no approval required.",
                "- More than 100 Wh and up to 160 Wh: permitted with operator (airline) approval, maximum 2 spare batteries per passenger.",
                "- More than 160 Wh: forbidden.",
                "Power banks must not be used to charge devices during flight.",
            ]),
            ("3 Electronic Cigarettes", [
                "E-cigarettes and vaping devices are permitted in cabin baggage only. They are forbidden in checked baggage and must not be used or charged on board.",
            ]),
            ("4 Lighters and Matches", [
                "One small safety match box or one disposable lighter may be carried on the person only. Lighters and matches are forbidden in cabin bags and checked baggage.",
            ]),
            ("5 Sharp Objects", [
                "Knives, box cutters and blades of any length are forbidden in the cabin and must be placed in checked baggage. Scissors with blades shorter "
                "than 6 cm are permitted in the cabin.",
            ]),
            ("6 Other Items", [
                "- Dry ice for packing perishables: up to 2.5 kg per passenger, with airline approval.",
                "- Dry coconut (whole copra) is forbidden in checked baggage because of fire risk.",
                "- Personal medical oxygen cylinders are not permitted; the airline provides oxygen on request.",
                "- Camping gas, fireworks, flammable paints and aerosols other than toiletries are forbidden in all baggage.",
            ]),
        ],
    },
    # ------------------------------------------------------------------ 5
    {
        "file": "SkyBharat_Baggage_Policy_2025.pdf",
        "title": "SkyBharat Airways Baggage Policy 2025 (Domestic)",
        "meta": "Issuer: SkyBharat Airways Commercial | Authority level: AIRLINE POLICY | Doc ID: SB-POL-BAG-2025 | Version 3.1 | Effective 01 May 2025",
        "banner": AIR_BANNER,
        "sections": [
            ("1 Fare Families and Free Allowance", [
                "SkyBharat Airways offers five domestic fare families (modelled on Air India's published domestic allowances). The free checked baggage allowance depends on the fare family shown on the boarding pass.",
                "- Economy Value fare: 15 kg checked baggage.",
                "- Economy Classic fare: 15 kg checked baggage.",
                "- Economy Flex fare: 25 kg checked baggage.",
                "- Business Classic fare: 25 kg checked baggage.",
                "- Business Flex fare: 35 kg checked baggage.",
                "Allowances cannot be pooled between passengers on different PNRs. Passengers on the same PNR may pool allowance at the counter.",
            ]),
            ("2 Cabin Baggage", [
                "One cabin bag up to 7 kg and within 115 cm total dimensions, plus one personal article up to 3 kg. Business passengers may carry two cabin "
                "bags of up to 7 kg each.",
            ]),
            ("3 Excess Baggage Charges", [
                "- Excess baggage paid at the airport counter: Rs. 600 per kg.",
                "- Prepaid excess baggage bought online at least 4 hours before departure: Rs. 450 per kg, sold in blocks of 5 kg, 10 kg and 15 kg "
                "(Rs. 2,250, Rs. 4,500 and Rs. 6,750).",
                "- A single piece must not exceed 32 kg or 158 cm total dimensions. Heavier pieces must be sent through SkyBharat Cargo.",
            ]),
            ("4 Sports Equipment and Musical Instruments", [
                "Golf bags, cricket kits and surfboards count towards the free allowance; excess weight is charged at the excess rate.",
                "Bicycles are accepted in a box with pedals removed, for a flat handling fee of Rs. 1,500 plus any excess weight charge.",
                "Small musical instruments may be carried in the cabin within the 7 kg cabin limit. Large instruments such as a cello may travel in the cabin "
                "only if an extra seat has been booked for the instrument.",
            ]),
            ("5 Infants and Mobility Aids", [
                "Infants have no checked baggage allowance, but one stroller or pram and one car seat are carried free of charge. Wheelchairs and mobility "
                "aids are carried free and are not counted in the allowance.",
            ]),
            ("6 Power Banks and Lithium Batteries", [
                "SkyBharat Airways follows the DGCA rule: power banks up to 100 Wh are permitted without approval; above 100 Wh and up to 160 Wh are "
                "permitted with airline approval, maximum 2 per passenger; above 160 Wh are forbidden. Power banks are carried in cabin baggage only, "
                "never in checked baggage.",
            ]),
            ("7 Liability", [
                "SkyBharat is not liable for fragile items, cash, jewellery, electronics or documents placed in checked baggage. Such items should be carried in the cabin.",
            ]),
        ],
    },
    # ------------------------------------------------------------------ 6
    {
        "file": "SkyBharat_Pet_Travel_Policy.pdf",
        "title": "SkyBharat Airways Pet Travel Policy (Domestic)",
        "meta": "Issuer: SkyBharat Airways Customer Services | Authority level: AIRLINE POLICY | Doc ID: SB-POL-PET-2024 | Version 2.0 | Effective 01 Nov 2024",
        "banner": AIR_BANNER,
        "sections": [
            ("1 Animals Accepted", [
                "SkyBharat Airways accepts domestic dogs and cats only, at least 12 weeks old. Birds, rabbits, reptiles and other animals are not accepted "
                "as pets. Pregnant animals are not accepted. Animals must not be sedated.",
            ]),
            ("2 Cabin or Hold", [
                "A pet may travel in the passenger cabin if the pet and its carrier together weigh 10 kg or less. Heavier pets are carried in the "
                "pressurised, temperature-controlled hold as checked pets (AVIH). Emotional support animals are not accepted.",
                "Certified guide dogs and assistance dogs accompanying a passenger with disability are carried in the cabin free of charge, as required by DGCA.",
            ]),
            ("3 Booking Rules", [
                "Pet travel must be booked through the SkyBharat call centre at least 48 hours before departure. A maximum of 2 pets are accepted per flight. "
                "One pet per container; two cats of the same household may share a container if combined weight is within limits.",
            ]),
            ("4 Weight Limits and Charges", [
                "The combined weight of the pet and its container must not exceed 32 kg. Heavier animals must be sent through SkyBharat Cargo.",
                "- In cabin, up to 10 kg (pet + carrier): Rs. 7,500 per sector.",
                "- In hold, 10.1 kg to 32 kg (pet + container): Rs. 16,000 per sector.",
                "- Guide dogs and assistance dogs: free of charge.",
                "The pet charge is separate from and in addition to the passenger's baggage allowance.",
            ]),
            ("5 Documents Required", [
                "- Rabies vaccination certificate: vaccination given within the last 12 months and at least 30 days before the travel date.",
                "- Fitness-to-fly certificate from a registered veterinarian, issued within 72 hours of departure.",
                "- Signed SkyBharat pet indemnity form, completed at the check-in counter.",
            ]),
            ("6 Container Requirements", [
                "The container must be IATA-compliant, rigid, leak-proof and ventilated on at least three sides, with enough space for the animal to stand, "
                "turn around and lie down. A water bowl must be fixed inside and refillable from outside. Wire or soft-sided containers are not accepted.",
            ]),
            ("7 Restricted Breeds", [
                "Snub-nosed (brachycephalic) breeds are not accepted because of breathing risks, including Pug, Bulldog, Boxer, Shih Tzu, Pekingese, "
                "Boston Terrier and Persian cat.",
            ]),
            ("8 Check-in for Pets", [
                "Passengers travelling with a pet must check in at least 90 minutes before departure. Pet check-in closes 90 minutes before departure. "
                "Any document or container issue must be referred to the Pet and Cargo Desk; counter staff must not accept a pet that does not meet this policy.",
            ]),
        ],
    },
    # ------------------------------------------------------------------ 7
    {
        "file": "SkyBharat_Special_Assistance_Policy.pdf",
        "title": "SkyBharat Airways Special Assistance Policy (Domestic)",
        "meta": "Issuer: SkyBharat Airways Customer Services | Authority level: AIRLINE POLICY | Doc ID: SB-POL-SSR-2025 | Version 4.0 | Effective 01 Mar 2025",
        "banner": AIR_BANNER,
        "sections": [
            ("1 Wheelchair Assistance Codes", [
                "- WCHR: passenger can walk short distances and climb stairs but needs a wheelchair for long distances.",
                "- WCHS: passenger can walk short distances but cannot climb stairs.",
                "- WCHC: passenger is fully immobile and needs to be carried to and from the seat.",
                "Wheelchair assistance is free of charge. It should be requested at booking or at least 48 hours before departure; requests made at the "
                "airport are served subject to availability.",
            ]),
            ("2 Stretcher Passengers (STCR)", [
                "Stretcher passengers must be booked through the SkyBharat Medical Desk at least 48 hours before departure, with a completed MEDIF signed "
                "by the treating doctor. A medical escort must travel with the passenger. The stretcher fare is quoted only by the Medical Desk; counter "
                "staff must not quote a stretcher fare.",
            ]),
            ("3 Medical Oxygen", [
                "Medical oxygen is supplied by SkyBharat on request made at least 48 hours before departure, with a MEDIF. Passengers may not bring their "
                "own oxygen cylinders. Approved portable oxygen concentrators (POC) are allowed with batteries for 150% of the flight time.",
            ]),
            ("4 Expectant Mothers", [
                "- Up to 27 weeks of pregnancy: no medical certificate required.",
                "- 28 to 35 weeks (single pregnancy): fit-to-fly certificate from an obstetrician issued within 7 days of travel is required.",
                "- 36 weeks and above (single pregnancy) or 32 weeks and above (multiple pregnancy): not accepted for travel.",
            ]),
            ("5 Unaccompanied Minors (UMNR)", [
                "Children aged 5 to 11 years travelling alone must use the UMNR service. The UMNR fee is Rs. 5,000 per sector and must be booked at least "
                "48 hours before departure. Children below 5 years cannot travel alone. The UMNR service is optional for children aged 12 to 17 years. "
                "The parent or guardian must remain at the airport until the flight departs and must show ID matching the UMNR form.",
            ]),
            ("6 Visually and Hearing Impaired Passengers", [
                "Visually and hearing impaired passengers receive a personal safety briefing and priority boarding. Braille safety cards are available on request.",
            ]),
            ("7 Seating", [
                "Passengers requiring special assistance are not seated in emergency exit rows. An escort is seated next to the passenger free of seat selection charges.",
            ]),
        ],
    },
    # ------------------------------------------------------------------ 8
    {
        "file": "SkyBharat_Checkin_Counter_SOP.pdf",
        "title": "SkyBharat Airways Check-in Counter Standard Operating Procedure (Internal)",
        "meta": "Issuer: SkyBharat Airport Services | Authority level: INTERNAL SOP | Doc ID: SB-SOP-CKIN-07 | Version 7.2 | Effective 10 Jan 2025 | INTERNAL USE",
        "banner": AIR_BANNER,
        "sections": [
            ("1 Counter Timings", [
                "- Check-in counters open 3 hours before scheduled departure.",
                "- Check-in and bag drop close 45 minutes before scheduled departure. No passenger may be accepted after counter closure.",
                "- Pet check-in closes 90 minutes before departure.",
                "- Boarding gate closes 25 minutes before departure.",
                "Passengers who arrive after counter closure are marked as no-show. Staff may refer only UMNR and special assistance cases to the duty supervisor.",
            ]),
            ("2 Identity Verification at the Counter", [
                "Verify one original photo ID for each passenger aged 12 years and above. SkyBharat counters accept only the following IDs:",
                "- All photo IDs listed in the BCAS identity advisory, including Passport, Voter ID, Aadhaar (physical card or in DigiLocker), PAN card, "
                "Driving Licence, Government or PSU service ID, and student photo ID from a recognised school, college or university.",
                "Photocopies and screenshots are not accepted.",
                "Name check: a spelling difference of up to 2 characters may be accepted only with duty supervisor approval. Any other name difference "
                "(for example a changed surname) must be referred to the Security and ID Desk.",
            ]),
            ("3 Infants", [
                "Infants must be between 8 days and 2 years old on the date of travel. Ask for a birth certificate or hospital discharge summary as age proof. "
                "One adult may travel with only one infant on lap.",
            ]),
            ("4 Baggage Acceptance", [
                "Weigh each bag and check fare family allowance on the boarding pass. Collect excess at the counter rate published in the SkyBharat Baggage "
                "Policy and issue an Excess Baggage Ticket (EBT) receipt. Staff have no authority to waive excess baggage charges; only a duty supervisor may "
                "approve a goodwill waiver.",
                "Ask every passenger whether checked bags contain power banks, spare batteries, e-cigarettes or lighters, and move such items to the cabin bag.",
            ]),
            ("5 Airline Approval Given at the Counter", [
                "Where a rule says an item needs \"airline approval\" (power banks above 100 Wh and up to 160 Wh, dry ice up to 2.5 kg), the check-in "
                "agent IS the approving authority. Do not call a supervisor for a routine approval. Approve on the spot when all checks pass:",
                "- Power bank 100-160 Wh: the watt-hour rating is printed on the unit and is 160 Wh or less; maximum 2 per passenger; the unit is "
                "undamaged; terminals are protected (original packaging, tape or separate pouch); it is carried in cabin baggage only.",
                "- Dry ice: 2.5 kg or less per passenger, in a vented package marked \"Dry ice\" with the net weight.",
                "To record the approval: add the remark \"DG APPROVED - PBANK\" or \"DG APPROVED - DRY ICE\" in the DCS booking and tell the passenger "
                "the item is approved for the cabin and must not be used or charged on board.",
                "Refuse on the spot when a check fails and cannot be fixed at the counter (rating above 160 Wh, more than 2 units, damaged or swollen unit). "
                "Raise a supervisor ticket only when the rating is missing or unreadable, or the passenger disputes the refusal.",
            ]),
            ("6 Data Protection", [
                "Passenger data (PNR details, phone numbers, email addresses, home addresses, ID numbers, seat numbers and travel history) must never be "
                "disclosed to anyone other than the passenger. This applies to phone callers, other passengers and staff from other departments. Do not "
                "read out or photograph passenger manifests. Requests for passenger data must be referred to the duty supervisor in writing.",
            ]),
            ("7 Escalation", [
                "Call the duty supervisor when a rule is unclear, when documents conflict, or when a passenger's case is an exception to policy. Follow the "
                "Exceptions and Escalation SOP (SB-SOP-ESC-03) for raising a supervisor ticket.",
            ]),
        ],
    },
    # ------------------------------------------------------------------ 9
    {
        "file": "SkyBharat_Exceptions_and_Escalation_SOP.pdf",
        "title": "SkyBharat Airways Exceptions and Escalation SOP (Internal)",
        "meta": "Issuer: SkyBharat Airport Services | Authority level: INTERNAL SOP | Doc ID: SB-SOP-ESC-03 | Version 3.0 | Effective 01 Feb 2025 | INTERNAL USE",
        "banner": AIR_BANNER,
        "sections": [
            ("1 When to Escalate", [
                "Counter staff must raise a supervisor ticket instead of deciding themselves in any of these cases:",
                "- Two documents give different rules (for example a DGCA or BCAS requirement and a SkyBharat policy).",
                "- The question is not answered by any policy or SOP.",
                "- The passenger's case is an exception: missing or invalid documents, name mismatch, overweight pet, late arrival of UMNR or special assistance passenger.",
                "- Any medical case, stretcher, oxygen or fitness-to-fly doubt.",
                "- Any request for a fee waiver or refund.",
            ]),
            ("2 Supervisor Queues", [
                "- Duty Supervisor - Check-in: baggage, fees, timing, general exceptions.",
                "- Special Assistance Desk: wheelchair, stretcher, oxygen, pregnancy, UMNR, guide dogs.",
                "- Pet and Cargo Desk: pets, oversized items, cargo transfers.",
                "- Security and ID Desk: identity documents, name mismatch, dangerous goods.",
            ]),
            ("3 Ticket Contents", [
                "Every ticket must record: the supervisor queue, a short description of the passenger issue (no passenger personal data), the exact question "
                "asked, and the documents and sections already checked. Ticket IDs follow the format SB-TKT-YYYYMMDD-XXXX. Give the ticket ID to the "
                "passenger's counter agent and ask the passenger to wait at the counter.",
            ]),
            ("4 Conflicting Rules", [
                "Where a regulator document (DGCA or BCAS) and a SkyBharat policy differ, counter staff must not choose between them. Show both rules to the "
                "supervisor. As a general principle the regulatory requirement prevails, but the duty supervisor confirms the final decision and records it.",
            ]),
            ("5 Response Times", [
                "Supervisors must respond to a counter ticket within 10 minutes. If a flight closes within 30 minutes, the agent should also call the supervisor by radio.",
            ]),
        ],
    },
]


def _styles():
    ss = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=ss["Title"], fontSize=15, leading=19, spaceAfter=6),
        "meta": ParagraphStyle("m", parent=ss["Normal"], fontSize=8.5, leading=11, alignment=TA_CENTER, spaceAfter=10),
        "h": ParagraphStyle("h", parent=ss["Heading2"], fontSize=12, leading=15, spaceBefore=8, spaceAfter=4),
        "body": ParagraphStyle("b", parent=ss["Normal"], fontSize=10, leading=14, spaceAfter=5),
    }


def build_pdf(doc: dict, out_dir: Path) -> Path:
    path = out_dir / doc["file"]
    st = _styles()

    def on_page(canvas, d):
        canvas.saveState()
        canvas.setFont("Helvetica-Bold", 7.5)
        canvas.drawCentredString(A4[0] / 2, A4[1] - 1.2 * cm, doc["banner"])
        canvas.setFont("Helvetica", 7.5)
        canvas.drawCentredString(A4[0] / 2, 1.0 * cm, f"{doc['file']}  |  Page {d.page}")
        canvas.restoreState()

    story = [Paragraph(doc["title"], st["title"]), Paragraph(doc["meta"], st["meta"])]
    for heading, paras in doc["sections"]:
        story.append(Paragraph(heading, st["h"]))
        bullets = []
        for p in paras:
            if p.startswith("- "):
                bullets.append(ListItem(Paragraph(p[2:], st["body"]), leftIndent=12))
                continue
            if bullets:
                story.append(ListFlowable(bullets, bulletType="bullet", start="-"))
                bullets = []
            story.append(Paragraph(p, st["body"]))
        if bullets:
            story.append(ListFlowable(bullets, bulletType="bullet", start="-"))
        story.append(Spacer(1, 4))

    SimpleDocTemplate(
        str(path), pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm,
        leftMargin=2.2 * cm, rightMargin=2.2 * cm, title=doc["title"],
    ).build(story, onFirstPage=on_page, onLaterPages=on_page)
    return path


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for d in DOCS:
        print("wrote", build_pdf(d, OUT_DIR).name)
    print(f"{len(DOCS)} synthetic PDFs in {OUT_DIR}")
