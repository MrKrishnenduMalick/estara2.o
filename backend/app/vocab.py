"""Closed sets used across the app (statuses, types, roles and their permissions)."""

PROPERTY_TYPES = {
    "apartment": "residential",
    "flat": "residential",
    "luxury_apartment": "residential",
    "penthouse": "residential",
    "villa": "residential",
    "independent_house": "residential",
    "duplex": "residential",
    "studio": "residential",
    "townhouse": "residential",
    "plot": "land",
    "office": "commercial",
    "retail": "commercial",
    "investment_unit": "investment",
    "mixed_use": "mixed_use",
}
TYPE_LABELS = {
    "apartment": "Apartment",
    "flat": "Flat",
    "luxury_apartment": "Luxury apartment",
    "penthouse": "Penthouse",
    "villa": "Villa",
    "independent_house": "Independent house",
    "duplex": "Duplex",
    "studio": "Studio apartment",
    "townhouse": "Townhouse",
    "plot": "Plot",
    "office": "Office",
    "retail": "Retail space",
    "investment_unit": "Investment unit",
    "mixed_use": "Mixed-use unit",
}
LISTING_TYPES = {"sale", "rent"}
CONSTRUCTION = {
    "ready": "Ready to move",
    "under_construction": "Under construction",
    "new_launch": "New launch",
}
AVAILABILITY = {
    "available": "Available",
    "limited": "Few units left",
    "sold_out": "Sold out",
    "on_hold": "On hold",
}
FURNISHING = {"unfurnished", "semi_furnished", "furnished"}
AREA_UNITS = {"sqft", "sqm"}
DATA_SOURCES = {"demo", "client"}

LEAD_STATUSES = [
    "new",
    "contacted",
    "qualified",
    "property_recommended",
    "site_visit_interested",
    "site_visit_scheduled",
    "site_visit_completed",
    "negotiation",
    "follow_up",
    "converted",
    "lost",
]
STATUS_LABELS = {s: s.replace("_", " ").capitalize() for s in LEAD_STATUSES}
# The AI may only move a lead forward to these, never backwards and never to the staff-only ones.
AI_STATUSES = {
    "contacted",
    "qualified",
    "property_recommended",
    "site_visit_interested",
    "site_visit_scheduled",
    "follow_up",
}
STAFF_ONLY_STATUSES = {"negotiation", "converted", "lost", "site_visit_completed"}
TEMPERATURES = ("hot", "warm", "cold")
LEAD_SOURCES = {"web_call", "phone_call", "simulated_call", "website", "import", "manual"}

BUDGET_TYPES = {"fixed", "preferred", "flexible", "maximum", "undecided"}
PURPOSES = {"self_use", "family_home", "investment", "rental_income", "second_home", "business_use"}
FINANCING = {"own_funds", "loan_approved", "loan_needed", "undecided"}
INSIGHT_KINDS = {"objection", "buying_signal", "interest"}
OBJECTION_CATEGORIES = {
    "price",
    "location",
    "size",
    "amenities",
    "family",
    "not_ready",
    "exploring",
    "trust",
    "information",
    "payment_plan",
    "comparison",
    "visit",
    "investment_returns",
    "other",
}
SIGNAL_CATEGORIES = {
    "visit_interest",
    "availability",
    "payment",
    "possession",
    "decision",
    "urgency",
    "specific_unit",
    "other",
}

FOLLOW_UP_KINDS = {"callback", "follow_up", "send_details", "send_shortlist", "visit_follow_up"}
TASK_STATUSES = {"open", "in_progress", "done", "cancelled"}
VISIT_STATUSES = {"requested", "confirmed", "rescheduled", "completed", "no_show", "cancelled"}

PERMISSIONS = [
    "properties.read",
    "properties.write",
    "imports.manage",
    "leads.read",
    "leads.write",
    "calls.read",
    "visits.read",
    "visits.write",
    "team.read",
    "team.manage",
    "analytics.read",
    "agent.read",
    "tools.manage",
    "settings.manage",
    "demo.reset",
    "audit.read",
]
ROLES = {
    "admin": ("Administrator", PERMISSIONS),
    "manager": (
        "Sales manager",
        [p for p in PERMISSIONS if p not in {"tools.manage", "settings.manage", "team.manage"}],
    ),
    "agent": (
        "Sales agent",
        [
            "properties.read",
            "leads.read",
            "leads.write",
            "calls.read",
            "visits.read",
            "visits.write",
            "team.read",
            "analytics.read",
            "agent.read",
        ],
    ),
}
