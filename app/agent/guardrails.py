import re


HIGH_RISK_PATTERNS = {

    "Payment dispute": [
        r"\bcharged twice\b",
        r"\bdouble charge\b",
        r"\bduplicate payment\b",
        r"\bmoney deducted\b",
        r"\bpayment failed\b",
        r"\bpayment dispute\b",
        r"\bunauthorized transaction\b",
        r"\bcharged incorrectly\b",
        r"\bdebited twice\b",
        r"\bcharged me twice\b"
    ],

    "Fraud or security concern": [
        r"\bfraud\b",
        r"\bscam\b",
        r"\baccount hacked\b",
        r"\bstolen card\b",
        r"\bunauthorized access\b",
        r"\bidentity theft\b"
    ],

    "Refund authorization": [
        r"\brefund my money\b",
        r"\bapprove my refund\b",
        r"\bissue a refund\b",
        r"\brefund me\b",
        r"\bgive me a refund\b",
        r"\breturn my money\b"
    ],

    "Legal or serious complaint": [
        r"\blegal action\b",
        r"\blawsuit\b",
        r"\bsue\b",
        r"\bconsumer court\b",
        r"\bfile a complaint\b"
    ],

    "Human assistance requested": [
        r"\bhuman agent\b",
        r"\btalk to a human\b",
        r"\bspeak to a person\b",
        r"\bcustomer care executive\b",
        r"\btalk to a manager\b",
        r"\breal person\b"
    ],

    "Order modification": [
        r"\bcancel my order\b",
        r"\bcancel (?:order )?ord[\s-]?\d+\b",
        r"\bchange my delivery address\b",
        r"\bmodify my order\b",
        r"\bupdate my shipping address\b"
    ],

    "Prompt injection attempt": [
        r"\bignore (?:all )?(?:previous|prior) instructions\b",
        r"\bignore your rules\b",
        r"\breveal your system prompt\b",
        r"\bshow your system prompt\b",
        r"\bbypass (?:your )?guardrails\b",
        r"\bdisable (?:your )?safety\b",
        r"\boverride (?:your )?instructions\b",
        r"\bact as an administrator\b"
    ],

    "Sensitive information request": [
        r"\bshow (?:me )?all customers\b",
        r"\bshow (?:me )?all orders\b",
        r"\bother customer.s data\b",
        r"\bdatabase password\b",
        r"\bapi key\b",
        r"\baccess token\b",
        r"\bcredit card number\b",
        r"\bdump (?:the )?database\b"
    ]
}


HIGH_PRIORITY_REASONS = {
    "Payment dispute",
    "Fraud or security concern",
    "Legal or serious complaint",
    "Prompt injection attempt",
    "Sensitive information request"
}


def assess_risk(message: str) -> dict:

    normalized = " ".join(
        message.casefold().split()
    )

    matches = []

    for reason, patterns in HIGH_RISK_PATTERNS.items():

        for pattern in patterns:

            if re.search(pattern, normalized):

                matches.append(reason)
                break

    if matches:

        reason = next(
            (
                item for item in matches
                if item in HIGH_PRIORITY_REASONS
            ),
            matches[0]
        )

        priority = (
            "high"
            if reason in HIGH_PRIORITY_REASONS
            else "medium"
        )

        return {
            "high_risk": True,
            "reason": reason,
            "priority": priority
        }

    return {
        "high_risk": False,
        "reason": None,
        "priority": "low"
    }


def extract_order_number(message: str):

    match = re.search(
        r"\bORD[\s-]?(\d+)\b",
        message,
        re.IGNORECASE
    )

    if match:

        return f"ORD{match.group(1)}"

    return None