<template>
  <div
    class="order-card"
    :class="{ 'order-card--deletable': showDelete }"
    @click="handleCardClick"
  >
    <button 
      v-if="showDelete"
      type="button"
      @click.stop="$emit('delete', order.id)" 
      class="delete-icon-btn"
      title="删除订单">
      <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
        <path stroke-linecap="round" stroke-linejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
      </svg>
    </button>
    <div class="order-header">
      <div class="order-id">{{ order.order_number }}</div>
      <div class="header-right">
        <div class="status-badges">
          <span v-if="hasMissingFinalWeight" class="missing-weight-badge" title="有按重计价商品未填写有效实际重量">
            缺称重
          </span>
          <span v-if="hasCutting" class="cutting-badge" title="订单含需切分商品">
            切分
          </span>
          <span class="order-status" :class="`status-${order.status}`">
            {{ getStatusText(order.status) }}
          </span>
          <span class="payment-status" :class="paymentStatusClass(order)">
            {{ getPaymentStatusText(order) }}
          </span>
        </div>
        <!-- Quick Action Button: Mark Packing Complete -->
        <button 
          v-if="order.status === 'preparing'"
          @click.stop="handleMarkPackingComplete" 
          class="quick-action-btn-header packing-complete-btn"
          title="标记配货完成">
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <span class="quick-action-text">标记配货完成</span>
        </button>
      </div>
    </div>
    
    <div class="order-info-row">
      <div class="order-info-user">
        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
        </svg>
        <span class="value">{{ order.user?.nickname || 'N/A' }}</span>
        <span v-if="order.user?.phone" class="phone-badge">{{ order.user.phone }}</span>
        <span v-if="order.user?.wechat" class="wechat-badge">微信: {{ order.user.wechat }}</span>
        <button 
          v-if="order.user && !order.user.is_admin" 
          @click.stop="impersonateUser(order.user.id)" 
          class="impersonate-btn-small"
          title="代登录此用户">
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 14px; height: 14px;">
            <path stroke-linecap="round" stroke-linejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
          </svg>
          代登录
        </button>
      </div>
    </div>
    
    <div class="order-info-row" v-if="showGroupDeal && order.group_deal">
      <div class="order-info-group">
        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
        </svg>
        <span class="value">{{ order.group_deal.title }}</span>
      </div>
    </div>
    
    <!-- Address/Location Info -->
    <div class="order-info-row order-address-row" v-if="order.delivery_method === 'delivery' && order.address">
      <div class="order-info-address">
        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
          <path stroke-linecap="round" stroke-linejoin="round" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
        </svg>
        <AddressDetails :address="order.address" compact />
      </div>
    </div>
    
    <div class="order-info-row order-address-row" v-if="order.delivery_method === 'pickup'">
      <div class="order-info-address">
        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
          <path stroke-linecap="round" stroke-linejoin="round" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
        </svg>
        <span class="value">{{ order.pickup_location || 'N/A' }}</span>
      </div>
    </div>
    
    <!-- Order Notes -->
    <div class="order-info-row order-notes-row" v-if="order.notes">
      <div class="order-notes">
        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M7 8h10M7 12h4m1 8l-4-4H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-3l-4 4z" />
        </svg>
        <span class="value">{{ order.notes }}</span>
      </div>
    </div>
    
    <!-- Order Items/Products -->
    <div class="order-items-section" :class="{ 'items-expanded': showOrderItems }" v-if="order.items && order.items.length > 0">
      <div class="items-header" @click.stop="toggleOrderItems">
        <div class="items-header-left">
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
          </svg>
          <span>商品明细 ({{ order.items.length }})</span>
        </div>
        <button class="toggle-items-btn" @click.stop="toggleOrderItems">
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7" />
          </svg>
        </button>
      </div>
      
      <div v-if="showOrderItems" class="items-list">
        <div 
          v-for="item in order.items" 
          :key="item.id"
          class="item-row">
          <OrderLineDisplay :item="toOrderLineDisplay(item)" class="item-line-display" />
          <div v-if="item.product" class="product-info-icon item-info-icon" @click.stop title="查看价格详情">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <div class="price-tooltip">
                <div class="tooltip-content">
                  <div class="tooltip-header">{{ item.product.name }}</div>
                  <div class="tooltip-body">
                    <div class="tooltip-row">
                      <span class="tooltip-label">定价类型:</span>
                      <span class="tooltip-value">{{ formatPricingType(item.product.pricing_type) }}</span>
                    </div>
                    <div class="tooltip-divider"></div>
                    <div v-if="item.product.pricing_type === 'per_item'" class="tooltip-row">
                      <span class="tooltip-label">价格:</span>
                      <span class="tooltip-value">
                        <span v-if="isProductOnSale(item.product)" class="product-price-original">{{ formatProductCompareAt(item.product) }}</span>
                        ${{ formatProductListPrice(item.product) }}
                      </span>
                    </div>
                    <div v-else-if="item.product.pricing_type === 'weight_range'" class="tooltip-section">
                      <div class="tooltip-label">价格区间:</div>
                      <div v-for="(range, idx) in item.product.pricing_data?.ranges" :key="idx" class="tooltip-range">
                        <span>{{ range.min }}{{ range.max ? ` - ${range.max}` : '+' }} {{ item.product.pricing_data?.unit || 'lb' }}:</span>
                        <span class="tooltip-price">
                          <span v-if="rangeHasSale(item.product, range)" class="product-price-original">${{ formatStatMoney(range.price) }}</span>
                          ${{ formatStatMoney(rangePaid(item.product, range)) }}/{{ item.product.pricing_data?.unit || 'lb' }}
                        </span>
                      </div>
                    </div>
                    <div v-else-if="item.product.pricing_type === 'unit_weight'" class="tooltip-row">
                      <span class="tooltip-label">单价:</span>
                      <span class="tooltip-value">${{ formatStatMoney(item.product.pricing_data?.price_per_unit) }}/{{ item.product.pricing_data?.unit || 'lb' }}</span>
                    </div>
                    <div v-else-if="item.product.pricing_type === 'bundled_weight'" class="tooltip-section">
                      <div class="tooltip-row">
                        <span class="tooltip-label">单价:</span>
                        <span class="tooltip-value">${{ formatStatMoney(item.product.pricing_data?.price_per_unit) }}/{{ item.product.pricing_data?.unit || 'lb' }}</span>
                      </div>
                      <div class="tooltip-row">
                        <span class="tooltip-label">重量范围:</span>
                        <span class="tooltip-value">{{ item.product.pricing_data?.min_weight }} - {{ item.product.pricing_data?.max_weight }} {{ item.product.pricing_data?.unit || 'lb' }}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
          </div>
        </div>
      </div>
      <div class="items-breakdown">
        <div class="breakdown-row">
          <span class="breakdown-label">商品小计:</span>
          <span class="breakdown-value">${{ orderSubtotalFormatted(order) }}</span>
        </div>
        <div
          v-if="storeCreditApplied(order) > 0"
          class="breakdown-row"
        >
          <span class="breakdown-label">代金券:</span>
          <span class="breakdown-value breakdown-value--credit">-${{ moneyCredit(order) }}</span>
        </div>
        <div
          v-if="orderAdjustmentNumber(order) !== 0"
          class="breakdown-row"
        >
          <span class="breakdown-label">价格调整:</span>
          <span
            :class="['breakdown-value', orderAdjustmentNumber(order) >= 0 ? 'adjust-positive' : 'adjust-negative']"
          >
            {{ orderAdjustmentNumber(order) >= 0 ? '+' : '-' }}${{ orderAdjustmentAbsFormatted(order) }}
          </span>
        </div>
        <div
          v-if="order.delivery_method === 'delivery'"
          class="breakdown-row"
        >
          <span class="breakdown-label">配送费:</span>
          <span class="breakdown-value">{{ shippingFeeDisplay(order) }}</span>
        </div>
        <div class="breakdown-row breakdown-row--due">
          <span class="breakdown-label">应付金额:</span>
          <span class="breakdown-value breakdown-value--due">${{ moneyDue(order) }}</span>
        </div>
      </div>
    </div>
    
        <div class="order-actions" @click.stop v-if="showActions">
          <!-- Payment Status Toggle -->
          <button 
            v-if="order.status !== 'cancelled' && order.payment_status === 'unpaid' && order.payment_method !== 'card'"
            @click="$emit('update-payment', order)" 
            class="action-btn payment-btn">
            标记为已付款
          </button>
          
          <!-- Shipping Status Toggle for Delivery Orders -->
          <button 
            v-if="order.status !== 'cancelled' && order.status !== 'completed' && order.delivery_method === 'delivery' && order.status === 'preparing' && order.payment_status === 'paid'"
            @click="$emit('mark-shipped', order)" 
            class="action-btn shipping-btn">
            标记为已发货
          </button>
          
          <!-- Pickup Status Toggle for Pickup Orders -->
          <button 
            v-if="order.status !== 'cancelled' && order.status !== 'completed' && order.delivery_method === 'pickup' && (order.status === 'preparing' || order.status === 'ready_for_pickup')"
            @click="$emit('mark-shipped', order)" 
            class="action-btn pickup-btn">
            标记为已取货
          </button>
          
          <!-- Order Status Updates -->
          <button 
            v-if="order.status === 'confirmed'"
            @click="$emit('update-status', order.id, 'preparing')" 
            class="action-btn preparing-btn">
            开始配货
          </button>
          
          <button 
            v-if="order.status === 'preparing' && order.delivery_method === 'pickup'"
            @click="$emit('update-status', order.id, 'ready_for_pickup')" 
            class="action-btn ready-btn">
            通知取货
          </button>
          
          <button 
            v-if="order.status === 'preparing' && order.delivery_method === 'delivery' && order.payment_status === 'paid'"
            @click="$emit('update-status', order.id, 'out_for_delivery')" 
            class="action-btn delivery-btn">
            开始配送
          </button>
          
          <!-- Cancel Order -->
          <button 
            v-if="order.status !== 'completed' && order.status !== 'cancelled'"
            @click="$emit('cancel', order.id)" 
            class="action-btn cancel-btn">
            取消订单
          </button>
        </div>
  </div>
</template>

<script>
import apiClient from '../api/client'
import { useModal } from '../composables/useModal'
import { orderHasMissingFinalWeight } from '../utils/orderWeightValidation'
import {
  orderStoreCreditAppliedNumber,
  orderAmountDueNumber,
  orderSubtotalNumber,
  orderAdjustmentNumber as computeOrderAdjustment,
  formatOrderMoney2
} from '../utils/orderPricing'
import OrderLineDisplay from './OrderLineDisplay.vue'
import AddressDetails from './AddressDetails.vue'
import { toOrderLineDisplay } from '../utils/orderItemPricing'
import {
  formatProductCompareAt,
  formatProductListPrice,
  isProductOnSale,
  weightRangePaidPrice
} from '../utils/productPriceDisplay'

export default {
  name: 'OrderCard',
  components: { OrderLineDisplay, AddressDetails },
  setup() {
    const { confirm, success, error } = useModal()
    return { confirm, success, error }
  },
  props: {
    order: {
      type: Object,
      required: true
    },
    showDelete: {
      type: Boolean,
      default: true
    },
    showActions: {
      type: Boolean,
      default: true
    },
    itemsExpandedByDefault: {
      type: Boolean,
      default: false
    },
    showGroupDeal: {
      type: Boolean,
      default: true
    }
  },
  emits: ['click', 'delete', 'update-payment', 'mark-shipped', 'update-status', 'cancel', 'mark-packing-complete'],
  data() {
    return {
      showOrderItems: this.itemsExpandedByDefault
    }
  },
  computed: {
    hasMissingFinalWeight() {
      return orderHasMissingFinalWeight(this.order)
    },
    hasCutting() {
      return (this.order?.items || []).some((item) => !!item.cutting)
    }
  },
  methods: {
    formatStatMoney(value) {
      return formatOrderMoney2(value)
    },
    formatProductListPrice,
    formatProductCompareAt,
    isProductOnSale,
    rangePaid(product, range) {
      return weightRangePaidPrice(product, range)
    },
    rangeHasSale(product, range) {
      const list = parseFloat(range?.price || 0)
      return this.rangePaid(product, range) < list
    },
    toOrderLineDisplay,
    toggleOrderItems() {
      this.showOrderItems = !this.showOrderItems
    },
    handleCardClick() {
      this.$emit('click', this.order)
    },
    getStatusText(status) {
      const statusMap = {
        'draft': '未提交订单',
        'submitted': '已提交订单',
        'confirmed': '已确认订单',
        'preparing': '正在配货',
        'packing_complete': '配货完成',
        'ready_for_pickup': '可以取货',
        'out_for_delivery': '正在配送',
        'delivering': '正在配送',
        'delivered': '已送达',
        'completed': '订单完成',
        'cancelled': '已取消'
      }
      return statusMap[status] || status
    },
    getPaymentStatusText(orderOrStatus) {
      if (typeof orderOrStatus === 'string') {
        return { unpaid: '未付款', paid: '已付款' }[orderOrStatus] || orderOrStatus
      }
      const order = orderOrStatus || {}
      if (order.payment_status === 'paid') return '已付款'
      if (order.payment_method === 'card' && order.stripe_charge_status === 'failed') return '扣款失败'
      if (order.payment_method === 'card') return order.has_card_on_file || order.stripe_card_last4 ? '已绑卡' : '未绑卡'
      return { unpaid: '未付款', paid: '已付款' }[order.payment_status] || order.payment_status
    },
    paymentStatusClass(order) {
      if (order.payment_status === 'paid') return 'payment-paid'
      if (order.payment_method === 'card' && order.stripe_charge_status === 'failed') return 'payment-failed'
      if (order.payment_method === 'card' && (order.has_card_on_file || order.stripe_card_last4)) return 'payment-card-on-file'
      if (order.payment_method === 'card') return 'payment-unpaid'
      return `payment-${order.payment_status}`
    },
    moneyCredit(o) {
      return formatOrderMoney2(orderStoreCreditAppliedNumber(o))
    },
    moneyDue(o) {
      return formatOrderMoney2(orderAmountDueNumber(o))
    },
    storeCreditApplied(o) {
      return orderStoreCreditAppliedNumber(o)
    },
    orderSubtotalFormatted(o) {
      return formatOrderMoney2(orderSubtotalNumber(o))
    },
    orderAdjustmentNumber(o) {
      return computeOrderAdjustment(o)
    },
    orderAdjustmentAbsFormatted(o) {
      return formatOrderMoney2(Math.abs(computeOrderAdjustment(o)))
    },
    shippingFeeDisplay(o) {
      if (!o) return '免运费'
      const n = parseFloat(o.shipping_fee)
      if (!Number.isFinite(n) || n <= 0) return '免运费'
      return `$${formatOrderMoney2(n)}`
    },
    calculateSubtotal() {
      if (!this.order.items || !Array.isArray(this.order.items) || this.order.items.length === 0) {
        return 0
      }
      
      return this.order.items.reduce((sum, item) => {
        // Use total_price if available, otherwise calculate from unit_price * quantity
        const itemTotal = parseFloat(item.total_price || (item.unit_price * item.quantity) || 0)
        return sum + itemTotal
      }, 0)
    },
    async impersonateUser(userId) {
      const confirmed = await this.confirm('确定要以该用户身份登录吗？您将被重定向到用户端应用，可以直接修改订单。', {
        type: 'warning',
        title: '代登录确认'
      })
      if (!confirmed) {
        return
      }

      try {
        const response = await apiClient.post(`/admin/users/${userId}/impersonate`)
        const { redirect_url } = response.data
        
        // Redirect to app frontend with token
        window.location.href = redirect_url
      } catch (error) {
        await this.error(error.response?.data?.message || error.response?.data?.error || '代登录失败')
        console.error('Impersonate user error:', error)
      }
    },
    handleMarkPackingComplete() {
      this.$emit('mark-packing-complete', this.order)
    },
    formatPricingType(pricingType) {
      const typeMap = {
        'per_item': '按件计价',
        'weight_range': '按重量区间计价',
        'unit_weight': '按单位重量计价',
        'bundled_weight': '按捆绑重量计价'
      }
      return typeMap[pricingType] || pricingType
    }
  }
}
</script>

<style scoped>
.order-card {
  position: relative;
  background: var(--surface-card);
  border-radius: 16px;
  padding: var(--md-spacing-md);
  box-shadow: var(--md-elevation-1);
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  border: none;
  overflow: visible;
  cursor: pointer;
}

/* Laptop screens - more compact */
@media (max-width: 1366px) {
  .order-card {
    padding: var(--md-spacing-sm) var(--md-spacing-md);
    border-radius: 12px;
  }
}

.order-card:hover {
  background: var(--surface-card);
  box-shadow: 0px 4px 8px rgba(0, 0, 0, 0.16), 0px 2px 4px rgba(0, 0, 0, 0.23);
  transform: translateY(-2px);
}


.delete-icon-btn {
  position: absolute;
  top: var(--md-spacing-md);
  right: var(--md-spacing-md);
  z-index: 25;
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(158, 158, 158, 0.1);
  border: 1px solid rgba(158, 158, 158, 0.3);
  border-radius: 50%;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  color: #757575;
  padding: 0;
}

.delete-icon-btn:hover {
  background: rgba(244, 67, 54, 0.1);
  border-color: rgba(244, 67, 54, 0.5);
  color: #F44336;
  transform: scale(1.1);
}

.delete-icon-btn:active {
  transform: scale(0.95);
}

.delete-icon-btn svg {
  width: 18px;
  height: 18px;
}

@media (max-width: 1366px) {
  .delete-icon-btn {
    top: var(--md-spacing-sm);
    right: var(--md-spacing-md);
  }

  .order-card--deletable .order-header {
    padding-right: 40px;
  }
}

.order-card--deletable .order-header {
  padding-right: 42px;
}

.order-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--md-spacing-sm);
  padding-bottom: var(--md-spacing-sm);
  border-bottom: 1px solid rgba(0, 0, 0, 0.08);
}

/* Laptop screens - stack header on narrow screens */
@media (max-width: 1366px) {
  .order-header {
    flex-wrap: wrap;
    gap: var(--md-spacing-xs);
    margin-bottom: var(--md-spacing-xs);
    padding-bottom: var(--md-spacing-xs);
  }
  
  .order-id {
    font-size: 0.875rem;
  }
  
  .header-right {
    flex-wrap: wrap;
    gap: var(--md-spacing-xs);
  }
}

.order-id {
  font-size: 0.9375rem;
  font-weight: 600;
  color: rgba(0, 0, 0, 0.87);
  font-family: 'Courier New', monospace;
}

.header-right {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
}

.status-badges {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--md-spacing-sm);
}

.missing-weight-badge,
.cutting-badge,
.order-status,
.payment-status {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  padding: 4px 10px;
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
}

.missing-weight-badge {
  background: #FFEBEE;
  color: #B71C1C;
  border: 1px solid rgba(183, 28, 28, 0.25);
}

.cutting-badge {
  background: var(--warning-bg);
  color: var(--warning-text);
  border: 1px solid color-mix(in srgb, var(--warning-text) 28%, transparent);
}

.order-status,
.payment-status {
  border: 1px solid color-mix(in srgb, currentColor 26%, transparent);
}

/* Laptop screens - smaller badges */
@media (max-width: 1366px) {
  .status-badges {
    gap: 4px;
  }

  .missing-weight-badge,
  .cutting-badge,
  .order-status,
  .payment-status {
    padding: 3px 8px;
    font-size: 0.6875rem;
    border-radius: 10px;
  }
}

.status-submitted {
  background: var(--warning-bg);
  color: var(--warning-text);
}

.status-confirmed {
  background: #E3F2FD;
  color: #1565C0;
}

.status-preparing {
  background: #F3E5F5;
  color: #7B1FA2;
}

.status-packing_complete {
  background: #E1F5FE;
  color: #01579B;
}

.status-ready_for_pickup {
  background: #E8F5E9;
  color: #2E7D32;
}

.status-delivering,
.status-out_for_delivery {
  background: #E1F5FE;
  color: #0277BD;
}

.status-delivered {
  background: #E3F2FD;
  color: #1565C0;
}

.status-completed {
  background: #E8F5E9;
  color: #1B5E20;
}

.status-cancelled {
  background: #FFEBEE;
  color: #C62828;
}

.payment-unpaid {
  background: var(--warning-bg);
  color: var(--warning-text);
}

.payment-paid {
  background: #E8F5E9;
  color: #1B5E20;
}

.payment-failed {
  background: #FFEBEE;
  color: #C62828;
}

.payment-card-on-file {
  background: #E3F2FD;
  color: #1565C0;
}

.order-info-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
  gap: var(--md-spacing-md);
}

/* Laptop screens - more compact rows */
@media (max-width: 1366px) {
  .order-info-row {
    margin-bottom: 4px;
    gap: var(--md-spacing-sm);
  }
  
  .order-info-row .value {
    font-size: 0.8125rem;
  }
  
  .order-info-row .value.price {
    font-size: 0.9375rem;
  }
}

.order-info-user,
.order-info-group,
.order-info-delivery,
.order-info-address,
.order-notes {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  width: 100%;
  min-width: 0;
}

.order-info-row.order-address-row {
  display: block;
  width: 100%;
}

.order-info-user svg,
.order-info-group svg,
.order-info-delivery svg,
.order-info-address svg,
.order-notes svg {
  width: 18px;
  height: 18px;
  color: rgba(0, 0, 0, 0.6);
  flex-shrink: 0;
}

.order-info-address .value {
  flex: 1;
  word-break: break-word;
}

.order-info-address :deep(.address-details) {
  flex: 1;
  min-width: 0;
  width: 100%;
}

.order-info-address :deep(.civic-row),
.order-info-address :deep(.address-contact) {
  width: 100%;
}

.order-notes {
  align-items: flex-start;
}

.order-address-row,
.order-notes-row {
  padding-top: 6px;
}

.order-info-row .value {
  color: rgba(0, 0, 0, 0.87);
  font-size: 0.875rem;
}

.order-info-row .value.price {
  color: var(--md-primary);
  font-weight: 600;
  font-size: 1rem;
}

.price-note-small {
  font-size: 0.75rem;
  color: rgba(0, 0, 0, 0.5);
  margin-left: 4px;
  font-weight: normal;
}

.phone-badge {
  margin-left: 8px;
  padding: 2px 8px;
  background: var(--brand-tint);
  color: var(--text-primary);
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: 500;
}

/* Laptop screens - hide or simplify badges on small screens */
@media (max-width: 1366px) {
  .phone-badge,
  .wechat-badge {
    display: none;
  }
}

.wechat-badge {
  margin-left: 8px;
  padding: 2px 8px;
  background: #E8F5E9;
  color: #2E7D32;
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: 500;
}

.impersonate-btn-small {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: 8px;
  padding: 4px 10px;
  background: rgba(33, 150, 243, 0.1);
  color: #2196F3;
  border: 1px solid rgba(33, 150, 243, 0.3);
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
}

.impersonate-btn-small:hover {
  background: rgba(33, 150, 243, 0.2);
  border-color: rgba(33, 150, 243, 0.5);
  transform: translateY(-1px);
}

.impersonate-btn-small svg {
  width: 14px;
  height: 14px;
}

.order-actions {
  display: flex;
  gap: var(--md-spacing-sm);
  flex-wrap: wrap;
  margin-top: var(--md-spacing-sm);
}

/* Laptop screens - smaller action buttons */
@media (max-width: 1366px) {
  .order-actions {
    gap: 6px;
    margin-top: var(--md-spacing-xs);
  }
}

.action-btn {
  padding: 10px 24px;
  border: 1px solid rgba(0, 0, 0, 0.12);
  border-radius: 24px;
  font-size: 14px;
  font-weight: 500;
  letter-spacing: 0.1px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  min-height: 40px;
  box-shadow: var(--md-elevation-1);
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  text-transform: none;
  outline: none;
}

/* Laptop screens - more compact buttons */
@media (max-width: 1366px) {
  .action-btn {
    padding: 6px 16px;
    font-size: 0.8125rem;
    min-height: 32px;
    border-radius: 16px;
  }
}

.action-btn::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  width: 0;
  height: 0;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.1);
  transform: translate(-50%, -50%);
  transition: width 0.6s, height 0.6s, opacity 0.3s;
  opacity: 0;
}

.action-btn:hover {
  box-shadow: var(--md-elevation-2);
  transform: translateY(-1px);
}

.action-btn:active {
  box-shadow: var(--md-elevation-1);
  transform: translateY(0);
}

.action-btn:active::before {
  width: 300px;
  height: 300px;
  opacity: 1;
  transition: width 0s, height 0s, opacity 0.3s;
}

.payment-btn {
  background: #E8F5E9;
  color: #2E7D32;
  border: 1px solid rgba(46, 125, 50, 0.2);
}

.payment-btn:hover {
  background: #C8E6C9;
  border-color: rgba(46, 125, 50, 0.4);
}

.shipping-btn {
  background: #E1F5FE;
  color: #0277BD;
  border: 1px solid rgba(2, 119, 189, 0.2);
}

.shipping-btn:hover {
  background: #B3E5FC;
  border-color: rgba(2, 119, 189, 0.4);
}

.pickup-btn {
  background: var(--warning-bg);
  color: var(--warning-text);
  border: 1px solid color-mix(in srgb, var(--warning-text) 28%, transparent);
}

.pickup-btn:hover {
  background: color-mix(in srgb, var(--warning-text) 12%, var(--warning-bg));
  border-color: color-mix(in srgb, var(--warning-text) 40%, transparent);
}

.preparing-btn {
  background: #F3E5F5;
  color: #7B1FA2;
  border: 1px solid rgba(123, 31, 162, 0.2);
}

.preparing-btn:hover {
  background: #E1BEE7;
  border-color: rgba(123, 31, 162, 0.4);
}

.ready-btn {
  background: #E8F5E9;
  color: #2E7D32;
  border: 1px solid rgba(46, 125, 50, 0.2);
}

.ready-btn:hover {
  background: #C8E6C9;
  border-color: rgba(46, 125, 50, 0.4);
}

.delivery-btn {
  background: #E1F5FE;
  color: #0277BD;
  border: 1px solid rgba(2, 119, 189, 0.2);
}

.delivery-btn:hover {
  background: #B3E5FC;
  border-color: rgba(2, 119, 189, 0.4);
}

.cancel-btn {
  background: #FFEBEE;
  color: #C62828;
  border: 1px solid rgba(198, 40, 40, 0.2);
}

.cancel-btn:hover {
  background: #FFCDD2;
  border-color: rgba(198, 40, 40, 0.4);
}

.order-items-section {
  margin-top: 0;
  padding-top: 0;
  border-top: 1px solid rgba(0, 0, 0, 0.08);
  overflow: visible;
}

.items-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: var(--md-spacing-sm);
  font-size: 0.875rem;
  font-weight: 600;
  color: rgba(0, 0, 0, 0.7);
  cursor: pointer;
  padding: 0;
  border-radius: 8px;
  transition: background 0.2s;
}

.items-header:hover {
  background: rgba(0, 0, 0, 0.03);
}

.items-header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.items-header svg {
  width: 16px;
  height: 16px;
  color: rgba(0, 0, 0, 0.6);
}

.toggle-items-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  padding: 0;
  background: transparent;
  border: none;
  cursor: pointer;
  color: rgba(0, 0, 0, 0.6);
  transition: all 0.2s;
  flex-shrink: 0;
  border-radius: 4px;
}

.toggle-items-btn:hover {
  background: rgba(0, 0, 0, 0.05);
  color: var(--md-primary);
}

.toggle-items-btn svg {
  width: 18px;
  height: 18px;
  transition: transform 0.2s;
  transform: rotate(-90deg);
}

.order-items-section.items-expanded .toggle-items-btn svg {
  transform: rotate(0deg);
}

.items-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  overflow: visible;
}

.item-row {
  display: flex;
  align-items: flex-start;
  gap: var(--md-spacing-sm);
  padding: 8px 12px;
  background: rgba(0, 0, 0, 0.02);
  border-radius: 8px;
  font-size: 0.875rem;
  position: relative;
  z-index: 1;
}

.item-row:hover {
  z-index: 1001;
}

.item-line-display {
  flex: 1;
  min-width: 0;
}

.item-info-icon {
  flex-shrink: 0;
  margin-top: 2px;
}

.items-breakdown {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: var(--md-spacing-sm);
  padding-top: var(--md-spacing-sm);
  border-top: 2px solid rgba(0, 0, 0, 0.12);
}

.breakdown-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
  font-size: 0.875rem;
}

.breakdown-label {
  color: rgba(0, 0, 0, 0.65);
  font-weight: 500;
}

.breakdown-value {
  color: rgba(0, 0, 0, 0.87);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.breakdown-value--credit {
  color: #2e7d32;
}

.breakdown-value.adjust-positive {
  color: #1565c0;
}

.breakdown-value.adjust-negative {
  color: #c62828;
}

.breakdown-row--due {
  margin-top: 4px;
  padding: 8px 10px;
  border-radius: 10px;
  background: var(--warning-bg);
  border: 1px solid rgba(240, 168, 0, 0.45);
}

.breakdown-row--due .breakdown-label {
  font-weight: 700;
  color: var(--warning-text);
}

.breakdown-value--due {
  font-size: 1.05rem;
  font-weight: 800;
  color: #bf360c;
}

.quick-action-btn-header {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  padding: 6px 14px;
  border-radius: 16px;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  border: 1px solid rgba(1, 87, 155, 0.2);
  background: #E1F5FE;
  color: #01579B;
  flex-shrink: 0;
  box-shadow: 0px 1px 2px rgba(0, 0, 0, 0.1);
  outline: none;
  white-space: nowrap;
  font-size: 0.75rem;
  font-weight: 500;
}

/* Laptop screens - hide text, show icon only */
@media (max-width: 1366px) {
  .quick-action-btn-header {
    padding: 6px 10px;
  }
  
  .quick-action-text {
    display: none;
  }
}

.quick-action-btn-header svg {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}

.quick-action-text {
  font-size: 0.75rem;
  font-weight: 500;
}

.quick-action-btn-header:hover {
  background: #B3E5FC;
  border-color: rgba(1, 87, 155, 0.4);
  box-shadow: 0px 2px 4px rgba(0, 0, 0, 0.15);
  transform: translateY(-1px);
}

.quick-action-btn-header:active {
  background: #81D4FA;
  box-shadow: 0px 1px 2px rgba(0, 0, 0, 0.1);
  transform: translateY(0);
}

/* Product Info Icon and Tooltip */
.product-info-icon {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  flex-shrink: 0;
  cursor: help;
  color: rgba(0, 0, 0, 0.4);
  transition: all 0.2s;
}

.product-info-icon svg {
  width: 16px;
  height: 16px;
}

.product-info-icon:hover {
  color: var(--brand-ink);
  transform: scale(1.1);
}

.price-tooltip {
  position: absolute;
  left: calc(100% + 8px);
  top: 50%;
  transform: translateY(-50%);
  opacity: 0;
  visibility: hidden;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  pointer-events: none;
  z-index: 1000;
}

.product-info-icon:hover .price-tooltip {
  opacity: 1;
  visibility: visible;
  left: calc(100% + 12px);
}

.tooltip-content {
  background: var(--surface-card);
  border-radius: 12px;
  box-shadow: 0px 4px 20px rgba(0, 0, 0, 0.15), 0px 2px 8px rgba(0, 0, 0, 0.1);
  padding: 12px 16px;
  min-width: 260px;
  max-width: 350px;
  width: max-content;
  border: 1px solid rgba(0, 0, 0, 0.08);
  position: relative;
}

.tooltip-content::after {
  content: '';
  position: absolute;
  left: -6px;
  top: 50%;
  width: 12px;
  height: 12px;
  background: var(--surface-card);
  border-left: 1px solid rgba(0, 0, 0, 0.08);
  border-bottom: 1px solid rgba(0, 0, 0, 0.08);
  transform: translateY(-50%) rotate(45deg);
}

.tooltip-header {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--md-on-surface);
  margin-bottom: 8px;
  padding-bottom: 8px;
  border-bottom: 2px solid var(--md-primary);
}

.tooltip-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.tooltip-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  font-size: 0.8125rem;
}

.tooltip-label {
  color: rgba(0, 0, 0, 0.6);
  font-weight: 500;
  white-space: nowrap;
}

.tooltip-value {
  color: var(--md-on-surface);
  font-weight: 600;
  text-align: right;
}

.product-price-original {
  margin-right: 6px;
  font-weight: 500;
  color: rgba(0, 0, 0, 0.45);
  text-decoration: line-through;
}

.tooltip-divider {
  height: 1px;
  background: rgba(0, 0, 0, 0.08);
  margin: 4px 0;
}

.tooltip-section {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.tooltip-section .tooltip-label {
  display: block;
  margin-bottom: 4px;
}

.tooltip-range {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 8px;
  background: rgba(240, 168, 0, 0.05);
  border-radius: 6px;
  font-size: 0.75rem;
  gap: 8px;
  white-space: nowrap;
}

.tooltip-range span:first-child {
  color: rgba(0, 0, 0, 0.7);
}

.tooltip-price {
  color: var(--md-primary);
  font-weight: 600;
  white-space: nowrap;
}

/* Laptop Responsive Styles */
@media (max-width: 1366px) {
  .order-header {
    flex-direction: row;
    align-items: center;
  }

  .impersonate-btn-small {
    font-size: 0.6875rem;
    padding: 3px 8px;
  }
}

/* Tablet Responsive Styles */
@media (max-width: 1024px) {
  .order-header {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .header-right {
    width: 100%;
    justify-content: space-between;
  }
  
  .phone-badge,
  .wechat-badge {
    display: inline-block;
  }
  
  .order-info-user {
    flex-wrap: wrap;
  }
}

/* Phone: full-width pricing, stacked rows */
@media (max-width: 767px) {
  .order-card {
    padding: 12px 12px 14px;
  }

  .order-header {
    gap: 8px;
  }

  .order-id {
    font-size: 0.8125rem;
    word-break: break-all;
  }

  .header-right {
    flex-wrap: wrap;
    gap: 8px;
    align-items: flex-start;
  }

  .status-badges {
    flex-wrap: wrap;
    gap: 6px;
  }

  .packing-complete-btn {
    width: 100%;
    justify-content: center;
    margin-top: 4px;
  }

  .order-info-row .order-info-user {
    width: 100%;
    min-width: 0;
    align-items: flex-start;
    flex-wrap: wrap;
    row-gap: 8px;
  }

  /* Second row: full-width, easy to tap */
  .order-info-user .impersonate-btn-small {
    flex: 1 1 100%;
    width: 100%;
    max-width: 100%;
    margin-left: 0;
    margin-top: 2px;
    box-sizing: border-box;
    justify-content: center;
    min-height: 40px;
    padding: 8px 12px;
    border-radius: 10px;
    align-self: stretch;
  }

  .breakdown-value--due {
    font-size: 1rem;
  }

  .order-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .action-btn {
    width: 100%;
    justify-content: center;
  }
}

</style>

