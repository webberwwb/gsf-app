<template>
  <div v-if="show" class="modal-overlay" @click="$emit('close')">
    <div class="modal-content" @click.stop>
      <div class="modal-header">
        <div class="header-content">
          <div class="header-icon">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
            </svg>
          </div>
          <h2>合并订单</h2>
        </div>
        <button @click="$emit('close')" class="close-btn">
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <div class="modal-body">
        <div v-if="loading" class="loading">加载中...</div>
        <template v-else>
          <div v-if="error" class="error-message">{{ error }}</div>
          <div class="order-view-tabs" role="tablist">
            <button
              type="button"
              class="order-view-tab"
              :class="{ active: mergeTab === 'current' }"
              @click="mergeTab = 'current'">
              当前订单（合并后）
            </button>
            <button
              type="button"
              class="order-view-tab"
              :class="{ active: mergeTab === 'original' }"
              @click="mergeTab = 'original'">
              原始订单
              <span v-if="hasFulfillmentMismatch" class="tab-dot" aria-hidden="true"></span>
            </button>
          </div>
          <div v-show="mergeTab === 'current'">
          <div v-if="hasFulfillmentMismatch" class="mismatch-banner" role="alert">
            <strong>{{ mismatchTitle }}</strong>
            <p v-if="hasConflict('delivery_method')">
              配送：
              <span v-for="order in orders" :key="`d-${order.id}`" class="mismatch-chip">
                {{ orderLabel(order) }} {{ getDeliveryMethodText(order.delivery_method) }}
                <template v-if="order.delivery_method === 'pickup' && order.pickup_location">
                  · {{ getPickupLocationText(order.pickup_location) }}
                </template>
              </span>
            </p>
            <p v-if="hasConflict('address_id')">
              地址：
              <span v-for="choice in addressChoices" :key="`addr-chip-${choice.id}`" class="mismatch-chip">
                {{ choice.labels.join('、') }} {{ formatAddress(choice.address) }}
              </span>
            </p>
            <p v-if="hasConflict('payment_method')">
              付款：
              <span v-for="order in orders" :key="`p-${order.id}`" class="mismatch-chip">
                {{ orderLabel(order) }} {{ getPaymentMethodText(order.payment_method) }}
              </span>
            </p>
            <p class="mismatch-note">合并后只保留一个地址。各单备注都会保留，没选中的地址在「原始订单」里。</p>
          </div>

          <!-- Conflict Resolution -->
          <div v-if="showResolution" class="conflict-resolution">
            <h3>选择要保留的信息:</h3>
            
            <!-- Payment Method -->
            <div v-if="hasConflict('payment_method')" class="conflict-section conflict-section--alert">
              <label class="conflict-label">支付方式不一致，请选择保留哪一种:</label>
              <div class="conflict-options">
                <label
                  v-for="choice in distinctChoices('payment_method')"
                  :key="`payment-${choice.value}`"
                  class="radio-option"
                  :class="{ 'selected': mergeData.keep_payment_method === choice.value }">
                  <input
                    type="radio"
                    :value="choice.value"
                    v-model="mergeData.keep_payment_method" />
                  <span>{{ choice.labels }}：{{ getPaymentMethodText(choice.value) }}</span>
                </label>
              </div>
            </div>

            <!-- Delivery Method -->
            <div v-if="hasConflict('delivery_method')" class="conflict-section conflict-section--alert">
              <label class="conflict-label">配送方式不一致，请选择保留哪一种:</label>
              <div class="conflict-options">
                <label
                  v-for="choice in distinctChoices('delivery_method')"
                  :key="`delivery-${choice.value}`"
                  class="radio-option"
                  :class="{ 'selected': mergeData.keep_delivery_method === choice.value }">
                  <input
                    type="radio"
                    :value="choice.value"
                    v-model="mergeData.keep_delivery_method"
                    @change="handleDeliveryMethodChange" />
                  <span>{{ choice.labels }}：{{ getDeliveryMethodText(choice.value) }}</span>
                </label>
              </div>
            </div>

            <!-- Pickup Location (if pickup) -->
            <div v-if="mergeData.keep_delivery_method === 'pickup' && hasConflict('pickup_location')" class="conflict-section">
              <label class="conflict-label">自取点:</label>
              <div class="conflict-options">
                <label 
                  v-for="(order, index) in orders.filter(o => o.pickup_location)" 
                  :key="`pickup-${order.id}`"
                  class="radio-option"
                  :class="{ 'selected': mergeData.keep_pickup_location === order.pickup_location }">
                  <input 
                    type="radio" 
                    :value="order.pickup_location" 
                    v-model="mergeData.keep_pickup_location" />
                  <span>{{ orderLabel(order) }}: {{ getPickupLocationText(order.pickup_location) }}</span>
                </label>
              </div>
            </div>

            <!-- Address (if delivery) -->
            <div v-if="needsAddressChoice" class="conflict-section conflict-section--alert">
              <label class="conflict-label">有 {{ addressChoices.length }} 个不同地址，请选择保留哪一个:</label>
              <div class="conflict-options">
                <label
                  v-for="choice in addressChoices"
                  :key="`address-${choice.id}`"
                  class="radio-option address-choice"
                  :class="{ selected: mergeData.keep_address_id === choice.id }">
                  <input
                    type="radio"
                    :value="choice.id"
                    v-model="mergeData.keep_address_id" />
                  <span class="address-choice-body">
                    <strong>{{ choice.labels.join('、') }}</strong>
                    <AddressDetails :address="choice.address" />
                  </span>
                </label>
              </div>
            </div>

            <div v-if="hasAnyNotes()" class="conflict-section">
              <label class="conflict-label">备注（全部保留）</label>
              <p class="notes-preview">{{ combinedNotesPreview }}</p>
            </div>
          </div>

          <!-- Merged Items Preview -->
          <div class="merged-preview">
            <h3>合并后的商品列表:</h3>
            <div class="items-list">
              <div v-for="item in mergedItems" :key="item.key" class="item-row">
                <div class="item-info">
                  <div class="item-name">
                    {{ item.product_name }}
                    <span v-if="item.sub_label" class="item-sub-label">{{ item.sub_label }}</span>
                  </div>
                  <div class="item-quantity">订单 {{ item.from_order }} · 数量: {{ item.total_quantity }}</div>
                </div>
                <div class="item-price">${{ formatStatMoney(item.total_price) }}</div>
              </div>
            </div>
            <div class="total-row">
              <span>合并后总价:</span>
              <span class="total-price">${{ formatStatMoney(mergedTotal) }}</span>
            </div>
          </div>
          </div>

          <div v-show="mergeTab === 'original'" class="orders-summary">
            <h3>原始订单</h3>
            <div class="orders-list">
              <div v-for="order in orders" :key="order.id" class="order-item">
                <div class="order-item-head">
                  <div class="order-badge">{{ orderLabel(order) }}</div>
                  <div class="order-number">{{ order.order_number }}</div>
                </div>
                <div class="order-details">
                  <div class="order-info">
                    <span>商品 {{ order.items?.length || 0 }} 件</span>
                    <span>总价 ${{ formatStatMoney(orderFinalTotalNumber(order)) }}</span>
                    <span v-if="Number(order.shipping_fee)">运费 ${{ formatStatMoney(order.shipping_fee) }}</span>
                  </div>
                  <div class="order-meta">
                    <span
                      class="meta-item"
                      :class="{ 'meta-item--warn': hasConflict('payment_method') }">
                      支付: {{ getPaymentMethodText(order.payment_method) || '未选' }}
                    </span>
                    <span
                      class="meta-item"
                      :class="{ 'meta-item--warn': hasConflict('delivery_method') }">
                      {{ getDeliveryMethodText(order.delivery_method) }}
                      <template v-if="order.delivery_method === 'pickup'">
                        · {{ getPickupLocationText(order.pickup_location) }}
                      </template>
                    </span>
                  </div>
                  <div
                    v-if="order.delivery_method === 'delivery'"
                    class="order-address"
                    :class="{ 'order-address--warn': hasConflict('address_id') }">
                    <AddressDetails v-if="order.address" :address="order.address" />
                    <span v-else class="order-missing">未填配送地址</span>
                  </div>
                  <div v-if="order.notes" class="order-notes">
                    <span class="detail-label">备注</span>
                    <p>{{ order.notes }}</p>
                  </div>
                  <ul v-if="order.items?.length" class="order-lines">
                    <li v-for="item in order.items" :key="item.id || item.product_id">
                      {{ lineName(item) }}
                      <span v-if="lineSubLabel(item)">{{ lineSubLabel(item) }}</span>
                      ×{{ item.quantity }}
                    </li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        </template>
      </div>

      <div class="modal-footer">
        <button @click="$emit('close')" class="cancel-btn" :disabled="merging">
          取消
        </button>
        <button @click="handleMerge" class="merge-btn" :disabled="merging || !canMerge">
          <span v-if="merging">合并中...</span>
          <span v-else-if="!canMerge">{{ confirmBlockReason }}</span>
          <span v-else>确认合并</span>
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import apiClient from '../api/client'
import AddressDetails from './AddressDetails.vue'
import { formatOrderMoney2, orderFinalTotalNumber } from '../utils/orderPricing'
import { roundMoney } from '../utils/productPriceDisplay'

export default {
  name: 'OrderMergeModal',
  components: { AddressDetails },
  props: {
    show: {
      type: Boolean,
      default: false
    },
    orders: {
      type: Array,
      required: true
    }
  },
  data() {
    return {
      loading: false,
      error: null,
      merging: false,
      mergeTab: 'current',
      mergeData: {
        keep_payment_method: null,
        keep_delivery_method: null,
        keep_address_id: null,
        keep_pickup_location: null,
        keep_notes: null,
        notes_action: 'combine'
      }
    }
  },
  computed: {
    mergedItems() {
      const rows = []
      this.orders.forEach((order, orderIndex) => {
        if (!order.items) return
        order.items.forEach((item) => {
          const variant = item.variant_name || item.variant?.name
          const base = item.product?.name || `商品 ${item.product_id}`
          rows.push({
            key: `${order.id}-${item.id || item.product_id}-${variant || ''}-${item.accept_substitute}`,
            product_name: variant ? `${base} (${variant})` : base,
            sub_label: this.lineSubLabel(item),
            total_quantity: item.quantity,
            total_price: roundMoney(item.total_price || 0),
            from_order: orderIndex + 1
          })
        })
      })
      return rows
    },
    combinedNotesPreview() {
      const parts = []
      const seen = new Set()
      this.orders.forEach((order) => {
        if (!order.notes) return
        String(order.notes).split('\n---\n').forEach((chunk) => {
          const text = chunk.trim()
          if (text && !seen.has(text)) {
            seen.add(text)
            parts.push(text)
          }
        })
      })
      return parts.join('\n---\n') || '（无）'
    },
    mergedTotal() {
      return roundMoney(this.mergedItems.reduce((sum, item) => sum + item.total_price, 0))
    },
    addressChoices() {
      const grouped = new Map()
      this.orders.forEach((order) => {
        if (!order.address_id || !order.address) return
        if (!grouped.has(order.address_id)) {
          grouped.set(order.address_id, {
            id: order.address_id,
            address: order.address,
            labels: []
          })
        }
        grouped.get(order.address_id).labels.push(this.orderLabel(order))
      })
      return [...grouped.values()]
    },
    needsAddressChoice() {
      return this.mergeData.keep_delivery_method === 'delivery' && this.hasConflict('address_id')
    },
    hasFulfillmentMismatch() {
      return this.hasConflict('payment_method')
        || this.hasConflict('delivery_method')
        || this.hasConflict('address_id')
    },
    mismatchTitle() {
      const parts = []
      if (this.hasConflict('delivery_method')) parts.push('配送方式')
      if (this.hasConflict('address_id')) parts.push('地址')
      if (this.hasConflict('payment_method')) parts.push('付款')
      return `${parts.join('、')}不一致，请先选择要保留的`
    },
    confirmBlockReason() {
      if (this.hasConflict('delivery_method') && !this.mergeData.keep_delivery_method) {
        return '请先选择配送方式'
      }
      if (this.needsAddressChoice && !this.mergeData.keep_address_id) {
        return '请先选择地址'
      }
      if (this.hasConflict('payment_method') && !this.mergeData.keep_payment_method) {
        return '请先选择付款方式'
      }
      if (this.mergeData.keep_delivery_method === 'pickup' &&
          this.firstFilled('pickup_location') &&
          !this.mergeData.keep_pickup_location) {
        return '请先选择自取点'
      }
      return '请先选择保留方式'
    },
    showResolution() {
      return this.hasFulfillmentMismatch
        || this.hasAnyNotes()
        || (this.mergeData.keep_delivery_method === 'pickup' && this.hasConflict('pickup_location'))
        || (this.mergeData.keep_delivery_method === 'delivery' && this.hasConflict('address_id'))
    },
    canMerge() {
      // Check if all conflicts are resolved
      if (this.hasConflict('payment_method') && !this.mergeData.keep_payment_method) {
        return false
      }
      if (this.hasConflict('delivery_method') && !this.mergeData.keep_delivery_method) {
        return false
      }
      if (this.mergeData.keep_delivery_method === 'pickup' &&
          this.firstFilled('pickup_location') &&
          !this.mergeData.keep_pickup_location) {
        return false
      }
      if (this.mergeData.keep_delivery_method === 'delivery' &&
          this.firstFilled('address_id') &&
          !this.mergeData.keep_address_id) {
        return false
      }
      return true
    }
  },
  watch: {
    show(newVal) {
      if (newVal) {
        this.initializeMergeData()
      }
    }
  },
  methods: {
    formatStatMoney(value) {
      return formatOrderMoney2(value)
    },
    orderFinalTotalNumber,
    initializeMergeData() {
      this.mergeData.keep_payment_method = this.hasConflict('payment_method')
        ? null
        : this.firstFilled('payment_method')
      this.mergeData.keep_delivery_method = this.hasConflict('delivery_method')
        ? null
        : this.firstFilled('delivery_method')
      this.mergeData.keep_notes = null
      this.mergeData.notes_action = 'combine'
      this.applySideDefaults()
      this.mergeTab = 'current'
      this.error = null
    },
    firstFilled(field) {
      for (const order of this.orders) {
        const value = order[field]
        if (value !== null && value !== undefined && value !== '') return value
      }
      return null
    },
    applySideDefaults() {
      const method = this.mergeData.keep_delivery_method
      if (method === 'delivery') {
        this.mergeData.keep_pickup_location = null
        this.mergeData.keep_address_id = this.hasConflict('address_id')
          ? null
          : this.firstFilled('address_id')
      } else if (method === 'pickup') {
        this.mergeData.keep_address_id = null
        this.mergeData.keep_pickup_location = this.hasConflict('pickup_location')
          ? null
          : this.firstFilled('pickup_location')
      } else {
        this.mergeData.keep_address_id = null
        this.mergeData.keep_pickup_location = null
      }
    },
    orderLabel(order) {
      const index = this.orders.findIndex((row) => row.id === order.id)
      return `订单 ${index + 1}`
    },
    distinctChoices(field) {
      const grouped = new Map()
      this.orders.forEach((order) => {
        const value = order[field]
        if (value === null || value === undefined || value === '') return
        if (!grouped.has(value)) grouped.set(value, [])
        grouped.get(value).push(this.orderLabel(order))
      })
      return [...grouped.entries()].map(([value, labels]) => ({
        value,
        labels: labels.join('、')
      }))
    },
    lineName(item) {
      const variant = item.variant_name || item.variant?.name
      const base = item.product?.name || `商品 ${item.product_id}`
      return variant ? `${base} (${variant})` : base
    },
    lineSubLabel(item) {
      if (item.is_unavailable && item.accept_substitute === true) return '· 备选'
      if (item.is_unavailable && item.accept_substitute === false) return '· 不要备选'
      if (item.is_unavailable && item.accept_substitute == null) return '· 待确认备选'
      if (item.accept_substitute === true) return '· 接受备选'
      if (item.accept_substitute === false) return '· 不要备选'
      return ''
    },
    hasConflict(field) {
      const values = new Set()
      this.orders.forEach(order => {
        const value = order[field]
        if (value !== null && value !== undefined && value !== '') {
          values.add(value)
        }
      })
      return values.size > 1
    },
    hasAnyNotes() {
      // Check if any order has notes
      return this.orders.some(order => order.notes && order.notes.trim() !== '')
    },
    handleDeliveryMethodChange() {
      this.applySideDefaults()
    },
    async handleMerge() {
      if (!this.canMerge) {
        return
      }

      this.merging = true
      this.error = null

      try {
        const orderIds = this.orders.map(o => o.id)
        const response = await apiClient.post('/admin/orders/merge', {
          order_ids: orderIds,
          keep_payment_method: this.mergeData.keep_payment_method,
          keep_delivery_method: this.mergeData.keep_delivery_method,
          keep_address_id: this.mergeData.keep_address_id,
          keep_pickup_location: this.mergeData.keep_pickup_location,
          keep_notes: null,
          notes_action: 'combine'
        })

        this.$emit('merged', response.data.merged_order)
        this.$emit('close')
      } catch (error) {
        this.error = error.response?.data?.message || error.response?.data?.error || '合并失败'
        console.error('Failed to merge orders:', error)
      } finally {
        this.merging = false
      }
    },
    getPaymentMethodText(method) {
      const map = {
        'cash': '现金',
        'etransfer': '电子转账'
      }
      return map[method] || method
    },
    getDeliveryMethodText(method) {
      const map = {
        'pickup': '自取',
        'delivery': '配送'
      }
      return map[method] || method
    },
    getPickupLocationText(location) {
      return location === 'markham' ? 'Markham' : (location || 'N/A')
    },
    formatAddress(address) {
      if (!address) return ''
      const parts = []
      if (address.address_line1) parts.push(address.address_line1)
      if (address.address_line2) parts.push(address.address_line2)
      if (address.city) parts.push(address.city)
      if (address.postal_code) parts.push(address.postal_code)
      return parts.join(', ')
    }
  }
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: var(--md-spacing-md);
}

.modal-content {
  background: var(--surface-card);
  border-radius: 24px;
  max-width: 900px;
  width: 100%;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0px 11px 15px -7px rgba(0, 0, 0, 0.2), 0px 24px 38px 3px rgba(0, 0, 0, 0.14), 0px 9px 46px 8px rgba(0, 0, 0, 0.12);
  overflow: hidden;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--md-spacing-md) var(--md-spacing-lg);
  padding-top: calc(var(--md-spacing-md) + var(--app-safe-top, env(safe-area-inset-top, 0px)));
  background: var(--surface-card);
  border-bottom: 1px solid var(--border-default);
  position: relative;
}

/* Extend background color into safe area */
.modal-header::before {
  content: '';
  position: absolute;
  top: calc(-1 * env(safe-area-inset-top));
  left: 0;
  right: 0;
  height: env(safe-area-inset-top);
  background: var(--surface-card);
  border-radius: 24px 24px 0 0;
}

.header-content {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-md);
}

.header-icon {
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.9);
  border-radius: 10px;
  color: var(--brand-ink);
}

.header-icon svg {
  width: 24px;
  height: 24px;
}

.modal-header h2 {
  font-size: 1.25rem;
  color: rgba(0, 0, 0, 0.9);
  font-weight: 600;
  margin: 0;
}

.close-btn {
  width: 32px;
  height: 32px;
  border: none;
  background: transparent;
  color: rgba(0, 0, 0, 0.7);
  cursor: pointer;
  border-radius: var(--md-radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.close-btn svg {
  width: 20px;
  height: 20px;
}

.close-btn:hover {
  background: rgba(255, 255, 255, 0.3);
  color: rgba(0, 0, 0, 0.9);
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: var(--md-spacing-lg);
  background: var(--surface-subtle);
}

.loading, .error-message {
  text-align: center;
  padding: var(--md-spacing-xl);
}

.error-message {
  color: #C62828;
  background: #FFEBEE;
  padding: var(--md-spacing-md);
  border-radius: var(--md-radius-md);
}

.orders-summary,
.conflict-resolution,
.merged-preview {
  background: var(--surface-card);
  border-radius: 12px;
  padding: var(--md-spacing-md);
  margin-bottom: var(--md-spacing-md);
  box-shadow: 0px 1px 3px rgba(0, 0, 0, 0.08);
}

.orders-summary h3,
.conflict-resolution h3,
.merged-preview h3 {
  margin: 0 0 var(--md-spacing-md) 0;
  font-size: 1rem;
  color: rgba(0, 0, 0, 0.87);
  font-weight: 600;
  border-bottom: 2px solid var(--md-primary);
  padding-bottom: var(--md-spacing-sm);
}

.orders-list {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
}

.order-view-tabs {
  display: flex;
  gap: 6px;
  padding: 4px 0 8px;
}

.order-view-tab {
  flex: 1;
  min-height: 44px;
  padding: 8px 10px;
  border-radius: 999px;
  border: 1px solid rgba(0, 0, 0, 0.12);
  background: var(--surface-card);
  color: rgba(0, 0, 0, 0.75);
  font-size: 0.8125rem;
  font-weight: 600;
  line-height: 1.2;
  cursor: pointer;
}

.order-view-tab.active {
  background: var(--md-primary);
  color: var(--text-on-brand);
  border-color: transparent;
}

.tab-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  margin-left: 4px;
  border-radius: 50%;
  background: #E53935;
  vertical-align: middle;
}

.order-view-tab.active .tab-dot {
  background: #fff;
}

.mismatch-banner {
  background: #FFF8E1;
  border: 2px solid #F0A800;
  border-radius: 12px;
  padding: var(--md-spacing-md);
  margin-bottom: var(--md-spacing-md);
  color: rgba(0, 0, 0, 0.87);
}

.mismatch-banner strong {
  display: block;
  margin-bottom: 6px;
}

.mismatch-banner p {
  margin: 0 0 6px 0;
  font-size: 0.875rem;
  line-height: 1.45;
}

.mismatch-note {
  color: rgba(0, 0, 0, 0.65);
}

.mismatch-chip {
  display: inline-block;
  margin: 2px 6px 2px 0;
  padding: 2px 8px;
  border-radius: 8px;
  background: #FFEBEE;
  color: #C62828;
  font-weight: 600;
  max-width: 100%;
  white-space: normal;
  word-break: break-word;
  vertical-align: top;
}

.order-address--warn {
  padding: 8px;
  border-radius: 8px;
  background: #FFEBEE;
  border: 1px solid #E57373;
}

.address-choice {
  align-items: flex-start;
}

.address-choice-body {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.order-item {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
  padding: var(--md-spacing-md);
  background: var(--surface-subtle);
  border-radius: 8px;
  border: 1px solid rgba(0, 0, 0, 0.08);
}

.order-item-head {
  display: flex;
  align-items: flex-start;
  gap: var(--md-spacing-sm);
}

.order-address,
.order-notes {
  margin-top: 4px;
  font-size: 0.875rem;
  line-height: 1.4;
}

.order-notes p {
  margin: 2px 0 0;
  white-space: pre-wrap;
  word-break: break-word;
}

.detail-label {
  font-size: 0.75rem;
  font-weight: 600;
  color: rgba(0, 0, 0, 0.5);
}

.order-missing {
  color: #C62828;
  font-size: 0.875rem;
}

.order-lines {
  margin: 4px 0 0;
  padding-left: 1.1rem;
  font-size: 0.8125rem;
  color: rgba(0, 0, 0, 0.75);
}

.order-lines li {
  margin-bottom: 2px;
}

.order-badge {
  background: var(--md-primary);
  color: var(--text-on-brand);
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: 600;
  height: fit-content;
}

.order-details {
  flex: 1;
}

.order-number {
  font-family: 'Courier New', monospace;
  font-weight: 600;
  color: rgba(0, 0, 0, 0.87);
  word-break: break-all;
}

.order-info {
  display: flex;
  gap: var(--md-spacing-md);
  font-size: 0.875rem;
  color: rgba(0, 0, 0, 0.6);
  margin-bottom: 4px;
}

.order-meta {
  display: flex;
  flex-wrap: wrap;
  gap: var(--md-spacing-sm);
  font-size: 0.75rem;
}

.meta-item {
  background: rgba(240, 168, 0, 0.1);
  padding: 2px 8px;
  border-radius: 8px;
  color: var(--warning-text);
}

.meta-item--warn {
  background: #FFEBEE;
  color: #C62828;
  font-weight: 700;
}

.conflict-section {
  margin-bottom: var(--md-spacing-md);
}

.conflict-section--alert {
  padding: var(--md-spacing-sm);
  border-radius: 10px;
  background: #FFF8E1;
  border: 2px solid #F0A800;
}

.conflict-label {
  display: block;
  font-weight: 600;
  color: rgba(0, 0, 0, 0.87);
  margin-bottom: var(--md-spacing-sm);
  font-size: 0.875rem;
}

.conflict-options {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-xs);
}

.notes-preview {
  margin: 0 0 0 1.75rem;
  padding: 0.5rem 0.65rem;
  font-size: 0.8125rem;
  color: rgba(0, 0, 0, 0.65);
  background: rgba(0, 0, 0, 0.04);
  border-radius: 6px;
  white-space: pre-wrap;
  line-height: 1.4;
}

.item-sub-label {
  font-size: 0.75rem;
  color: rgba(0, 0, 0, 0.55);
  margin-left: 0.25rem;
}

.radio-option {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
  padding: var(--md-spacing-sm) var(--md-spacing-md);
  background: var(--surface-subtle);
  border-radius: 8px;
  border: 2px solid transparent;
  cursor: pointer;
  transition: all 0.2s;
}

.radio-option:hover {
  background: #EEEEEE;
}

.radio-option.selected {
  background: var(--brand-tint);
  border-color: var(--md-primary);
}

.radio-option input[type="radio"] {
  cursor: pointer;
}

.radio-option span {
  font-size: 0.875rem;
  color: rgba(0, 0, 0, 0.87);
  word-break: break-word;
}

.items-list {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
  margin-bottom: var(--md-spacing-md);
}

.item-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--md-spacing-sm);
  background: var(--surface-subtle);
  border-radius: 8px;
}

.item-info {
  flex: 1;
}

.item-name {
  font-weight: 500;
  color: rgba(0, 0, 0, 0.87);
  margin-bottom: 2px;
}

.item-quantity {
  font-size: 0.875rem;
  color: rgba(0, 0, 0, 0.6);
}

.item-price {
  font-weight: 600;
  color: var(--md-primary);
  font-size: 1rem;
}

.total-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--md-spacing-md);
  background: var(--brand-tint);
  border-radius: 8px;
  border: 2px solid var(--md-primary);
  font-weight: 600;
  color: rgba(0, 0, 0, 0.87);
}

.total-price {
  font-size: 1.25rem;
  color: var(--brand-ink);
}

.modal-footer {
  display: flex;
  gap: var(--md-spacing-md);
  padding: var(--md-spacing-md) var(--md-spacing-lg);
  border-top: 1px solid rgba(0, 0, 0, 0.08);
  background: var(--surface-card);
}

.cancel-btn,
.merge-btn {
  flex: 1;
  padding: 12px 24px;
  border-radius: 24px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  border: none;
  min-height: 44px;
}

.cancel-btn {
  background: rgba(0, 0, 0, 0.05);
  color: rgba(0, 0, 0, 0.87);
}

.cancel-btn:hover:not(:disabled) {
  background: rgba(0, 0, 0, 0.08);
}

.merge-btn {
  background: var(--md-primary);
  color: var(--text-on-brand);
  box-shadow: 0px 2px 4px rgba(0, 0, 0, 0.2);
}

.merge-btn:hover:not(:disabled) {
  background: var(--brand-hover);
  box-shadow: 0px 4px 8px rgba(0, 0, 0, 0.3);
}

.merge-btn:disabled,
.cancel-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

@media (max-width: 767px) {
  .modal-content {
    max-height: 95vh;
  }

  .modal-body {
    padding: var(--md-spacing-md);
  }

  .order-info {
    flex-direction: column;
    gap: 4px;
  }

  .modal-footer {
    flex-direction: column;
  }

  .cancel-btn,
  .merge-btn {
    width: 100%;
  }
}
</style>
