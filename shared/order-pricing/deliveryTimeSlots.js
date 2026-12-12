/**
 * Delivery time slots and afternoon FSA allowlist.
 * Keep in sync with backend/utils/delivery_time_slots.py
 */

export const DELIVERY_TIME_SLOT = {
  AFTERNOON: 'afternoon',
  EVENING: 'evening',
}

export const DEFAULT_DELIVERY_TIME_SLOT = DELIVERY_TIME_SLOT.EVENING

export const DELIVERY_TIME_SLOTS = {
  [DELIVERY_TIME_SLOT.AFTERNOON]: {
    id: DELIVERY_TIME_SLOT.AFTERNOON,
    label: '13:30-17:30',
    subtitle: '下午档',
  },
  [DELIVERY_TIME_SLOT.EVENING]: {
    id: DELIVERY_TIME_SLOT.EVENING,
    label: '17:30-22:00',
    subtitle: '晚间档',
  },
}

/** Forward Sortation Areas eligible for afternoon delivery. */
export const AFTERNOON_FSAS = new Set([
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
])

/** Sorted FSA list for display (邮编前三位). */
export const AFTERNOON_FSA_LIST = [...AFTERNOON_FSAS].sort()

/** First 3 alphanumeric chars of a Canadian postal code, uppercased. */
export function postalFsa(postalCode) {
  if (!postalCode || typeof postalCode !== 'string') return ''
  const cleaned = postalCode.toUpperCase().replace(/[^A-Z0-9]/g, '')
  return cleaned.slice(0, 3)
}

export function supportsAfternoonDelivery(postalCode) {
  const fsa = postalFsa(postalCode)
  return Boolean(fsa && AFTERNOON_FSAS.has(fsa))
}

/** Both slots are always listed; afternoon may be disabled by FSA. */
export function allDeliveryTimeSlots() {
  return [
    DELIVERY_TIME_SLOTS[DELIVERY_TIME_SLOT.AFTERNOON],
    DELIVERY_TIME_SLOTS[DELIVERY_TIME_SLOT.EVENING],
  ]
}

/**
 * Slots for customer UI. Afternoon is marked disabled outside the allowlist
 * (and when postal is missing).
 */
export function availableDeliveryTimeSlots(postalCode) {
  const afternoonOk = supportsAfternoonDelivery(postalCode)
  return allDeliveryTimeSlots().map((slot) => ({
    ...slot,
    disabled:
      slot.id === DELIVERY_TIME_SLOT.AFTERNOON ? !afternoonOk : false,
  }))
}

export function isValidDeliveryTimeSlot(slotId, postalCode = null) {
  if (slotId === DELIVERY_TIME_SLOT.EVENING) return true
  if (slotId === DELIVERY_TIME_SLOT.AFTERNOON) {
    return supportsAfternoonDelivery(postalCode)
  }
  return false
}

export function deliveryTimeSlotLabel(slotId) {
  return DELIVERY_TIME_SLOTS[slotId]?.label || slotId || ''
}
