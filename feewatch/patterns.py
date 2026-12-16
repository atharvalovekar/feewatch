"""The 13 dark patterns listed in the Central Consumer Protection Authority's
Guidelines for Prevention and Regulation of Dark Patterns, 2023 (India)."""
CCPA_PATTERNS = {
    "false_urgency": "False urgency",
    "basket_sneaking": "Basket sneaking",
    "confirm_shaming": "Confirm shaming",
    "forced_action": "Forced action",
    "subscription_trap": "Subscription trap",
    "interface_interference": "Interface interference",
    "bait_and_switch": "Bait and switch",
    "drip_pricing": "Drip pricing",
    "disguised_advertisement": "Disguised advertisement",
    "nagging": "Nagging",
    "trick_question": "Trick question",
    "saas_billing": "SaaS billing",
    "rogue_malware": "Rogue malware",
}
# Patterns FeeWatch can detect automatically from a checkout flow. The rest need a human reviewer.
AUTOMATED = ["drip_pricing", "basket_sneaking", "false_urgency", "confirm_shaming",
             "subscription_trap", "trick_question", "nagging", "bait_and_switch", "forced_action"]
