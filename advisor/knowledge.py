"""Industry knowledge used by DEMO mode (rule-based, deterministic).

IMPORTANT: every number here is an *illustrative placeholder* used to make the demo
produce sensible-looking output. They are NOT verified market statistics and the UI
labels them as such.
"""
import hashlib
import re


def seed(text: str, mod: int = 100) -> int:
    """Deterministic pseudo-random integer in [0, mod) derived from text."""
    return int(hashlib.sha256((text or "").lower().encode("utf-8")).hexdigest(), 16) % mod


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", (text or "").lower())


def hits(tokens: list[str], prefixes: list[str]) -> int:
    """Number of distinct prefixes that match at least one token."""
    return sum(any(t.startswith(p) for t in tokens) for p in prefixes)


def _p(name, short, keywords, tam_bn, cagr, price, b2b, dev_cost, regulated, reg_note, trends, model):
    return dict(name=name, short=short, keywords=keywords, tam_bn=tam_bn, cagr=cagr, price=price,
                b2b=b2b, dev_cost=dev_cost, regulated=regulated, reg_note=reg_note, trends=trends, model=model)


INDUSTRIES = {
    "edtech": _p("Education Technology (EdTech)", "EdTech",
                 ["learn", "student", "school", "course", "tutor", "educat", "teach", "study", "universit", "exam", "skill"],
                 400, 14, 15, False, 12000, True, "student data privacy and content licensing rules",
                 ["Personalised and adaptive learning", "Mobile-first micro-learning", "AI tutoring assistants"],
                 "Freemium subscription"),
    "healthtech": _p("Health Technology (HealthTech)", "HealthTech",
                     ["health", "medical", "patient", "clinic", "doctor", "hospital", "wellness", "fitness", "therap", "mental", "diagnos", "pharm"],
                     600, 15, 35, False, 20000, True, "health-data protection and medical-device/claims regulation",
                     ["Telehealth and remote monitoring", "Preventive and personalised care", "AI-assisted triage"],
                     "Subscription with clinic/B2B2C partnerships"),
    "fintech": _p("Financial Technology (FinTech)", "FinTech",
                  ["payment", "bank", "loan", "financ", "invest", "insurance", "credit", "wallet", "fintech", "remittance", "budget", "expense"],
                  300, 16, 12, False, 25000, True, "financial licensing, KYC/AML and consumer-protection rules",
                  ["Embedded finance", "Open banking APIs", "Digital wallets and instant payments"],
                  "Transaction fees + premium subscription"),
    "ecommerce": _p("E-commerce and Retail", "E-commerce",
                    ["shop", "store", "retail", "ecommerce", "e-commerce", "marketplace", "product", "fashion", "merchant", "brand"],
                    5000, 9, 25, False, 10000, False, "consumer-protection, returns and payment-compliance rules",
                    ["Social commerce", "Direct-to-consumer brands", "Personalised recommendations"],
                    "Marketplace commission + subscription"),
    "saas": _p("Business Software (SaaS)", "SaaS",
               ["saas", "software", "platform", "dashboard", "crm", "workflow", "automat", "analytic", "enterprise", "b2b", "api", "developer", "tool"],
               250, 13, 79, True, 18000, False, "data-protection and customer contract requirements",
               ["AI-assisted workflows", "Vertical SaaS", "Usage-based pricing"],
               "B2B subscription (per seat / per usage)"),
    "foodtech": _p("Food Technology (FoodTech)", "FoodTech",
                   ["food", "restaurant", "meal", "recipe", "grocery", "kitchen", "cafe", "nutrition", "cater"],
                   250, 10, 20, False, 12000, True, "food-safety, labelling and licensing rules",
                   ["Cloud kitchens", "Personalised nutrition", "Food-waste reduction"],
                   "Subscription + per-order commission"),
    "agritech": _p("Agricultural Technology (AgriTech)", "AgriTech",
                   ["farm", "crop", "agricultur", "harvest", "livestock", "irrigation", "soil"],
                   25, 12, 40, True, 15000, True, "agricultural input, data and environmental rules",
                   ["Precision agriculture", "Farm-to-market platforms", "Climate-resilient farming"],
                   "B2B subscription + services"),
    "travel": _p("Travel and Hospitality", "Travel",
                 ["travel", "tour", "hotel", "trip", "booking", "hospitality", "tourism", "flight", "vacation"],
                 800, 9, 22, False, 10000, False, "licensing, consumer-protection and payment rules",
                 ["Experience-led travel", "Dynamic packaging", "Sustainable tourism"],
                 "Booking commission + premium membership"),
    "cleantech": _p("Clean Technology (CleanTech)", "CleanTech",
                    ["energy", "solar", "carbon", "recycl", "sustainab", "climate", "waste", "green", "electric", "battery"],
                    500, 12, 60, True, 30000, True, "environmental, safety and energy-sector regulation",
                    ["Distributed renewable energy", "Carbon accounting", "Circular economy models"],
                    "B2B subscription + project fees"),
    "logistics": _p("Logistics and Supply Chain", "Logistics",
                    ["logistic", "shipping", "deliver", "freight", "fleet", "warehouse", "supply", "courier", "transport"],
                    500, 8, 90, True, 20000, True, "transport licensing, safety and customs rules",
                    ["Last-mile optimisation", "Real-time tracking", "Route-planning AI"],
                    "B2B subscription + per-shipment fees"),
    "media": _p("Media and Entertainment", "Media",
                ["game", "gaming", "music", "video", "stream", "content", "creator", "entertain", "podcast", "social"],
                700, 8, 9, False, 15000, True, "copyright, content-moderation and minor-protection rules",
                ["Creator economy", "Short-form video", "Interactive and community-driven content"],
                "Freemium subscription + advertising/partnerships"),
}

GENERAL = _p("General Technology", "Tech", [], 150, 8, 29, False, 12000, False,
             "general business, tax and data-protection rules",
             ["Digital transformation", "AI-enabled products", "Mobile-first services"],
             "Subscription")


def detect_industry(text: str):
    """Return (key, profile) for the best-matching industry (keyword scoring)."""
    tokens = words(text)
    best_key, best_score = "general", 0
    for key, prof in INDUSTRIES.items():
        score = hits(tokens, prof["keywords"])
        if score > best_score:
            best_key, best_score = key, score
    return best_key, (INDUSTRIES.get(best_key) or GENERAL)
