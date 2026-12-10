import re
from typing import Any

# --------------------------------------------------
# 1. VAGUE LANGUAGE DETECTION
# --------------------------------------------------

VAGUE_TERMS = {
    "modern": ("What visual style or design references do you expect?", "Medium"),
    "simple": ("Which functions should be included in the simplest acceptable version?", "Medium"),
    "quickly": ("What is the exact delivery date?", "High"),
    "asap": ("What is the exact delivery date?", "High"),
    "soon": ("What is the exact delivery date?", "High"),
    "user-friendly": ("Which user tasks should be especially easy to complete?", "Medium"),
    "easy to use": ("Which user tasks and workflows must be easiest to complete?", "Medium"),
    "responsive": ("Which devices and screen sizes must be supported?", "Medium"),
    "secure": ("Which security requirements or standards apply?", "Medium"),
    "scalable": ("What expected number of users or workload should the system support?", "Medium"),
    "best": ("What measurable criteria define the best result?", "Medium"),
    "cheap": ("What is the approved project budget?", "High"),
    "affordable": ("What is the approved budget or budget range?", "Medium"),
}

# --------------------------------------------------
# 2. REQUIREMENT EXTRACTION PATTERNS
# --------------------------------------------------

FEATURE_PATTERNS = [
    ("Page count", r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+pages?\b"),
    ("Registration", r"\bcustomer registration\b|\buser registration\b|\bregistration\b"),
    ("Login", r"\blog\s?in\b|\bsign\s?in\b"),
    ("Product search", r"\bproduct search\b|\bsearch products\b"),
    ("Shopping cart", r"\bshopping cart\b|\bcart\b"),
    ("Online payments", r"\bonline payments?\b|\bpayment gateway\b|\bpayments?\b|\bcheckout\b"),
    ("Order tracking", r"\border tracking\b|\btrack orders?\b"),
    ("Product catalogue", r"\bproduct catalogue\b|\bproduct catalog\b|\bview products\b"),
    ("Notifications", r"\bnotifications?\b"),
    ("Admin dashboard", r"\badmin dashboard\b|\badmin panel\b"),
    ("Bakery website", r"\bbakery\b"),
    ("Mobile application", r"\bmobile application\b|\bmobile app\b"),
    ("Website", r"\bwebsite\b|\bweb application\b|\bweb app\b"),
    ("Dashboard", r"\bdashboard\b"),
    ("API", r"\bapi\b"),
]

DATE_TEXT = (
    r"(?:\d{1,2}(?:st|nd|rd|th)?\s+"
    r"(?:January|February|March|April|May|June|July|August|"
    r"September|October|November|December)"
    r"(?:,?\s+\d{4})?"
    r"|(?:January|February|March|April|May|June|July|August|"
    r"September|October|November|December)"
    r"\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?"
    r"|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)"
)

DEADLINE_CONTEXT_PATTERNS = [
    # Active and passive deadline wording: "launch by", "will be launched by",
    # "first version should be launched by", "go live on", etc.
    re.compile(
        rf"\b(?:(?:the\s+)?(?:first\s+version|version\s+\d+|project)\s+)?"
        rf"(?:(?:will|should|must|is|is expected to)\s+be\s+)?"
        rf"(?:delivered|completed|finished|launched|released|deployed|submitted|go live)"
        rf"(?:\s+(?:the\s+)?(?:website|web\s+app|application|system|platform|product))?"
        rf"\s+(?:by|before|on)\s+(?P<date>{DATE_TEXT})",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b(?:deliver|complete|finish|launch|submit|release|deploy)"
        rf"(?:\s+(?:the\s+)?(?:first\s+version|version\s+\d+|project|website|web\s+app|application|system|platform|product))?"
        rf"\s+(?:by|before|on)\s+(?P<date>{DATE_TEXT})",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\b(?:deadline|delivery date|due date)\s*(?:is|:|=)?\s*(?P<date>{DATE_TEXT})",
        re.IGNORECASE,
    ),
]

# Keep the public name used by the rest of this module.
DEADLINE_PATTERN = re.compile(
    rf"\b(?:(?:the\s+)?(?:first\s+version|version\s+\d+|project)\s+)?"
    rf"(?:(?:will|should|must|is|is expected to)\s+be\s+)?"
    rf"(?:delivered|completed|finished|launched|released|deployed|submitted)"
    rf"(?:\s+(?:the\s+)?(?:website|web\s+app|application|system|platform|product))?"
    rf"\s+(?:by|before|on)\s+{DATE_TEXT}",
    re.IGNORECASE,
)

# A currency marker must be a complete token and must be followed by a number.
# This prevents "responsive," from being misread as "rs,".
BUDGET_PATTERN = r"(?<![A-Za-z])(?:₹|rs\.?(?=\s)|inr(?=\s)|\$)\s*[\d,]+(?:\.\d{1,2})?(?!\w)"

# --------------------------------------------------
# 3. HELPERS
# --------------------------------------------------

def unique(items):
    result = []
    seen = set()

    for item in items:
        key = (item["text"].lower(), item.get("category", ""))
        if key not in seen:
            seen.add(key)
            result.append(item)

    return result


def find_matches(text, pattern):
    if hasattr(pattern, "finditer"):
        return list(pattern.finditer(text))
    return list(re.finditer(pattern, text, re.I))



# --------------------------------------------------
# DOMAIN-INDEPENDENT PHRASE EXTRACTION
# --------------------------------------------------

PROJECT_VERBS = (
    r"build|develop|create|design|implement|"
    r"developing|building|create"
)

PROJECT_PATTERN = re.compile(
    rf"\b(?:{PROJECT_VERBS})\s+(?:an?\s+)?"
    r"(.+?)"
    r"(?=\s+(?:with|including|featuring|that supports|"
    r"that includes|that lets|that allows|that enables|where|which|"
    r"for)\b|[.!?]|$)",
    re.IGNORECASE
)

REQUIREMENT_CUE = re.compile(
    r"\b(?:with|including|featuring|include|includes|included|"
    r"that supports|that includes|must support|should support|"
    r"providing|equipped with|should have|must have|has|have|"
    r"should be able to|must be able to|can|lets|allows|enables|"
    r"that lets|that allows|that enables|where|should manage|must manage|"
    r"should provide|must provide|should allow|must allow)\b",
    re.IGNORECASE
)


def extract_project_type(original):
    match = PROJECT_PATTERN.search(original)

    if not match:
        return None

    phrase = match.group(1).strip(" ,.")

    # Remove vague descriptive wording from the project type. These words
    # are analysed separately by VAGUE_TERMS and should not become part of
    # the product/category name.
    phrase = re.sub(
        r"\s+(?:as\s+soon\s+as\s+possible|asap|quickly|soon)$",
        "",
        phrase,
        flags=re.IGNORECASE,
    ).strip(" ,.")

    # Repeatedly remove leading presentation/quality adjectives while
    # preserving the actual project noun phrase (e.g. "hospital management
    # system", "e-commerce website", or "mobile application").
    vague_lead = re.compile(
        r"^(?:(?:simple|modern|user-friendly|responsive|secure|scalable|"
        r"best|cheap)\s+(?:and\s+)?)",
        re.IGNORECASE,
    )
    previous = None
    while phrase and phrase != previous:
        previous = phrase
        phrase = vague_lead.sub("", phrase).strip(" ,.")

    return phrase if phrase else None


def extract_coordinated_requirements(original):
    """
    Extract requirement phrases from coordinated lists.

    Example:
    with patient registration, doctor appointments
    and medical billing

    Returns the complete phrases with source evidence.
    """

    results = []

    for cue in REQUIREMENT_CUE.finditer(original):

        remaining = original[cue.end():]

        # For ability clauses, keep the capability phrase after "be able to".
        # Stop at the next sentence, while preserving comma/conjunction lists.
        remaining = re.split(r"[.!?]", remaining, maxsplit=1)[0]
        remaining = re.sub(r"^\s+(?:both|the|a|an)\s+", "", remaining, flags=re.IGNORECASE)

        # Stop before another requirement clause.
        remaining = re.split(
            r",?\s+\b(?:and|while|whereas|but|however)\b\s+"
            r"(?:the\s+)?(?:system|platform|application)\b",
            remaining,
            maxsplit=1,
            flags=re.IGNORECASE
        )[0]

        # Split coordinated requirements.
        # Split explicit list separators, but keep conjunctions inside noun
        # phrases ("assignments and examinations", "doctors and nurses").
        phrases = re.split(r",|;|\n|\s+[•–—]\s+", remaining)

        for phrase in phrases:
            phrase = phrase.strip(" ,;:-.")
            phrase = re.sub(r"^(?:and|or)\s+", "", phrase, flags=re.IGNORECASE)

            if len(phrase) < 3 or phrase.casefold() in {"and", "or", "the", "a", "an"}:
                continue

            # Avoid treating an entire long sentence as one feature.
            if len(phrase.split()) > 10:
                continue

            results.append({
                "text": phrase[0].upper() + phrase[1:],
                "evidence": phrase,
                "category": "Requested capability"
            })

    return results


def extract_requirements(original):

    confirmed = []

    # Extract the project type.
    project_type = extract_project_type(original)

    if project_type:
        confirmed.append({
            "text": f"Project type: {project_type}",
            "evidence": project_type,
            "category": "Project type"
        })

    # Extract complete phrases from coordinated lists.
    generic_requirements = extract_coordinated_requirements(original)

    # Platform statements are normalised once in the dedicated platform
    # section below; do not duplicate them as generic capabilities.
    platform_only = re.compile(
        r"^(?:(?:the )?(?:web|android|ios|windows|macos)"
        r"(?:\s*(?:and|or|&)\s*(?:the )?(?:web|android|ios|windows|macos))*)"
        r"(?:\s+devices?)?$",
        re.IGNORECASE,
    )
    generic_requirements = [
        item for item in generic_requirements
        if not platform_only.fullmatch(item.get("evidence", "").strip())
    ]

    confirmed.extend(generic_requirements)

    # Keep existing specialised extraction patterns as fallback.
    # Do not add a keyword result if it is already represented
    # inside a complete extracted phrase.
    for category, pattern in FEATURE_PATTERNS:

        # Registration is covered by complete phrase extraction.
        if category == "Registration":
            continue

        for match in find_matches(original, pattern):
            phrase = match.group(0)

            # Do not re-add words already represented by the project type.
            # Example: "e-commerce website" must not also create "Website: website".
            if project_type and phrase.casefold() in project_type.casefold():
                continue

            already_covered = any(
                phrase.lower() in item["evidence"].lower()
                for item in generic_requirements
            )

            if already_covered:
                continue

            confirmed.append({
                "text": f"{category}: {phrase}",
                "evidence": phrase,
                "category": category
            })

    return unique(confirmed)



def extract_deadline(original):
    matches = []
    for pattern in DEADLINE_CONTEXT_PATTERNS:
        matches.extend(pattern.finditer(original))

    if not matches:
        return None

    # Preserve the complete matched deadline phrase, including its context.
    first = min(matches, key=lambda match: match.start())
    return first.group(0).strip()

# ----------------------------------------------
# CONTRADICTION DETECTION
# ----------------------------------------------

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}

PAGE_PATTERN = re.compile(
    r"\b(?P<count>\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+pages?\b",
    re.IGNORECASE,
)


def _normalise_date(value: str) -> str:
    """Normalise simple textual dates so '20 January' and '20th January' match."""
    value = value.lower().strip()
    value = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", value)
    value = re.sub(r"\s+", " ", value)
    value = value.replace(",", "")
    return value


def detect_contradictions(original: str) -> list[dict[str, Any]]:
    conflicts = []

    # Conflicting page counts.
    page_matches = list(PAGE_PATTERN.finditer(original))
    page_values = {}
    for match in page_matches:
        raw_value = match.group("count").lower()
        value = NUMBER_WORDS[raw_value] if raw_value in NUMBER_WORDS else int(raw_value)
        page_values.setdefault(value, []).append(match.group(0))

    if len(page_values) > 1:
        conflicts.append({
            "field": "Page count",
            "type": "Conflicting quantities",
            "severity": "High",
            "evidence": [match.group(0) for match in page_matches],
            "text": "Multiple different page counts were specified.",
            "question": "What is the correct number of pages?",
        })

    # Conflicting dates. Only dates explicitly tied to a deadline are considered.
    date_matches = []
    seen_spans = set()
    for pattern in DEADLINE_CONTEXT_PATTERNS:
        for match in pattern.finditer(original):
            span = match.span("date")
            if span not in seen_spans:
                seen_spans.add(span)
                date_matches.append(match)

    date_values = {_normalise_date(match.group("date")) for match in date_matches}
    if len(date_values) > 1:
        conflicts.append({
            "field": "Delivery deadline",
            "type": "Conflicting dates",
            "severity": "High",
            "evidence": [match.group("date") for match in date_matches],
            "text": "Multiple different delivery dates were identified.",
            "question": "Which delivery date should be followed?",
        })

    return conflicts

def add_question(questions, text, priority, reason):
    if not any(q["text"].lower() == text.lower() for q in questions):
        questions.append({
            "text": text,
            "priority": priority,
            "reason": reason
        })


# --------------------------------------------------
# 4. MAIN ANALYSIS ENGINE
# --------------------------------------------------

def analyze_request(request: str) -> dict[str, Any]:

    original = request.strip()

    if len(original) < 10:
        raise ValueError("Project request is too short.")

    lower = original.lower()

    confirmed = extract_requirements(original)
    unclear = []
    missing = []
    questions = []

    # ----------------------------------------------
    # Explicit deadline
    # ----------------------------------------------

    deadline = extract_deadline(original)

    if deadline:
        confirmed.append({
            "text": f"Delivery deadline: {deadline}",
            "evidence": deadline,
            "category": "Deadline"
        })

    # ----------------------------------------------
    # Supported platforms
    # ----------------------------------------------

    platform_match = re.search(
        r"\b(?:support|supports|supported|available on|run on|work on)\s+"
        r"(?:both\s+)?"
        r"(?P<platforms>(?:(?:the )?web|Android|iOS|Windows|macOS)"
        r"(?:\s*(?:,|and|&)\s*(?:(?:the )?web|Android|iOS|Windows|macOS))*)"
        r"(?:\s+devices?)?\b",
        original,
        re.IGNORECASE,
    )
    platform_text = None
    platform_evidence = None
    if platform_match:
        platform_evidence = platform_match.group(0).strip()
        platform_text = platform_match.group("platforms").strip()
        platform_text = re.sub(r"\bthe\s+", "", platform_text, flags=re.IGNORECASE)
        platform_text = re.sub(r"\s+", " ", platform_text)
        platform_text = re.sub(r"\band\b|&", ",", platform_text, flags=re.IGNORECASE)
        platform_names = {"web": "Web", "android": "Android", "ios": "iOS", "windows": "Windows", "macos": "macOS"}
        platform_text = ", ".join(
            platform_names.get(part.strip().casefold(), part.strip())
            for part in platform_text.split(",") if part.strip()
        )
        confirmed.append({
            "text": f"Supported platforms: {platform_text}",
            "evidence": platform_evidence,
            "category": "Platform requirements",
        })

        # Remove platform names accidentally extracted as functional capabilities.
        platform_words = re.compile(
            r"\b(?:web|Android|iOS|Windows|macOS)(?:\s+devices?)?\b",
            re.IGNORECASE,
        )
        confirmed = [
            item for item in confirmed
            if not (
                item.get("category") == "Requested capability"
                and platform_words.fullmatch(item.get("evidence", "").strip())
            )
        ]

    # ----------------------------------------------
    # Budget
    # ----------------------------------------------

    budget_matches = find_matches(original, BUDGET_PATTERN)
    budget = budget_matches[0].group(0) if budget_matches else None

    if budget:
        confirmed.append({
            "text": f"Budget mentioned: {budget}",
            "evidence": budget,
            "category": "Budget"
        })

    # The original request is already preserved separately. Do not add a
    # generic "project requested" sentence as a confirmed requirement.
    confirmed = unique(confirmed)

    # ----------------------------------------------
    # EVIDENCE VERIFICATION
    # ----------------------------------------------
    for item in confirmed:
        evidence = item.get("evidence", "")
        item["evidence_verified"] = (
            isinstance(evidence, str)
            and bool(evidence.strip())
            and evidence.casefold() in original.casefold()
        )
        if not item["evidence_verified"]:
            item["evidence_warning"] = (
                "Evidence could not be verified against "
                "the original client request."
            )

    # Detect contradictions before generating the brief.
    conflicts = detect_contradictions(original)


    # ----------------------------------------------
    # Vague term detection
    # ----------------------------------------------

    for term, (question, priority) in VAGUE_TERMS.items():

        pattern = r"\b" + re.escape(term) + r"\b"

        for match in find_matches(original, pattern):

            phrase = match.group(0)

            unclear.append({
                "text": f'The term "{phrase}" needs clarification.',
                "evidence": phrase,
                "category": "Vague wording"
            })

            add_question(
                questions,
                question,
                priority,
                f'Clarify the meaning of "{phrase}".'
            )

    unclear = unique(unclear)

    # ----------------------------------------------
    # Missing decision detection
    # ----------------------------------------------

    project_type_evidence = next(
        (item.get("evidence", "") for item in confirmed
         if item.get("category") == "Project type"),
        "",
    ).casefold()

    has_features = any(
        item.get("category") not in (
            "Website", "Project outcome", "Project type", "Deadline", "Budget"
        )
        and item.get("evidence", "").casefold() not in (
            "", project_type_evidence
        )
        and not (
            project_type_evidence
            and item.get("evidence", "").casefold() in project_type_evidence
        )
        for item in confirmed
    )

    
    missing_checks = [
    (
        "Scope and deliverables",
        not has_features,
        "Which exact features and deliverables are included?",
        "High",
        "No specific features or deliverables were identified."
    ),
    (
        "Acceptance criteria",
        not re.search(
            r"\b(?:acceptance criteria|success criteria|definition of done|"
            r"must pass|must achieve|completion criteria)\b",
            lower
        ),
        "How will the client decide that the project is complete?",
        "High",
        "Acceptance criteria were not explicitly specified."
    ),
    (
        "Access and permissions",
        not re.search(
            r"\b(?:role-based access|user roles|permissions|access control|"
            r"admin(?:istrator)?s? only|doctor access|teacher access|"
            r"students? and teachers?|doctors? and nurses?|customers? and admins?|"
            r"dispatchers? and drivers?|admins? and managers?)\b",
            lower
        ),
        "What permissions should each user role have?",
        "High",
        "Role-specific access requirements were not specified."
    ),
    (
        "Content ownership",
        not re.search(
            r"\b(?:client provides|we provide|provided by us|"
            r"content supplied|client will supply)\b",
            lower
        ),
        "Who supplies text, images and other content?",
        "Medium",
        "Content ownership was not specified."
    ),
    (
        "Target audience",
        not re.search(
            r"\b(?:target audience|for customers|for students|"
            r"for employees|for patients|for businesses|"
            r"for children|for restaurants|for shopping malls|"
            r"for schools|for hospitals|for drivers|for commuters|for colleges|for universities|"
            r"customers? can|students? can|patients? can|members? can|"
            r"teachers? can|doctors? can|for\s+(?:a\s+)?\d+[- ]bed\s+hospitals?|"
            r"for\s+(?:a\s+)?hospitals?)\b",
            lower
        ),
        "Who will use the product?",
        "Medium",
        "The intended audience was not explicitly identified."
    ),
    (
        "Budget",
        budget is None,
        "What is the approved budget or budget range?",
        "Medium",
        "No budget was mentioned."
    ),
    (
        "Timeline",
        deadline is None,
        "What is the exact delivery date?",
        "High",
        "No calendar delivery date was specified."
    )
]


    for field, is_missing, question, priority, reason in missing_checks:

        if is_missing:
            missing.append({
                "text": f"{field} has not been specified.",
                "field": field
            })

            add_question(
                questions,
                question,
                priority,
                reason
            )

    # ----------------------------------------------
    # CONTEXT-AWARE CLIENT QUESTIONS
    # ----------------------------------------------

    project_lower = original.lower()

    contextual_questions = []

    if any(term in project_lower for term in [
        "online learning management", "learning management platform",
        "learning management system", "for colleges", "for universities"
    ]):
        contextual_questions.extend([
            (
                "Which college roles will use the platform: students, faculty, department staff or administrators?",
                "High",
                "The specific college user groups and their permissions need clarification."
            ),
            (
                "How many students and faculty members should the first version support?",
                "Medium",
                "Expected user volume is needed for capacity planning."
            )
        ])

    if any(term in project_lower for term in [
        "school management", "student enrolment",
        "teacher attendance", "examination results"
    ]):
        contextual_questions.extend([
            (
                "Which roles will use the system: administrators, teachers, students or parents?",
                "Medium",
                "The school user roles need clarification."
            ),
            (
                "Who will provide the existing student, teacher and examination records?",
                "Medium",
                "Existing educational records and data ownership need clarification."
            ),
            (
                "Should students and parents be able to view examination results online?",
                "Medium",
                "Access to examination results has not been specified."
            )
        ])

    if any(term in project_lower for term in [
        "hospital management", "patient registration",
        "doctor appointments", "medical billing"
    ]):
        contextual_questions.extend([
            (
                "Which roles should access the system: administrators, doctors, nurses or patients?",
                "High",
                "Healthcare user roles need clarification."
            ),
            (
                "Should patients be able to book and manage appointments online?",
                "Medium",
                "Appointment booking behaviour has not been specified."
            ),
            (
                "Which billing and payment methods should be supported?",
                "Medium",
                "Billing and payment details need clarification."
            )
        ])

    if any(term in project_lower for term in [
        "logistics tracking", "shipment tracking",
        "vehicle allocation", "delivery notifications"
    ]):
        contextual_questions.extend([
            (
                "Should vehicle locations be tracked in real time?",
                "Medium",
                "Vehicle tracking frequency and behaviour need clarification."
            ),
            (
                "Who will update shipment and delivery statuses?",
                "Medium",
                "Shipment status ownership needs clarification."
            )
        ])

    if any(term in project_lower for term in [
        "smart irrigation", "soil moisture",
        "automatic water control", "sensor alerts"
    ]):
        contextual_questions.extend([
            (
                "Which soil moisture thresholds should trigger irrigation?",
                "High",
                "Automatic irrigation thresholds were not specified."
            ),
            (
                "Should irrigation support manual override?",
                "Medium",
                "Manual control behaviour needs clarification."
            ),
            (
                "What should happen when a sensor loses connectivity?",
                "Medium",
                "Sensor failure handling needs clarification."
            )
        ])

    if any(term in project_lower for term in [
        "ai recruitment", "resume screening",
        "candidate ranking", "interview scheduling"
    ]):
        contextual_questions.extend([
            (
                "Which criteria should be used for candidate ranking?",
                "High",
                "Candidate evaluation criteria were not specified."
            ),
            (
                "Must recruiters review AI-generated rankings before decisions?",
                "High",
                "Human review and decision-making requirements need clarification."
            ),
            (
                "Which resume formats should the platform support?",
                "Medium",
                "Supported resume formats were not specified."
            )
        ])

    if any(term in project_lower for term in [
        "food delivery", "restaurant listings", "delivery partner",
        "menu browsing", "live order tracking"
    ]):
        contextual_questions.extend([
            (
                "How should restaurants receive, accept and update incoming orders?",
                "High",
                "Restaurant order-management workflow needs clarification."
            ),
            (
                "How should delivery partners receive and update assigned deliveries?",
                "High",
                "Delivery partner assignment and status updates need clarification."
            ),
            (
                "Should customers be able to track delivery partners on a live map?",
                "Medium",
                "The exact live-tracking experience was not specified."
            )
        ])

    if any(term in project_lower for term in [
        "smart parking", "parking slot", "vehicle number recognition",
        "entry and exit gates"
    ]):
        contextual_questions.extend([
            (
                "Which camera or number-plate recognition hardware will be installed at each entry and exit?",
                "High",
                "Vehicle recognition hardware and installation details were not specified."
            ),
            (
                "Which sensors will detect whether each parking slot is occupied?",
                "High",
                "Parking occupancy sensor technology was not specified."
            ),
            (
                "What should the system do if a camera, sensor or gate controller loses connectivity?",
                "High",
                "Hardware and connectivity failure handling needs clarification."
            ),
            (
                "Should parking availability update immediately when a vehicle enters or exits?",
                "Medium",
                "The required update frequency for parking availability needs confirmation."
            )
        ])

    for question, priority, reason in contextual_questions:
        add_question(
            questions,
            question,
            priority,
            reason
        )

    # ----------------------------------------------
    # REMOVE REDUNDANT GENERIC QUESTIONS
    # ----------------------------------------------

    if contextual_questions:
        redundant_questions = {
            "Who will use the product?",
            "Who supplies text, images and other content?"
        }

        questions = [
            q for q in questions
            if q["text"] not in redundant_questions
        ]


    # ----------------------------------------------
    # CONTRADICTION QUESTIONS
    # ----------------------------------------------
    for conflict in conflicts:
        add_question(
            questions,
            conflict["question"],
            conflict["severity"],
            conflict["text"],
        )

    # ----------------------------------------------
    # Sort questions
    # ----------------------------------------------

    priority_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2
    }

    questions.sort(
        key=lambda q: priority_order[q["priority"]]
    )

    # ----------------------------------------------
    # Deliverables checklist
    # ----------------------------------------------


    deliverables = [
        {
            "text": item["text"],
            "status": "Requested — details to confirm"
        }
        for item in confirmed
        if item["category"] not in (
            "Project outcome",
            "Project type",
            "Budget",
            "Deadline",
            "Platform requirements"
        )
        and item.get("evidence", "").casefold() != project_type_evidence
        and not (
            project_type_evidence
            and item.get("evidence", "").casefold() in project_type_evidence
        )
    ]


    deliverables.extend([
        {
            "text": "Testing against agreed acceptance criteria",
            "status": "To be confirmed"
        },
        {
            "text": "Final handover and delivery",
            "status": "To be confirmed"
        }
    ])

    # ----------------------------------------------
    # Editable project brief
    # ----------------------------------------------

    confirmed_text = "\n".join(
        f"- {item['text']}"
        for item in confirmed
    )

    unresolved_text = "\n".join(
        f"- {item['text']}"
        for item in unclear + missing
    )

    brief = f"""PROJECT BRIEF — DRAFT

ORIGINAL CLIENT REQUEST
{original}

CONFIRMED REQUIREMENTS
{confirmed_text}

UNCLEAR REQUIREMENTS
{chr(10).join(f"- {item['text']}" for item in unclear) or "- None identified"}

CONTRADICTIONS
{chr(10).join(f"- {item['field']}: {item['text']} Evidence: {', '.join(item['evidence'])}" for item in conflicts) or "- No contradictions detected."}

MISSING DECISIONS
{chr(10).join(f"- {item['text']}" for item in missing) or "- None identified"}

PROJECT DETAILS
Deadline: {deadline or "To be confirmed"}
Budget: {budget or "To be confirmed"}

DELIVERABLES
{chr(10).join(f"- {item['text']}" for item in deliverables)}

CLIENT QUESTIONS
{chr(10).join(f"- [{q['priority']}] {q['text']}" for q in questions)}

IMPORTANT:
This is an editable draft, not client approval.
All unresolved details must be confirmed before work begins.
"""

    return {
        "original_request": original,
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "deliverables": deliverables,
        "questions": questions,
        "conflicts": conflicts,
        "brief": brief,
        "disclaimer": (
            "Draft only. Unresolved requirements must be "
            "confirmed with the client."
        )
    }
