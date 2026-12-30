
import re


# Detect email addresses.
EMAIL_PATTERN = re.compile(
    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
    re.IGNORECASE,
)

# Detect common international and local phone-number formats.
PHONE_PATTERN = re.compile(
    r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?"
    r"(?:\(?\d{2,4}\)?[\s.-]?)"
    r"\d{3,4}[\s.-]?\d{3,4}(?!\w)"
)

# Detect potential payment-card numbers.
# A Luhn check is applied before masking.
CARD_PATTERN = re.compile(
    r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"
)

# Sri Lankan NIC formats:
# Old: 9 digits followed by V or X
# New: 12 digits
NIC_PATTERN = re.compile(
    r"\b(?:\d{9}[VXvx]|\d{12})\b"
)

# Context labels indicating sensitive information.
# These can identify a PII-related complaint even when
# the actual identifier is not included in the message.
SENSITIVE_CONTEXT_PATTERN = re.compile(
    r"\b(passport|national[\s-]?id|identity[\s-]?card|"
    r"credit[\s-]?card|debit[\s-]?card|"
    r"social[\s-]?security|bank[\s-]?account)\b",
    re.IGNORECASE,
)

# Label-based passport detection.
# This avoids treating every ordinary alphanumeric word as a passport.
PASSPORT_PATTERN = re.compile(
    r"\bpassport\s+(?:number|no\.?)\s*"
    r"(?:is\s*)?[:#-]?\s*"
    r"([A-Z0-9]{6,12})\b",
    re.IGNORECASE,
)


def _passes_luhn(number):
    """Return True if a numeric string passes the Luhn checksum."""

    digits = [int(char) for char in number]

    checksum = 0
    parity = len(digits) % 2

    for index, digit in enumerate(digits):
        if index % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9

        checksum += digit

    return checksum % 10 == 0



def sanitize_message(message):
    """
    Detect and mask common PII values in a message.

    This is a lightweight pattern-based detector, not a
    comprehensive PII detection system.
    """

    if not isinstance(message, str) or not message.strip():
        raise ValueError("message must be a non-empty string")

    sanitized = message
    detected_types = set()

    # 1. Email addresses
    sanitized, email_count = EMAIL_PATTERN.subn(
        "[REDACTED]", sanitized
    )
    if email_count:
        detected_types.add("email")

    # 2. Payment-card numbers (Luhn validation)
    def mask_card(match):
        candidate = re.sub(r"[ -]", "", match.group())

        if 13 <= len(candidate) <= 19 and _passes_luhn(candidate):
            detected_types.add("payment_card")
            return "[REDACTED]"

        return match.group()

    sanitized = CARD_PATTERN.sub(mask_card, sanitized)

    # 3. Label-based passport numbers
    def mask_passport(match):
        detected_types.add("passport")
        return match.group().replace(
            match.group(1), "[REDACTED]"
        )

    sanitized = PASSPORT_PATTERN.sub(mask_passport, sanitized)

    # 4. Sri Lankan NIC values
    sanitized, nic_count = NIC_PATTERN.subn(
        "[REDACTED]", sanitized
    )
    if nic_count:
        detected_types.add("national_id")

    # 5. Phone numbers
    sanitized, phone_count = PHONE_PATTERN.subn(
        "[REDACTED]", sanitized
    )
    if phone_count:
        detected_types.add("phone")

    # 6. Sensitive context
    if SENSITIVE_CONTEXT_PATTERN.search(message):
        detected_types.add("sensitive_context")

    return {
        "sanitized_message": sanitized,
        "pii_detected": bool(detected_types),
        "detected_types": sorted(detected_types),
    }
