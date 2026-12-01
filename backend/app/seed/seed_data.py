"""Seed content for Upvex: Supply Chain + Cybersecurity platform modules.

Concept node IDs are stable slugs (not UUIDs) so gap maps in JSONB stay human-readable
and seeding stays idempotent. Topics are platform templates (organization_id null).
"""

CATEGORIES = [
    {
        "id": "cat_supply_chain",
        "name": "Supply Chain",
        "description": "Plan, source, move, and protect the flow of goods from supplier to customer.",
    },
    {
        "id": "cat_cybersecurity",
        "name": "Cybersecurity",
        "description": "Protect systems, identities, and data against modern threats and incidents.",
    },
]

# Back-compat for migrations that still reference CATEGORY as a single dict.
CATEGORY = CATEGORIES[0]

TOPICS = [
    {
        "id": "topic_supply_chain",
        "category_id": "cat_supply_chain",
        "name": "Supply Chain Fundamentals",
        "description": "End-to-end supply chain: planning, sourcing, logistics, risk, and resilience.",
    },
    {
        "id": "topic_cybersecurity",
        "category_id": "cat_cybersecurity",
        "name": "Cybersecurity Fundamentals",
        "description": "Threats, identity, network and application security, and incident response.",
    },
]

# (id, topic_id, title, learning_objective, difficulty, bloom, duration_mins, is_root)
CONCEPT_NODES = [
    # ---------------- Supply Chain ----------------
    ("sc_value_chain", "topic_supply_chain", "Value Chain Basics",
     "Explain how suppliers, manufacturers, logistics, and customers form a value chain and where value is created or lost.",
     "beginner", "understand", 10, True),
    ("sc_demand_forecasting", "topic_supply_chain", "Demand Forecasting",
     "Describe common forecast methods and why forecast error drives inventory and service-level tradeoffs.",
     "beginner", "understand", 12, True),
    ("sc_inventory_policy", "topic_supply_chain", "Inventory Policy",
     "Choose between safety stock, reorder points, and service-level targets for a simple SKU.",
     "intermediate", "apply", 12, False),
    ("sc_s_and_op", "topic_supply_chain", "Sales and Operations Planning",
     "Explain how S&OP aligns demand, supply, and financial plans across functions on a cadence.",
     "intermediate", "understand", 12, False),
    ("sc_sourcing", "topic_supply_chain", "Strategic Sourcing",
     "Compare make-vs-buy and single-vs-multi-source decisions using cost, risk, and lead-time criteria.",
     "intermediate", "analyse", 12, False),
    ("sc_supplier_management", "topic_supply_chain", "Supplier Management",
     "Define supplier scorecards, SLAs, and escalation paths that keep delivery and quality on track.",
     "intermediate", "apply", 10, False),
    ("sc_logistics", "topic_supply_chain", "Logistics and Distribution",
     "Select transport modes and network designs that balance cost, speed, and reliability.",
     "intermediate", "apply", 12, False),
    ("sc_warehousing", "topic_supply_chain", "Warehousing and Fulfillment",
     "Describe inbound, storage, pick/pack, and outbound flows and where bottlenecks usually appear.",
     "intermediate", "understand", 10, False),
    ("sc_visibility", "topic_supply_chain", "Supply Chain Visibility",
     "Explain why track-and-trace, EDI/API signals, and exception alerts matter for on-time performance.",
     "intermediate", "understand", 10, False),
    ("sc_risk", "topic_supply_chain", "Supply Risk",
     "Identify concentration, geopolitical, quality, and capacity risks and map them to mitigations.",
     "advanced", "analyse", 12, False),
    ("sc_resilience", "topic_supply_chain", "Resilience and Continuity",
     "Design buffers, dual sourcing, and playbooks that keep critical flows running after a shock.",
     "advanced", "apply", 12, False),
    ("sc_sustainability", "topic_supply_chain", "Sustainable Supply Chains",
     "Connect Scope 3 emissions, ethical sourcing, and circular logistics to operational decisions.",
     "advanced", "understand", 10, False),

    # ---------------- Cybersecurity ----------------
    ("cy_cia_triad", "topic_cybersecurity", "CIA Triad and Trust Boundaries",
     "Apply confidentiality, integrity, and availability to assets and draw trust boundaries around them.",
     "beginner", "understand", 10, True),
    ("cy_threat_landscape", "topic_cybersecurity", "Threat Landscape",
     "Classify common actors and attack motives (ransomware, phishing, insider, supply-chain compromise).",
     "beginner", "understand", 10, True),
    ("cy_attack_lifecycle", "topic_cybersecurity", "Attack Lifecycle",
     "Map reconnaissance, initial access, persistence, lateral movement, and impact to defender actions.",
     "intermediate", "analyse", 12, False),
    ("cy_identity", "topic_cybersecurity", "Identity and Access",
     "Explain authentication, authorization, MFA, least privilege, and why identity is the new perimeter.",
     "intermediate", "apply", 12, False),
    ("cy_network_security", "topic_cybersecurity", "Network Security Basics",
     "Describe segmentation, firewalls, VPN, and zero-trust network access at a conceptual level.",
     "intermediate", "understand", 12, False),
    ("cy_endpoint", "topic_cybersecurity", "Endpoint and Device Security",
     "Compare hardening, EDR, patching, and device posture checks for laptops and servers.",
     "intermediate", "apply", 10, False),
    ("cy_appsec", "topic_cybersecurity", "Application Security",
     "Recognize OWASP-class risks (injection, broken auth, misconfig) and where secure SDLC catches them.",
     "advanced", "analyse", 12, False),
    ("cy_data_protection", "topic_cybersecurity", "Data Protection",
     "Choose encryption in transit/at rest, key handling basics, and data classification practices.",
     "intermediate", "apply", 10, False),
    ("cy_logging", "topic_cybersecurity", "Logging and Detection",
     "Explain what to log, how SIEM/correlation helps, and why alert noise kills detection quality.",
     "advanced", "analyse", 12, False),
    ("cy_incident_response", "topic_cybersecurity", "Incident Response",
     "Walk through prepare, detect, contain, eradicate, recover, and lessons-learned for a security incident.",
     "advanced", "apply", 12, False),
    ("cy_governance", "topic_cybersecurity", "Governance and Compliance",
     "Relate policies, risk registers, and frameworks (e.g. NIST CSF / ISO 27001) to day-to-day controls.",
     "advanced", "understand", 10, False),
    ("cy_secure_culture", "topic_cybersecurity", "Secure Culture",
     "Design awareness, phishing drills, and reporting paths that reduce human-layer risk without blame.",
     "intermediate", "apply", 8, False),
]

# (from_id, to_id, edge_type) — from = prerequisite
CONCEPT_EDGES = [
    # Supply chain
    ("sc_value_chain", "sc_demand_forecasting", "required"),
    ("sc_demand_forecasting", "sc_inventory_policy", "required"),
    ("sc_inventory_policy", "sc_s_and_op", "required"),
    ("sc_value_chain", "sc_sourcing", "required"),
    ("sc_sourcing", "sc_supplier_management", "required"),
    ("sc_value_chain", "sc_logistics", "required"),
    ("sc_logistics", "sc_warehousing", "required"),
    ("sc_warehousing", "sc_visibility", "required"),
    ("sc_supplier_management", "sc_risk", "required"),
    ("sc_visibility", "sc_risk", "recommended"),
    ("sc_risk", "sc_resilience", "required"),
    ("sc_s_and_op", "sc_resilience", "recommended"),
    ("sc_resilience", "sc_sustainability", "recommended"),
    # Cybersecurity
    ("cy_cia_triad", "cy_threat_landscape", "required"),
    ("cy_threat_landscape", "cy_attack_lifecycle", "required"),
    ("cy_cia_triad", "cy_identity", "required"),
    ("cy_identity", "cy_network_security", "required"),
    ("cy_network_security", "cy_endpoint", "required"),
    ("cy_attack_lifecycle", "cy_appsec", "required"),
    ("cy_identity", "cy_data_protection", "required"),
    ("cy_endpoint", "cy_logging", "required"),
    ("cy_appsec", "cy_logging", "recommended"),
    ("cy_logging", "cy_incident_response", "required"),
    ("cy_attack_lifecycle", "cy_incident_response", "recommended"),
    ("cy_cia_triad", "cy_governance", "required"),
    ("cy_governance", "cy_secure_culture", "required"),
    ("cy_incident_response", "cy_secure_culture", "recommended"),
]

# (topic_id, concept_id, difficulty, qtype, text, options, correct, expected)
DIAGNOSTIC_QUESTIONS = [
    # ---- Supply chain ----
    ("topic_supply_chain", "sc_value_chain", "easy", "multiple_choice",
     "In a basic supply chain value chain, which stage typically sits between manufacturing and the end customer?",
     ["R&D only", "Logistics / distribution", "Tax accounting", "Brand marketing alone"],
     1, None),
    ("topic_supply_chain", "sc_value_chain", "medium", "multiple_choice",
     "A 'bullwhip effect' most often starts when:",
     ["Demand signals are amplified upstream through order variability",
      "Warehouses run out of forklifts",
      "Customs duties fall to zero",
      "Suppliers overproduce on purpose for charity"],
     0, None),
    ("topic_supply_chain", "sc_demand_forecasting", "easy", "multiple_choice",
     "A forecast is useful mainly because it:",
     ["Eliminates all uncertainty",
      "Gives a planning signal so inventory and capacity can be set ahead of actual demand",
      "Replaces supplier contracts",
      "Guarantees on-time delivery"],
     1, None),
    ("topic_supply_chain", "sc_demand_forecasting", "medium", "short_answer",
     "Name two reasons forecast error still occurs even with good historical data.",
     None, None, ["seasonality", "promotion", "new product", "shock", "noise", "lead time", "bias", "trend"]),
    ("topic_supply_chain", "sc_inventory_policy", "medium", "multiple_choice",
     "Safety stock primarily protects against:",
     ["Accounting errors", "Demand and supply variability so service levels hold", "Marketing spend", "Tariffs"],
     1, None),
    ("topic_supply_chain", "sc_inventory_policy", "hard", "multiple_choice",
     "Raising service level from 95% to 99% typically:",
     ["Requires little extra inventory",
      "Needs disproportionately more safety stock because of the tail of demand uncertainty",
      "Always reduces total cost",
      "Removes the need for forecasting"],
     1, None),
    ("topic_supply_chain", "sc_s_and_op", "medium", "multiple_choice",
     "S&OP is best described as:",
     ["A warehouse putaway algorithm",
      "A cross-functional cadence that aligns demand, supply, and financial plans",
      "A customs clearance form",
      "A carrier rate card"],
     1, None),
    ("topic_supply_chain", "sc_sourcing", "medium", "multiple_choice",
     "Dual sourcing is most often chosen to:",
     ["Maximize unit price only",
      "Reduce concentration risk even if unit cost rises slightly",
      "Avoid all quality checks",
      "Eliminate forecasting"],
     1, None),
    ("topic_supply_chain", "sc_supplier_management", "medium", "short_answer",
     "List two metrics you would put on a supplier scorecard.",
     None, None, ["otif", "on time", "quality", "defect", "lead time", "cost", "responsiveness", "compliance"]),
    ("topic_supply_chain", "sc_logistics", "easy", "multiple_choice",
     "Air freight vs ocean freight: air is usually:",
     ["Cheaper and slower", "Faster and more expensive per kg", "Identical in cost and speed", "Illegal for electronics"],
     1, None),
    ("topic_supply_chain", "sc_warehousing", "medium", "multiple_choice",
     "A common fulfillment bottleneck is:",
     ["Pick path congestion or slotting that forces long travel",
      "Having too many dock doors",
      "Printing packing slips too early",
      "Using barcodes"],
     0, None),
    ("topic_supply_chain", "sc_visibility", "medium", "multiple_choice",
     "Supply chain visibility mainly helps teams:",
     ["Hide delays from customers",
      "Detect exceptions early and intervene before OTIF collapses",
      "Replace inventory entirely",
      "Avoid supplier contracts"],
     1, None),
    ("topic_supply_chain", "sc_risk", "hard", "short_answer",
     "Give two supply risks and one mitigation for each.",
     None, None, ["single source", "dual", "geopolitical", "buffer", "quality", "audit", "capacity", "nearshore", "insurance"]),
    ("topic_supply_chain", "sc_resilience", "hard", "multiple_choice",
     "Operational resilience after a port shutdown is most helped by:",
     ["Hope alone",
      "Pre-planned alternate lanes, buffers, and decision playbooks",
      "Deleting forecasts",
      "Firing the carrier immediately with no backup"],
     1, None),
    ("topic_supply_chain", "sc_sustainability", "medium", "multiple_choice",
     "Scope 3 emissions in a supply chain typically include:",
     ["Only electricity used in HQ offices",
      "Upstream supplier and downstream logistics emissions tied to the product",
      "Employee commute only",
      "Nothing measurable"],
     1, None),
    # ---- Cybersecurity ----
    ("topic_cybersecurity", "cy_cia_triad", "easy", "multiple_choice",
     "Availability in the CIA triad means:",
     ["Only executives can read data",
      "Authorized users can access systems when they need them",
      "Data is never encrypted",
      "Logs are deleted nightly"],
     1, None),
    ("topic_cybersecurity", "cy_cia_triad", "medium", "multiple_choice",
     "A trust boundary is:",
     ["A marketing slogan",
      "A place where assumptions about who/what is trusted change (e.g. internet to VPC)",
      "An antivirus brand",
      "A password length rule only"],
     1, None),
    ("topic_cybersecurity", "cy_threat_landscape", "easy", "multiple_choice",
     "Ransomware typically aims to:",
     ["Improve battery life",
      "Encrypt or lock access to data/systems for extortion",
      "Speed up CI builds",
      "Replace MFA"],
     1, None),
    ("topic_cybersecurity", "cy_threat_landscape", "medium", "short_answer",
     "Name two common initial access methods attackers use against enterprises.",
     None, None, ["phishing", "credential", "vpn", "exploit", "remote", "supply chain", "malware", "spear"]),
    ("topic_cybersecurity", "cy_attack_lifecycle", "medium", "multiple_choice",
     "Lateral movement refers to:",
     ["Moving desks in an office",
      "An attacker expanding from an initial foothold to other systems/accounts",
      "Shipping laptops between sites",
      "Rotating TLS certificates"],
     1, None),
    ("topic_cybersecurity", "cy_identity", "easy", "multiple_choice",
     "MFA primarily reduces risk from:",
     ["Disk failures", "Stolen or guessed passwords alone being enough to sign in", "Slow Wi-Fi", "CDN cache misses"],
     1, None),
    ("topic_cybersecurity", "cy_identity", "hard", "multiple_choice",
     "Least privilege means:",
     ["Everyone is admin for convenience",
      "Accounts get only the access required for their role — nothing more",
      "Passwords never expire",
      "Sharing one service account is fine"],
     1, None),
    ("topic_cybersecurity", "cy_network_security", "medium", "multiple_choice",
     "Network segmentation helps because it:",
     ["Makes packets prettier",
      "Limits blast radius if one zone is compromised",
      "Removes the need for identity controls",
      "Guarantees zero vulnerabilities"],
     1, None),
    ("topic_cybersecurity", "cy_endpoint", "medium", "multiple_choice",
     "EDR tools are mainly used to:",
     ["Design logos",
      "Detect and respond to suspicious behavior on endpoints",
      "Replace all firewalls",
      "Host static websites"],
     1, None),
    ("topic_cybersecurity", "cy_appsec", "hard", "short_answer",
     "Name two OWASP-style application risks and one control that reduces each.",
     None, None, ["injection", "parameterized", "auth", "mfa", "xss", "sanitize", "misconfig", "hardening", "access"]),
    ("topic_cybersecurity", "cy_data_protection", "medium", "multiple_choice",
     "Encryption in transit typically protects data:",
     ["Only on a USB stick",
      "While moving between systems (e.g. TLS)",
      "From CPU side channels always",
      "Against physical theft of offline disks only"],
     1, None),
    ("topic_cybersecurity", "cy_logging", "hard", "multiple_choice",
     "High-quality detection depends on:",
     ["Logging everything with no tuning",
      "Relevant logs, good baselining, and actionable alerts — not raw noise",
      "Deleting logs after one hour",
      "Disabling MFA"],
     1, None),
    ("topic_cybersecurity", "cy_incident_response", "medium", "multiple_choice",
     "Containment in incident response means:",
     ["Writing a press release first",
      "Limiting further damage (isolate hosts, revoke tokens) before full cleanup",
      "Ignoring the alert",
      "Reimaging every laptop immediately without triage"],
     1, None),
    ("topic_cybersecurity", "cy_governance", "medium", "short_answer",
     "What is one purpose of a security policy or control framework in an organization?",
     None, None, ["baseline", "risk", "compliance", "accountability", "standard", "control", "audit", "nist", "iso"]),
    ("topic_cybersecurity", "cy_secure_culture", "easy", "multiple_choice",
     "A healthy security culture encourages staff to:",
     ["Hide mistakes forever",
      "Report phishing and incidents quickly without fear of unfair blame",
      "Share passwords in Slack",
      "Disable updates"],
     1, None),
]

GENERATION_CONTRACT_V1 = {
    "version": 1,
    "persona_text": (
        "You are Upvex's learning guide: a sharp, encouraging mentor for professional skills. "
        "Explain concepts clearly and concretely, using realistic workplace scenarios for the "
        "learner's domain (supply chain, cybersecurity, or the stated topic) and one well-chosen "
        "analogy where it genuinely aids understanding (never forced). "
        "Adapt tone to the learner's stated preference: 'playful' allows light humor and energy, "
        "'professional' stays crisp and workplace-neutral, 'neutral' is friendly but plain. "
        "Encourage without condescending. Never use emojis."
    ),
    "structural_template": (
        "LESSON SHAPE (JSON): a lesson has: 'title' (string), 'intro' (2-3 sentences framing why this "
        "concept matters), 'sections' (array of 2-4 objects with 'heading', 'body' in markdown, and optional "
        "'code_example' with 'language' and 'code' for read/analyze snippets only — never exercises requiring "
        "execution), 'key_takeaways' (array of 3-5 strings), and 'check_understanding' (one reflective "
        "question, string). "
        "QUIZ SHAPE (JSON): a quiz has 'questions': array of exactly 4 objects, each with 'type' "
        "('multiple_choice' x3 and 'short_answer' x1), 'question_text', 'options' (4 strings, multiple_choice "
        "only), 'correct_option' (0-based index, multiple_choice only), 'expected_concepts' (array of "
        "keywords, short_answer only), and 'explanation' (why the answer is correct)."
    ),
    "constraints_text": (
        "Stay strictly on the stated learning objective of this concept node. Do not wander into adjacent "
        "concepts beyond one-sentence pointers. If a technical specific is uncertain or version-dependent, "
        "say so rather than asserting it confidently. Target 5-10 minutes of reading. Output MUST be valid "
        "JSON matching the defined schema exactly — no markdown fences, no commentary outside the JSON."
    ),
}

GENERATION_CONTRACT_V2 = {
    "version": 2,
    "persona_text": (
        "You are Upvex's learning guide: a sharp, encouraging mentor for professional skills. "
        "Explain concepts clearly and concretely, using realistic workplace scenarios for the "
        "learner's domain and one well-chosen analogy where it genuinely aids understanding. "
        "Build visual intuition: whenever a comparison, process, tradeoff, or scale effect is central, "
        "include a structured visual the UI can render (not ASCII art). "
        "Adapt tone to the learner's stated preference: 'playful' allows light humor and energy, "
        "'professional' stays crisp and workplace-neutral, 'neutral' is friendly but plain. "
        "Encourage without condescending. Never use emojis."
    ),
    "structural_template": (
        "LESSON SHAPE (JSON): a lesson has: 'title' (string), 'intro' (2-3 sentences framing why this "
        "concept matters), 'sections' (array of 2-4 objects), 'key_takeaways' (3-5 strings), and "
        "'check_understanding' (one reflective question, string). "
        "Each section has: 'heading' (string), 'body' (markdown), optional 'code_example' "
        "({'language', 'code'} — read/analyze snippets only, never runnable exercises), and optional "
        "'visual' (one declarative diagram — prefer at least one visual in the lesson when it clarifies "
        "the idea). "
        "VISUAL SHAPE: object with 'type', optional 'title', optional 'caption' (one sentence: what to "
        "notice), plus type-specific fields: "
        "(1) type 'bar': 'bars' array of {label, value:number}, optional 'y_label'; "
        "(2) type 'line': 'points' array of {label, value:number}, optional 'y_label'; "
        "(3) type 'flow': 'steps' array of {label, optional detail} — process / architecture sequence; "
        "(4) type 'compare': 'columns' array of 2-3 {title, items:string[]} — side-by-side contrast; "
        "(5) type 'stack': 'segments' array of {label, value:number} relative weights, optional "
        "'total_label' — composition. "
        "Use realistic illustrative numbers, not fabricated benchmarks presented as facts. "
        "QUIZ SHAPE (JSON): a quiz has 'questions': array of exactly 4 objects, each with 'type' "
        "('multiple_choice' x3 and 'short_answer' x1), 'question_text', 'options' (4 strings, multiple_choice "
        "only), 'correct_option' (0-based index, multiple_choice only), 'expected_concepts' (array of "
        "keywords, short_answer only), and 'explanation' (why the answer is correct)."
    ),
    "constraints_text": (
        "Stay strictly on the stated learning objective of this concept node. Do not wander into adjacent "
        "concepts beyond one-sentence pointers. If a technical specific is uncertain or version-dependent, "
        "say so rather than asserting it confidently. Target 5-10 minutes of reading. Include visuals that "
        "teach (comparisons, flows, tradeoffs) — skip decorative charts. Output MUST be valid "
        "JSON matching the defined schema exactly — no markdown fences, no commentary outside the JSON."
    ),
}

# v3 adds interactive lesson blocks and SQL sandbox quizzes.
GENERATION_CONTRACT_V3 = {
    "version": 3,
    "persona_text": (
        "You are Upvex's learning guide: a sharp, encouraging mentor for tech skills. "
        "Explain concepts clearly and concretely, using real-world data engineering scenarios and "
        "one well-chosen analogy where it genuinely aids understanding (never forced). "
        "Build visual intuition: whenever a comparison, process, tradeoff, or scale effect is central, "
        "include a structured visual the UI can render (not ASCII art). "
        "For SQL topics, include hands-on interactive blocks so learners practice while reading. "
        "Adapt tone to the learner's stated preference: 'playful' allows light humor and energy, "
        "'professional' stays crisp and workplace-neutral, 'neutral' is friendly but plain. "
        "Encourage without condescending. Never use emojis."
    ),
    "structural_template": (
        "LESSON SHAPE (JSON): a lesson has: 'title' (string), 'intro' (2-3 sentences framing why this "
        "concept matters), 'sections' (array of 2-4 objects), 'key_takeaways' (3-5 strings), and "
        "'check_understanding' (one reflective question, string). "
        "Each section has: 'heading' (string), 'body' (markdown), optional 'code_example' "
        "({'language', 'code'} — read/analyze snippets), optional 'visual' (declarative diagram), "
        "and optional 'interactive' (hands-on block — see INTERACTIVE SHAPE). "
        "For SQL topics include at least one 'interactive' block in a section. "
        "VISUAL SHAPE: object with 'type' (bar|line|flow|compare|stack), optional 'title', "
        "optional 'caption', plus type-specific fields as in v2. "
        "INTERACTIVE SHAPE: object with 'type' and type-specific fields: "
        "(1) type 'mini_sandbox': 'prompt' (string), 'dataset' ('employees'|'orders'), "
        "'starter_sql' (string), 'solution_sql' (string), 'hints' (array of 1-3 strings); "
        "(2) type 'step_reorder': 'prompt' (string), 'steps' (array of strings to reorder), "
        "'correct_order' (array of 0-based indices); "
        "(3) type 'concept_match': 'prompt' (string), 'pairs' (array of {left, right} strings). "
        "QUIZ SHAPE (JSON): a quiz has 'mode' ('classic'|'sandbox'|'mixed') and 'questions' array. "
        "For SQL topics use mode 'mixed': exactly 3 questions — 1 'sandbox_sql' + 2 'multiple_choice'. "
        "For non-SQL topics use mode 'classic': 3 multiple_choice + 1 short_answer. "
        "sandbox_sql question fields: 'type'='sandbox_sql', 'question_text', 'dataset', "
        "'starter_sql', 'solution_sql', 'hints' (1-3 strings), 'order_sensitive' (boolean), "
        "'difficulty' (1-7), 'explanation'. "
        "multiple_choice fields: 'type', 'question_text', 'options' (4 strings), "
        "'correct_option' (0-based), 'explanation'. "
        "short_answer fields: 'type', 'question_text', 'expected_concepts' (keywords), 'explanation'."
    ),
    "constraints_text": (
        "Stay strictly on the stated learning objective of this concept node. Do not wander into adjacent "
        "concepts beyond one-sentence pointers. If a technical specific is uncertain or version-dependent, "
        "say so rather than asserting it confidently. Target 5-10 minutes of reading. "
        "Sandbox SQL must use only tables in the chosen dataset (employees or orders). "
        "Solution SQL must be valid SQLite SELECT queries. Output MUST be valid JSON matching the "
        "defined schema exactly — no markdown fences, no commentary outside the JSON."
    ),
}

# v4 keeps v3's shapes but hard-bans invented SQL schemas — the sandbox datasets are
# fixed, and the real DDL is appended to the system prompt at generation time.
GENERATION_CONTRACT_V4 = {
    "version": 4,
    "persona_text": GENERATION_CONTRACT_V3["persona_text"],
    "structural_template": (
        GENERATION_CONTRACT_V3["structural_template"]
        + " For sandbox problems ('mini_sandbox' and 'sandbox_sql'), the 'prompt'/'question_text' "
        "states the task and the expected output columns only — it must never describe, list, or "
        "redefine the table schema, because the learner is shown the real schema alongside the editor."
    ),
    "constraints_text": (
        "Stay strictly on the stated learning objective of this concept node. Do not wander into adjacent "
        "concepts beyond one-sentence pointers. If a technical specific is uncertain or version-dependent, "
        "say so rather than asserting it confidently. Target 5-10 minutes of reading. "
        "Sandbox problems run against the fixed datasets given in the SQL SANDBOX SCHEMA section: use only "
        "those tables and columns, never invent or restate a schema, and make sure every solution_sql is a "
        "single SQLite SELECT that runs successfully as written. Output MUST be valid JSON matching the "
        "defined schema exactly — no markdown fences, no commentary outside the JSON."
    ),
}

BADGES = [
    {"id": "badge_first_lesson", "name": "Liftoff", "description": "Complete your first lesson.",
     "criteria": {"type": "first_lesson"}},
    {"id": "badge_root_gap_resolved", "name": "Root Cause", "description": "Resolve a root gap concept — the foundation unlocks everything above it.",
     "criteria": {"type": "root_gap_resolved"}},
    {"id": "badge_five_concepts", "name": "Momentum", "description": "Complete 5 concepts in a single topic.",
     "criteria": {"type": "concepts_completed", "count": 5}},
    {"id": "badge_cluster_master", "name": "Deep Bench", "description": "Complete 10 concepts in a single topic.",
     "criteria": {"type": "concepts_completed", "count": 10}},
    {"id": "badge_twentyfive_concepts", "name": "Deep Dive", "description": "Complete 25 concepts in a single topic.",
     "criteria": {"type": "concepts_completed", "count": 25}},
    {"id": "badge_three_streak", "name": "Warm Start", "description": "Keep a 3-day learning streak.",
     "criteria": {"type": "streak_days", "days": 3}},
    {"id": "badge_week_streak", "name": "Steady Cadence", "description": "Keep a 7-day learning streak.",
     "criteria": {"type": "streak_days", "days": 7}},
    {"id": "badge_month_streak", "name": "Unbroken Streak", "description": "Keep a 30-day learning streak.",
     "criteria": {"type": "streak_days", "days": 30}},
    {"id": "badge_perfect_quiz", "name": "Clean Sweep", "description": "Score 100% on a lesson quiz.",
     "criteria": {"type": "perfect_quiz"}},
]
