"""Delivery time slots and afternoon FSA allowlist.

Keep in sync with shared/order-pricing/deliveryTimeSlots.js
"""

DELIVERY_TIME_SLOT_AFTERNOON = 'afternoon'
DELIVERY_TIME_SLOT_EVENING = 'evening'
DEFAULT_DELIVERY_TIME_SLOT = DELIVERY_TIME_SLOT_EVENING

DELIVERY_TIME_SLOT_LABELS = {
    DELIVERY_TIME_SLOT_AFTERNOON: '13:30-17:30',
    DELIVERY_TIME_SLOT_EVENING: '17:30-22:00',
}

AFTERNOON_FSAS = frozenset({
    'L3P', 'L3R', 'L3S', 'L3T', 'L4B', 'L4C', 'L4J', 'L4S',
    'L6B', 'L6C', 'L6E', 'L6G',
    'M1B', 'M1C', 'M1E', 'M1G', 'M1H', 'M1J', 'M1K', 'M1L',
    'M1M', 'M1N', 'M1P', 'M1R', 'M1S', 'M1T', 'M1V', 'M1W', 'M1X',
    'M2H', 'M2J', 'M2K', 'M2L', 'M2M', 'M2N', 'M2P', 'M2R',
    'M3A', 'M3B', 'M3C', 'M3H',
    'M4A', 'M4B', 'M4C', 'M4E', 'M4G', 'M4H', 'M4J', 'M4K', 'M4L', 'M4M',
    'M4N', 'M4P', 'M4R', 'M4S', 'M4T', 'M4V', 'M4W', 'M4X', 'M4Y',
    'M5A', 'M5B', 'M5C', 'M5E', 'M5G', 'M5H', 'M5J', 'M5K', 'M5M', 'M5N',
    'M5R', 'M5S', 'M5T', 'M5V',
    'M7A',
})

VALID_DELIVERY_TIME_SLOTS = frozenset({
    DELIVERY_TIME_SLOT_AFTERNOON,
    DELIVERY_TIME_SLOT_EVENING,
})


def postal_fsa(postal_code):
    """First 3 alphanumeric chars of a Canadian postal code, uppercased."""
    if not postal_code or not isinstance(postal_code, str):
        return ''
    cleaned = ''.join(ch for ch in postal_code.upper() if ch.isalnum())
    return cleaned[:3]


def supports_afternoon_delivery(postal_code):
    fsa = postal_fsa(postal_code)
    return bool(fsa and fsa in AFTERNOON_FSAS)


def delivery_time_slot_label(slot_id):
    return DELIVERY_TIME_SLOT_LABELS.get(slot_id) or (slot_id or '')


def resolve_delivery_time_slot(slot_id, postal_code, delivery_method, enforce_fsa=True):
    """
    Return (slot_or_none, error_message_or_none).

    Pickup clears the slot. Delivery defaults to evening when omitted.
    Customer checkout enforces the afternoon FSA allowlist by default;
    pass enforce_fsa=False for admin (unrestricted).
    """
    from constants.status_enums import DeliveryMethod

    if delivery_method != DeliveryMethod.DELIVERY.value:
        return None, None

    if not slot_id:
        slot_id = DEFAULT_DELIVERY_TIME_SLOT

    if slot_id not in VALID_DELIVERY_TIME_SLOTS:
        return None, '无效的配送时段'

    if (
        enforce_fsa
        and slot_id == DELIVERY_TIME_SLOT_AFTERNOON
        and not supports_afternoon_delivery(postal_code)
    ):
        return None, '该地址不支持下午配送时段'

    return slot_id, None
