import { defineStore } from 'pinia'
import { fetchShippingConfig } from '../utils/shipping'
import { previewOrderTotals } from '../utils/orderPricing'
import { DEFAULT_DELIVERY_TIME_SLOT } from '@shared/order-pricing/deliveryTimeSlots.js'

export const useCheckoutStore = defineStore('checkout', {
  state: () => ({
    // Deal information
    deal: null,
    
    // Selected order items from GroupDealDetail
    orderItems: [],

    /** Server draft / existing order id (save 1 or resume edit). */
    orderId: null,

    /** Status of order being edited (`draft` | `submitted` | …); null for brand-new checkout. */
    editingOrderStatus: null,
    
    // Checkout form data
    paymentMethod: 'cash',
    deliveryMethod: 'pickup',
    selectedPickupLocation: 'markham',
    selectedAddressId: null,
    selectedAddress: null,
    deliveryTimeSlot: DEFAULT_DELIVERY_TIME_SLOT,
    notes: '',
    
    // Shipping fee configuration
    shippingConfig: null,

    /** Credit to apply when computing shipping tier base (set by Checkout.vue). */
    storeCreditToApply: 0
  }),
  
  getters: {
    hasItems: (state) => state.orderItems.length > 0,
    
    previewLines(state) {
      return state.orderItems.map((item) => ({
        product: {
          counts_toward_free_shipping: item.counts_toward_free_shipping !== false
        },
        total_price: parseFloat(item.estimated_price || 0),
        quantity: item.quantity,
        cutting: !!item.cutting,
        cutting_fee: item.cutting_fee || 0
      }))
    },

    previewTotals(state) {
      const credit = parseFloat(state.storeCreditToApply || 0) || 0
      return previewOrderTotals({
        items: state.orderItems.map((item) => ({
          product: {
            counts_toward_free_shipping: item.counts_toward_free_shipping !== false
          },
          total_price: parseFloat(item.estimated_price || 0),
          quantity: item.quantity,
          cutting: !!item.cutting,
          cutting_fee: item.cutting_fee || 0
        })),
        deliveryMethod: state.deliveryMethod,
        storeCredit: credit,
        adjustment: 0,
        shippingConfig: state.shippingConfig ?? undefined,
        address: state.selectedAddress
      })
    },
    
    subtotal(state) {
      return state.previewTotals.subtotal
    },
    
    hasEstimatedTotal: (state) => {
      return state.orderItems.some(item => item.is_estimated)
    },
    
    shippingFee(state) {
      return state.previewTotals.shipping
    },
    
    total: (state) => {
      return state.previewTotals.subtotal + state.previewTotals.shipping
    }
  },
  
  actions: {
    /**
     * Credit applied toward shipping tier (Checkout.vue sets this from toggle).
     */
    setStoreCreditToApply(amount) {
      this.storeCreditToApply = parseFloat(amount) || 0
    },

    /**
     * Load shipping fee configuration
     */
    async loadShippingConfig() {
      if (!this.shippingConfig) {
        this.shippingConfig = await fetchShippingConfig()
      }
      return this.shippingConfig
    },
    
    /**
     * Set deal information
     */
    setDeal(deal) {
      this.deal = deal
    },
    
    /**
     * Set order items from GroupDealDetail selection
     */
    setOrderItems(items) {
      this.orderItems = items
    },
    
    /**
     * Update payment method
     */
    setPaymentMethod(method) {
      this.paymentMethod = method
    },
    
    /**
     * Update delivery method
     */
    setDeliveryMethod(method) {
      this.deliveryMethod = method
      if (method === 'pickup' && this.paymentMethod === 'card') {
        this.paymentMethod = 'cash'
      }
      if (method === 'pickup') {
        this.deliveryTimeSlot = DEFAULT_DELIVERY_TIME_SLOT
      }
    },

    setOrderId(orderId) {
      this.orderId = orderId || null
    },

    setEditingOrderStatus(status) {
      this.editingOrderStatus = status || null
    },

    setDeliveryTimeSlot(slot) {
      this.deliveryTimeSlot = slot || DEFAULT_DELIVERY_TIME_SLOT
    },
    
    /**
     * Update pickup location
     */
    setPickupLocation(location) {
      this.selectedPickupLocation = location
    },
    
    /**
     * Update selected address
     */
    setAddress(addressId, address = null) {
      this.selectedAddressId = addressId
      this.selectedAddress = address
    },

    setSelectedAddress(address) {
      this.selectedAddress = address || null
      if (address?.id) this.selectedAddressId = address.id
    },
    
    /**
     * Update notes
     */
    setNotes(notes) {
      this.notes = notes
    },
    
    /**
     * Clear all checkout data
     */
    clearCheckout() {
      this.deal = null
      this.orderItems = []
      this.orderId = null
      this.editingOrderStatus = null
      this.paymentMethod = 'cash'
      this.deliveryMethod = 'pickup'
      this.selectedPickupLocation = 'markham'
      this.selectedAddressId = null
      this.selectedAddress = null
      this.deliveryTimeSlot = DEFAULT_DELIVERY_TIME_SLOT
      this.notes = ''
      this.storeCreditToApply = 0
    },

    /** API item rows for PATCH when editing an existing order. */
    getItemsPayload() {
      return this.orderItems.map(item => ({
        product_id: item.product_id,
        quantity: item.quantity,
        pricing_type: item.pricing_type,
        variant_id: item.variant_id ?? undefined,
        accept_substitute: item.accept_substitute,
        cutting: !!item.cutting
      }))
    },

    /**
     * Payload for draft create (save 1) — items only; settings applied on submit.
     */
    getDraftCreateData() {
      return {
        group_deal_id: this.deal?.id,
        draft: true,
        items: this.orderItems.map(item => ({
          product_id: item.product_id,
          quantity: item.quantity,
          pricing_type: item.pricing_type,
          variant_id: item.variant_id ?? undefined,
          accept_substitute: item.accept_substitute,
          cutting: !!item.cutting
        })),
      }
    },
    
    /**
     * Get order data for submit / update API
     */
    getOrderData() {
      const data = {
        payment_method: this.paymentMethod,
        delivery_method: this.deliveryMethod,
        notes: this.notes.trim() || null
      }
      if (this.deliveryMethod === 'delivery') {
        data.address_id = this.selectedAddressId
        data.delivery_time_slot = this.deliveryTimeSlot || DEFAULT_DELIVERY_TIME_SLOT
      } else {
        data.pickup_location = this.selectedPickupLocation
        data.address_id = null
      }
      return data
    }
  }
})
