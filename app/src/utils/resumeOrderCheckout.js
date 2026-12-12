/**
 * Helpers to resume / edit an existing order through GroupDealDetail → Checkout.
 */
import { DEFAULT_DELIVERY_TIME_SLOT } from '@shared/order-pricing/deliveryTimeSlots.js'

/** Apply fulfillment fields from an existing order onto the checkout store. */
export function applyOrderSettingsToCheckoutStore(store, order) {
  if (!store || !order) return
  store.setOrderId(order.id)
  store.setEditingOrderStatus(order.status || null)
  store.setPaymentMethod(order.payment_method || 'cash')
  const method = order.delivery_method || 'pickup'
  store.setDeliveryMethod(method)
  if (method === 'pickup') {
    store.setPickupLocation(order.pickup_location || 'markham')
    store.setAddress(null, null)
  } else {
    store.setAddress(order.address_id || null, order.address || null)
    store.setDeliveryTimeSlot(order.delivery_time_slot || DEFAULT_DELIVERY_TIME_SLOT)
  }
  store.setNotes(order.notes || '')
  const credit = parseFloat(order.store_credit_applied || 0) || 0
  store.setStoreCreditToApply(credit)
}

export function twoStepEditPath(order) {
  const dealId = order?.group_deal?.id || order?.group_deal_id
  if (!dealId || !order?.id) return null
  return {
    path: `/group-deals/${dealId}`,
    query: { orderId: String(order.id) }
  }
}

/** Prefer two-step product→checkout when products are still editable. */
export function shouldUseTwoStepEdit(order) {
  if (!order) return false
  if (order.status === 'draft') return true
  if (order.status === 'submitted' && order.can_edit_products) return true
  return false
}
