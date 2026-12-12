<template>
  <div class="orders-page">
    <header class="page-header">
      <h1>我的订单</h1>
    </header>

    <!-- Not Authenticated State -->
    <div v-if="!isAuthenticated" class="not-authenticated-state">
      <div class="empty-icon">
        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
        </svg>
      </div>
      <h2>未登录</h2>
      <p>请先登录以查看您的订单</p>
      <button @click="goToLogin" class="signup-btn">立即登录</button>
    </div>
    
    <div v-else-if="loading" class="loading">加载中...</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else-if="orders.length === 0" class="empty-state">
      <div class="empty-icon">
        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4" />
        </svg>
      </div>
      <h2>暂无订单</h2>
      <p>您还没有任何订单，快去参与团购吧！</p>
    </div>
    <div v-else class="orders-list">
      <!-- Filter Tabs -->
      <div class="filter-tabs">
        <button
          v-for="tab in tabs"
          :key="tab.key"
          @click="activeTab = tab.key; filterOrders()"
          :class="['tab', { active: activeTab === tab.key }]"
        >
          {{ tab.label }}
        </button>
      </div>

      <!-- Orders List -->
      <div class="orders-container">
        <div 
          v-for="order in filteredOrders" 
          :key="order.id" 
          class="order-card"
          :class="{ 'completed-order': order.status === 'completed' }"
          @click="viewOrderDetail(order)">
          <div class="order-header">
            <div class="order-info">
              <span class="order-number">订单号: {{ order.order_number }}</span>
              <span class="order-date">{{ formatDate(order.created_at) }}</span>
            </div>
            <span :class="['status-badge', getStatusClass(order.status)]">
              {{ getStatusLabel(order.status) }}
            </span>
          </div>

          <div v-if="order.group_deal" class="group-deal-info">
            <h3>{{ order.group_deal.title }}</h3>
            <div class="deal-dates">
              <span v-if="order.group_deal.pickup_date" class="date-item">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" class="date-icon">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
                </svg>
                取货日期: {{ formatPickupDate(order.group_deal.pickup_date) }}
              </span>
              <span
                v-if="order.delivery_method === 'delivery' && order.delivery_time_slot"
                class="date-item"
              >
                配送时段: {{ deliverySlotLabel(order.delivery_time_slot) }}
              </span>
            </div>
          </div>

          <div class="order-items">
            <div v-for="item in order.items" :key="item.id" class="order-item">
              <div v-if="item.product && (item.product.image_thumb || item.product.image)" class="item-image">
                <ProductThumb
                  :key="item.product.image_thumb || item.product.image"
                  :src="item.product.image_thumb || item.product.image"
                  :alt="item.product.name"
                />
              </div>
              <div v-else class="item-image placeholder">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
                </svg>
              </div>
              <div class="item-details">
                <OrderLineDisplay
                  :item="toOrderLineDisplay(item)"
                  class="order-line-in-card"
                />
              </div>
            </div>
          </div>

          <!-- QR Code Section for Ready for Pickup -->
          <div v-if="order.status === 'ready_for_pickup'" class="qr-code-section">
            <!-- Show button if modal hasn't been shown yet -->
            <div v-if="!ordersWithModalShown.has(order.id)" class="pickup-button-container">
              <button @click.stop="openEMTModal(order)" class="pickup-qr-btn">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M12 4v1m6 11h2m-6 0h-2v4m0-11v3m0 0h.01M12 12h4.01M16 20h4M4 12h4m12 0h.01M5 8h2a1 1 0 001-1V5a1 1 0 00-1-1H5a1 1 0 00-1 1v2a1 1 0 001 1zm12 0h2a1 1 0 001-1V5a1 1 0 00-1-1h-2a1 1 0 00-1 1v2a1 1 0 001 1zM5 20h2a1 1 0 001-1v-2a1 1 0 00-1-1H5a1 1 0 00-1 1v2a1 1 0 001 1z" />
                </svg>
                扫码取货
              </button>
            </div>
            <!-- Show QR code and EMT button if modal has been shown -->
            <div v-else class="qr-code-container">
              <h4 class="qr-code-title">取货码</h4>
              <div class="qr-code-wrapper">
                <canvas :ref="el => setQRRef(order.id, el)" class="qr-code-canvas"></canvas>
              </div>
              <div class="pickup-code-text">{{ getPickupCode(order.order_number) }}</div>
              <button @click.stop="openEMTModal(order)" class="emt-instruction-btn">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                EMT Instruction
              </button>
            </div>
          </div>

          <!-- Completed order: logistics + points as one slim meta strip (no heavy panels) -->
          <div v-if="order.status === 'completed'" class="order-meta-strip">
            <div class="order-meta-logistics">
              <div
                v-if="order.delivery_method === 'delivery'"
                class="order-meta-one-line"
                :title="order.address ? deliveryLineTooltip(order.address) : ''"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  stroke-width="2"
                  class="order-meta-title-icon"
                  aria-hidden="true"
                >
                  <path stroke-linecap="round" stroke-linejoin="round" d="M3 3h2l.4 2M7 13h10l4-8H5.4M7 13L5.4 5M7 13l-2.293 2.293c-.63.63-.184 1.707.707 1.707H17m0 0a2 2 0 100 4 2 2 0 000-4zm-8 2a2 2 0 11-4 0 2 2 0 014 0z" />
                </svg>
                <span class="order-meta-one-line-text">{{ deliveryOneLine(order) }}</span>
              </div>
              <div v-else class="order-meta-one-line">
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  stroke-width="2"
                  class="order-meta-title-icon"
                  aria-hidden="true"
                >
                  <path stroke-linecap="round" stroke-linejoin="round" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                  <path stroke-linecap="round" stroke-linejoin="round" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
                <span class="order-meta-one-line-text">{{ pickupOneLine(order) }}</span>
              </div>
            </div>
            <div
              v-if="isOrderPaidDisplay(order) && order.points_earned"
              class="order-meta-points"
            >
              <span class="order-meta-points-left">
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  stroke-width="2"
                  class="order-meta-points-icon"
                  aria-hidden="true"
                >
                  <path stroke-linecap="round" stroke-linejoin="round" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <span class="order-meta-points-label">获得积分</span>
              </span>
              <span class="order-meta-points-pill">{{ formatPointsDisplay(order.points_earned) }}</span>
            </div>
          </div>

          <div class="order-footer">
            <div class="order-footer-totals">
              <div class="order-pricing-row">
                <span class="order-pricing-label">商品小计</span>
                <span class="order-pricing-value">${{ formatOrderMoney(orderSubtotalNumber(order)) }}</span>
              </div>
              <div
                v-if="orderStoreCreditApplied(order) > 0"
                class="order-pricing-row order-pricing-row--credit"
              >
                <span class="order-pricing-label">代金券</span>
                <span class="order-pricing-value order-pricing-value--credit">-${{ formatOrderMoney(orderStoreCreditApplied(order)) }}</span>
              </div>
              <div
                v-if="orderAdjustmentNumber(order) !== 0"
                class="order-pricing-row"
              >
                <span class="order-pricing-label">价格调整</span>
                <span
                  :class="[
                    'order-pricing-value',
                    orderAdjustmentNumber(order) >= 0
                      ? 'order-pricing-value--adjust-pos'
                      : 'order-pricing-value--adjust-neg'
                  ]"
                >
                  {{ orderAdjustmentNumber(order) >= 0 ? '+' : '-' }}${{ formatOrderMoney(Math.abs(orderAdjustmentNumber(order))) }}
                </span>
              </div>
              <div
                v-if="order.delivery_method === 'delivery'"
                class="order-pricing-row"
              >
                <span class="order-pricing-label">配送费</span>
                <span class="order-pricing-value">{{ orderShippingDisplay(order) }}</span>
              </div>
              <div class="order-pricing-row order-pricing-row--due">
                <span class="order-pricing-label">应付金额</span>
                <span class="order-pricing-value order-pricing-value--due">${{ formatOrderMoney(orderAmountDueNumber(order)) }}</span>
              </div>
            </div>
            <div class="footer-right">
              <div class="payment-status">
                <span :class="['payment-badge', getListPaymentStatusClass(order)]">
                  {{ getListPaymentStatusLabel(order) }}
                </span>
                <span v-if="boundCardLabel(order)" class="bound-card-mini">{{ boundCardLabel(order) }}</span>
                <button
                  v-if="canPayAgain(order)"
                  type="button"
                  class="pay-again-list-btn"
                  @click.stop="goPayAgain(order)"
                >
                  去付款
                </button>
              </div>
              <div class="order-actions" @click.stop>
                <span v-if="order.status === 'completed'" class="completed-badge">订单已完成</span>
                <template v-else-if="order.is_editable && order.status !== 'cancelled'">
                  <button @click.stop="viewOrderDetail(order)" class="edit-order-btn">
                    <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                    </svg>
                    {{ order.status === 'draft' ? '继续下单' : '修改订单' }}
                  </button>
                  <button
                    v-if="order.status === 'submitted' || order.status === 'draft'"
                    @click.stop="confirmCancelOrder(order)"
                    class="cancel-order-btn-small"
                  >
                    <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
                    </svg>
                    取消订单
                  </button>
                </template>
                <span v-else-if="order.status !== 'cancelled'" class="deadline-badge">已截单</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- EMT Instruction Modal -->
    <div v-if="showEMTModal" class="modal-overlay" @click="closeEMTModal">
      <div class="modal-content emt-modal" @click.stop>
        <div class="modal-header">
          <h2>EMT支付说明</h2>
          <button @click="closeEMTModal" class="close-btn">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        
        <div class="modal-body emt-modal-body">
          <div class="emt-instruction-text">
            <p>如果使用EMT支付，请待称重完成后支付最终金额，将EMT转到 grainstoryfarm@gmail.com</p>
            <p class="emt-bold-text"><strong>并在Email中备注您的下单账户电话号码</strong></p>
          </div>
          
          <div class="emt-info-lines">
            <div class="emt-info-line">
              <div class="emt-info-label">收款邮箱：</div>
              <div class="emt-info-value">grainstoryfarm@gmail.com</div>
              <button @click="copyToClipboard('grainstoryfarm@gmail.com')" class="copy-btn">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                </svg>
                复制
              </button>
            </div>
            
            <div class="emt-info-line">
              <div class="emt-info-label">您的电话：</div>
              <div class="emt-info-value">{{ userPhone || '未设置' }}</div>
              <button v-if="userPhone" @click="copyToClipboard(userPhone)" class="copy-btn">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                </svg>
                复制
              </button>
            </div>
          </div>
        </div>

        <div class="modal-footer">
          <button @click="closeEMTModal" class="confirm-btn-secondary">我知道了</button>
        </div>
      </div>
    </div>

    <!-- Cancel Order Modal -->
    <div v-if="showCancelModal" class="modal-overlay" @click="closeCancelModal">
      <div class="modal-content cancel-modal" @click.stop>
        <div class="modal-header">
          <h2>取消订单</h2>
          <button @click="closeCancelModal" class="close-btn">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        
        <div class="modal-body">
          <div class="cancel-warning">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            <div class="warning-content">
              <h3>确认取消订单？</h3>
              <p>您确定要取消此订单吗？</p>
              <p class="warning-text">订单取消后，您可以在截单前重新激活订单。</p>
            </div>
          </div>
          <div v-if="cancelError" class="error-message">
            {{ cancelError }}
          </div>
        </div>

        <div class="modal-footer">
          <button @click="closeCancelModal" class="cancel-btn-secondary">返回</button>
          <button @click="cancelOrder" class="confirm-cancel-btn" :disabled="cancelling">
            {{ cancelling ? '取消中...' : '确认取消' }}
          </button>
        </div>
      </div>
    </div>

  </div>
</template>

<script>
import apiClient from '../api/client'
import { useModal } from '../composables/useModal'
import QRCode from 'qrcode'
import { formatDateEST_CN, formatPickupDateTime_CN } from '../utils/date'
import { useAuthStore } from '../stores/auth'
import {
  orderAmountDueNumber,
  orderStoreCreditAppliedNumber,
  orderSubtotalNumber,
  orderAdjustmentNumber,
  orderShippingFeeNumber,
  formatOrderMoney2
} from '../utils/orderPricing'
import OrderLineDisplay from '../components/OrderLineDisplay.vue'
import ProductThumb from '../components/ProductThumb.vue'
import { toOrderLineDisplay } from '../utils/orderItemPricing'
import { customerPaymentDisplay, orderCardLabel } from '../utils/stripeCard'
import { deliveryTimeSlotLabel } from '@shared/order-pricing/deliveryTimeSlots.js'
import { shouldUseTwoStepEdit, twoStepEditPath } from '../utils/resumeOrderCheckout'

export default {
  name: 'Orders',
  components: { OrderLineDisplay, ProductThumb },
  setup() {
    const { success, error } = useModal()
    const authStore = useAuthStore()
    return { success, error, authStore }
  },
  data() {
    return {
      loading: true,
      error: null,
      orders: [],
      activeTab: 'all',
      tabs: [
        { key: 'all', label: '全部' },
        { key: 'draft', label: '未提交订单' },
        { key: 'pending', label: '待处理' },
        { key: 'confirmed', label: '已确认' },
        { key: 'completed', label: '已完成' },
        { key: 'cancelled', label: '已取消' }
      ],
      qrRefs: {},
      showEMTModal: false,
      emtModalOrder: null,
      ordersWithModalShown: new Set(),
      showCancelModal: false,
      orderToCancel: null,
      cancelling: false,
      cancelError: null
    }
  },
  computed: {
    isAuthenticated() {
      return this.authStore.isAuthenticated
    },
    user() {
      return this.authStore.currentUser
    },
    userPhone() {
      return this.user?.phone || null
    },
    filteredOrders() {
      if (this.activeTab === 'all') {
        return this.orders
      }
      if (this.activeTab === 'pending') {
        return this.orders.filter((order) => order.status === 'submitted')
      }
      return this.orders.filter(order => order.status === this.activeTab)
    }
  },
  mounted() {
    // Load auth from storage if not already loaded
    if (!this.authStore.token) {
      this.authStore.loadFromStorage()
    }
    
    // Only load orders if authenticated
    if (this.authStore.isAuthenticated) {
      this.loadOrdersWithModalShown()
      this.loadOrders()
      this.loadUser()
    }
  },
  updated() {
    // Generate QR codes after orders are loaded/updated
    this.$nextTick(() => {
      this.generateQRCodes()
    })
  },
  methods: {
    toOrderLineDisplay(item) {
      const line = toOrderLineDisplay(item)
      if (!item?.product && line) {
        line.display_name = '商品已下架'
      }
      return line
    },
    async loadUser() {
      if (!this.user) {
        // Try to fetch from API
        try {
          const response = await apiClient.get('/auth/me')
          if (response?.data?.user) {
            this.authStore.setUser(response.data.user)
          }
        } catch (error) {
          console.error('Failed to fetch user:', error)
        }
      }
    },
    async loadOrders() {
      this.loading = true
      this.error = null
      try {
        const response = await apiClient.get('/orders')
        this.orders = response.data.orders || []
        // Generate QR codes after loading
        this.$nextTick(() => {
          this.generateQRCodes()
        })
      } catch (error) {
        this.error = error.response?.data?.message || error.response?.data?.error || '加载订单失败'
        console.error('Failed to load orders:', error)
      } finally {
        this.loading = false
      }
    },
    filterOrders() {
      // Filtering is handled by computed property
    },
    formatDate(dateString) {
      return formatDateEST_CN(dateString)
    },
    formatPickupDate(dateString) {
      return formatPickupDateTime_CN(dateString)
    },
    deliverySlotLabel(slot) {
      return deliveryTimeSlotLabel(slot)
    },
    getStatusLabel(status) {
      const labels = {
        'draft': '未提交订单',
        'submitted': '已提交订单',
        'confirmed': '已确认订单',
        'preparing': '正在配货',
        'ready_for_pickup': '可以取货',
        'out_for_delivery': '正在配送',
        'delivering': '正在配送', // Legacy fallback
        'delivered': '已送达',
        'completed': '订单完成',
        'cancelled': '已取消',
        // Legacy/fallback
        'pending': '待处理',
        'processing': '处理中'
      }
      return labels[status] || status
    },
    getStatusClass(status) {
      const classes = {
        'draft': 'draft',
        'submitted': 'pending',
        'confirmed': 'confirmed',
        'preparing': 'processing',
        'ready_for_pickup': 'processing',
        'out_for_delivery': 'processing',
        'delivering': 'processing', // Legacy fallback
        'delivered': 'processing',
        'completed': 'completed',
        'cancelled': 'cancelled',
        // Legacy/fallback
        'pending': 'pending',
        'processing': 'processing'
      }
      return classes[status] || 'pending'
    },
    getPaymentStatusLabel(status) {
      const labels = {
        'pending': '待支付',
        'unpaid': '未支付',
        'paid': '已支付',
        'failed': '支付失败',
        'refunded': '已退款'
      }
      return labels[status] || status
    },
    getPaymentStatusClass(status) {
      const classes = {
        'pending': 'pending',
        'unpaid': 'pending',
        'paid': 'paid',
        'failed': 'failed',
        'refunded': 'refunded'
      }
      return classes[status] || 'pending'
    },
    orderSubtotalNumber,
    orderAdjustmentNumber,
    orderAmountDueNumber,
    orderShippingDisplay(order) {
      if (!order || order.delivery_method !== 'delivery') return '免运费'
      const n = orderShippingFeeNumber(order)
      if (!Number.isFinite(n) || n <= 0) return '免运费'
      return `$${formatOrderMoney2(n)}`
    },
    orderStoreCreditApplied(order) {
      return orderStoreCreditAppliedNumber(order)
    },
    formatOrderMoney(value) {
      return formatOrderMoney2(value)
    },
    /** Treat store-credit–covered orders ( nothing left to pay ) as 已支付 for display. */
    isOrderPaidDisplay(order) {
      if (!order) return false
      if (order.payment_status === 'paid') return true
      return orderAmountDueNumber(order) <= 0 && this.orderStoreCreditApplied(order) > 0
    },
    boundCardLabel(order) {
      return orderCardLabel(order)
    },
    getListPaymentStatusLabel(order) {
      if (this.isOrderPaidDisplay(order)) return '已支付'
      return customerPaymentDisplay(order).label
    },
    getListPaymentStatusClass(order) {
      if (this.isOrderPaidDisplay(order)) return 'paid'
      const key = customerPaymentDisplay(order).key
      if (key === 'ready') return 'card-on-file'
      if (key === 'no_card' || key === 'unpaid') return 'pending'
      return key
    },
    canPayAgain(order) {
      return order
        && order.payment_status !== 'paid'
        && order.stripe_charge_status === 'failed'
        && Boolean(order.stripe_payment_link_url)
    },
    goPayAgain(order) {
      if (order?.stripe_payment_link_url) {
        window.location.href = order.stripe_payment_link_url
      }
    },
    viewOrderDetail(order) {
      if (shouldUseTwoStepEdit(order)) {
        const path = twoStepEditPath(order)
        if (path) {
          this.$router.push(path)
          return
        }
      }
      this.$router.push(`/orders/${order.id}`)
    },
    formatPickupLocation(location) {
      const locationMap = {
        markham: '万锦',
        northyork: '北约克',
        scarborough: '士嘉堡',
        downtown: '市中心'
      }
      return locationMap[location] || location
    },
    pickupOneLine(order) {
      if (order.delivery_method !== 'pickup') return '自取'
      if (!order.pickup_location) return '自取'
      return `自取 · ${this.formatPickupLocation(order.pickup_location)}`
    },
    deliveryOneLine(order) {
      if (order.delivery_method !== 'delivery') return '配送'
      const a = order.address
      if (!a) return '配送'
      const line12 = [a.address_line1, a.address_line2].filter(Boolean).join(' ').trim()
      const cityZip = [a.city, a.postal_code].filter(Boolean).join(', ')
      const parts = [a.recipient_name, a.phone, line12 || null, cityZip || null].filter(Boolean)
      return `配送 · ${parts.join(' · ')}`
    },
    deliveryLineTooltip(a) {
      if (!a) return ''
      const extra = a.delivery_instructions ? `\n备注：${a.delivery_instructions}` : ''
      return `${this.deliveryOneLine({ delivery_method: 'delivery', address: a })}${extra}`
    },
    formatPointsDisplay(n) {
      const num = Number(n)
      if (!Number.isFinite(num)) return '—'
      return `${num.toLocaleString('en-CA')} 积分`
    },
    setQRRef(orderId, el) {
      if (el) {
        this.qrRefs[orderId] = el
      }
    },
    async generateQRCodes() {
      // Generate QR codes for orders with ready_for_pickup status
      await this.$nextTick()
      for (const order of this.orders) {
        if (order.status === 'ready_for_pickup') {
          const canvas = this.qrRefs[order.id]
          if (canvas && !canvas.dataset?.qrGenerated) {
            try {
              // Use last part of order_number for QR code (e.g., "CGN7O7" from "GSF-20231225123456-CGN7O7")
              const pickupCode = this.getPickupCode(order.order_number)
              await QRCode.toCanvas(canvas, pickupCode, {
                width: 200,
                margin: 2,
                color: {
                  dark: '#000000',
                  light: '#FFFFFF'
                }
              })
              canvas.dataset.qrGenerated = 'true'
            } catch (error) {
              console.error('Failed to generate QR code:', error)
            }
          }
        }
      }
    },
    getPickupCode(orderNumber) {
      // Extract last part of order_number (after last dash)
      // e.g., "GSF-20231225123456-CGN7O7" -> "CGN7O7"
      if (!orderNumber) return ''
      const parts = orderNumber.split('-')
      return parts[parts.length - 1] || orderNumber
    },
    openEMTModal(order) {
      this.emtModalOrder = order
      this.showEMTModal = true
    },
    closeEMTModal() {
      if (this.emtModalOrder) {
        // Mark that modal has been shown for this order
        this.markOrderModalShown(this.emtModalOrder.id)
        // Generate QR code for this order if not already generated
        this.$nextTick(() => {
          this.generateQRCodes()
        })
      }
      this.showEMTModal = false
      this.emtModalOrder = null
    },
    loadOrdersWithModalShown() {
      try {
        const stored = localStorage.getItem('orders_with_modal_shown')
        if (stored) {
          const orderIds = JSON.parse(stored)
          this.ordersWithModalShown = new Set(orderIds)
        }
      } catch (error) {
        console.error('Failed to load orders with modal shown:', error)
        this.ordersWithModalShown = new Set()
      }
    },
    markOrderModalShown(orderId) {
      this.ordersWithModalShown.add(orderId)
      // Persist to localStorage
      try {
        const orderIds = Array.from(this.ordersWithModalShown)
        localStorage.setItem('orders_with_modal_shown', JSON.stringify(orderIds))
      } catch (error) {
        console.error('Failed to save orders with modal shown:', error)
      }
    },
    goToLogin() {
      this.$router.push('/login')
    },
    async copyToClipboard(text) {
      try {
        await navigator.clipboard.writeText(text)
        await this.success('已复制到剪贴板')
      } catch (error) {
        console.error('Failed to copy:', error)
        // Fallback for older browsers
        const textArea = document.createElement('textarea')
        textArea.value = text
        textArea.style.position = 'fixed'
        textArea.style.opacity = '0'
        document.body.appendChild(textArea)
        textArea.select()
        try {
          document.execCommand('copy')
          await this.success('已复制到剪贴板')
        } catch (err) {
          await this.error('复制失败，请手动复制')
        }
        document.body.removeChild(textArea)
      }
    },
    confirmCancelOrder(order) {
      this.orderToCancel = order
      this.showCancelModal = true
      this.cancelError = null
    },
    closeCancelModal() {
      this.showCancelModal = false
      this.orderToCancel = null
      this.cancelError = null
    },
    async cancelOrder() {
      if (!this.orderToCancel) return
      
      this.cancelling = true
      this.cancelError = null
      
      try {
        const response = await apiClient.post(`/orders/${this.orderToCancel.id}/cancel`)
        
        // Update the order in the list
        const orderIndex = this.orders.findIndex(o => o.id === this.orderToCancel.id)
        if (orderIndex !== -1) {
          this.orders[orderIndex] = response.data.order
        }
        
        // Close modal and show success
        this.closeCancelModal()
        
        await this.success('订单已取消')
        
        // Reload orders to get fresh data
        await this.loadOrders()
      } catch (error) {
        this.cancelError = error.response?.data?.message || error.response?.data?.error || '取消订单失败'
        console.error('Failed to cancel order:', error)
      } finally {
        this.cancelling = false
      }
    }
  }
}
</script>

<style scoped>
.orders-page {
  min-height: 100vh;
  background: var(--md-background);
  padding-bottom: calc(80px + env(safe-area-inset-bottom)); /* Space for bottom nav */
}

.page-header {
  background: linear-gradient(135deg, #F9D561 0%, #F59B34 100%);
  padding: var(--md-spacing-lg);
  position: sticky;
  top: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--md-spacing-md);
  padding-top: calc(var(--md-spacing-lg) + var(--app-safe-top, env(safe-area-inset-top, 0px)));
}

.header-logo {
  width: 40px;
  height: 40px;
  object-fit: contain;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.15));
}

.page-header h1 {
  font-size: var(--md-headline-size);
  color: white;
  font-weight: 500;
  letter-spacing: -0.5px;
}

.loading, .error {
  text-align: center;
  padding: var(--md-spacing-xl);
  color: var(--md-on-surface-variant);
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: var(--md-spacing-xl);
  text-align: center;
  min-height: 50vh;
}

.empty-icon {
  width: 80px;
  height: 80px;
  color: var(--md-on-surface-variant);
  opacity: 0.5;
  margin-bottom: var(--md-spacing-md);
}

.empty-icon svg {
  width: 100%;
  height: 100%;
}

.empty-state h2 {
  font-size: var(--md-title-size);
  color: var(--md-on-surface);
  margin-bottom: var(--md-spacing-sm);
}

.empty-state p {
  font-size: var(--md-body-size);
  color: var(--md-on-surface-variant);
}

.not-authenticated-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: var(--md-spacing-xl);
  text-align: center;
  min-height: 50vh;
}

.not-authenticated-state .empty-icon {
  width: 80px;
  height: 80px;
  color: var(--md-on-surface-variant);
  opacity: 0.5;
  margin-bottom: var(--md-spacing-md);
}

.not-authenticated-state .empty-icon svg {
  width: 100%;
  height: 100%;
}

.not-authenticated-state h2 {
  font-size: var(--md-title-size);
  color: var(--md-on-surface);
  margin-bottom: var(--md-spacing-sm);
}

.not-authenticated-state p {
  font-size: var(--md-body-size);
  color: var(--md-on-surface-variant);
  margin-bottom: var(--md-spacing-xl);
}

.signup-btn {
  padding: var(--md-spacing-md) var(--md-spacing-xl);
  background: linear-gradient(135deg, #F9D561 0%, #F59B34 100%);
  color: white;
  border: none;
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: var(--md-elevation-2);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.signup-btn:hover {
  transform: translateY(-2px);
  box-shadow: var(--md-elevation-4);
}

.signup-btn:active {
  transform: translateY(0);
  box-shadow: var(--md-elevation-2);
}

.filter-tabs {
  display: flex;
  gap: var(--md-spacing-sm);
  padding: var(--md-spacing-md);
  background: var(--md-surface);
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  scrollbar-width: none;
  position: sticky;
  top: calc(var(--md-spacing-lg) * 2 + 24px);
  z-index: 99;
  box-shadow: var(--md-elevation-2);
}

.filter-tabs::-webkit-scrollbar {
  display: none;
}

.tab {
  padding: var(--md-spacing-sm) var(--md-spacing-lg);
  border: none;
  background: var(--md-surface-variant);
  color: var(--md-on-surface-variant);
  font-size: var(--md-label-size);
  font-weight: 500;
  cursor: pointer;
  border-radius: 20px;
  white-space: nowrap;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  flex-shrink: 0;
}

.tab.active {
  background: var(--md-primary);
  color: white;
  box-shadow: 0 2px 4px rgba(245, 155, 52, 0.3);
}

.orders-container {
  padding: var(--md-spacing-md);
  max-width: 600px;
  margin: 0 auto;
}

.order-card {
  background: var(--md-surface);
  border-radius: var(--md-radius-lg);
  padding: var(--md-spacing-md);
  margin-bottom: var(--md-spacing-md);
  box-shadow: var(--md-elevation-1);
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  cursor: pointer;
}

.order-card:hover {
  box-shadow: var(--md-elevation-2);
  transform: translateY(-2px);
}

.order-card.completed-order {
  cursor: default;
}

.order-card.completed-order:hover {
  transform: none;
}

.order-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: var(--md-spacing-md);
  padding-bottom: var(--md-spacing-sm);
  border-bottom: 1px solid var(--md-outline-variant);
}

.order-info {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-xs);
}

.order-number {
  font-size: var(--md-body-size);
  font-weight: 600;
  color: var(--md-on-surface);
}

.order-date {
  font-size: var(--md-label-size);
  font-weight: 400;
  color: var(--md-on-surface-variant);
}

.status-badge {
  padding: 0.25rem 0.75rem;
  border-radius: var(--md-radius-xl);
  font-size: calc(var(--md-label-size) + 2px);
  font-weight: 500;
  white-space: nowrap;
}

.status-badge.draft {
  background: rgba(245, 155, 52, 0.18);
  color: #c45f00;
}

.status-badge.pending {
  background: #FFF3E0;
  color: #D27529;
}

.status-badge.confirmed {
  background: #E3F2FD;
  color: #1565C0;
}

.status-badge.processing {
  background: #E8F5E9;
  color: #2E7D32;
}

.status-badge.completed {
  background: #4CAF50;
  color: white;
}

.status-badge.cancelled {
  background: #FFEBEE;
  color: #C62828;
}

.group-deal-info {
  margin-bottom: var(--md-spacing-md);
}

.group-deal-info h3 {
  font-size: var(--md-title-size);
  color: var(--md-on-surface);
  margin-bottom: var(--md-spacing-sm);
  font-weight: 500;
}

.deal-dates {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-xs);
}

.date-item {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-xs);
  font-size: var(--md-label-size);
  font-weight: 400;
  color: var(--md-on-surface-variant);
}

.date-icon {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}

.order-items {
  margin-bottom: var(--md-spacing-md);
}

.order-item {
  display: flex;
  gap: var(--md-spacing-md);
  padding: var(--md-spacing-sm) 0;
  border-bottom: 1px solid var(--md-outline-variant);
}

.order-item:last-child {
  border-bottom: none;
}

.item-image {
  width: 60px;
  height: 60px;
  border-radius: var(--md-radius-md);
  overflow: hidden;
  flex-shrink: 0;
  background: var(--md-surface-variant);
}

.item-image.placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--md-on-surface-variant);
  opacity: 0.5;
}

.item-image.placeholder svg {
  width: 32px;
  height: 32px;
}

.item-details {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-width: 0;
}

.item-details :deep(.order-line-in-card) {
  padding: 0;
  width: 100%;
}

.item-details h4 {
  font-size: var(--md-body-size);
  color: var(--md-on-surface);
  font-weight: 500;
  margin-bottom: var(--md-spacing-xs);
}

.item-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: var(--md-label-size);
  font-weight: 400;
  color: var(--md-on-surface-variant);
  flex-wrap: wrap;
  gap: var(--md-spacing-sm);
}

.item-weight {
  color: var(--md-primary);
  font-weight: 500;
}

.item-price {
  font-size: var(--md-label-size);
  font-weight: 600;
  color: var(--md-primary);
}

.order-footer-totals {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
  width: 100%;
}

.order-pricing-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--md-spacing-sm);
  min-height: calc((0.8125rem + 2px) * 1.4);
  line-height: 1.4;
}

.order-pricing-row--due {
  margin-top: 4px;
  padding-top: 6px;
  border-top: 1px solid rgba(28, 27, 31, 0.08);
}

.order-pricing-label {
  font-size: calc(0.75rem + 2px);
  font-weight: 500;
  color: var(--md-on-surface-variant);
  flex-shrink: 0;
  line-height: 1.4;
}

.order-pricing-value {
  font-size: calc(0.75rem + 2px);
  font-weight: 600;
  text-align: right;
  line-height: 1.4;
}

.order-pricing-value--credit {
  color: #2e7d32;
}

.order-pricing-value--adjust-pos {
  color: #1565c0;
}

.order-pricing-value--adjust-neg {
  color: #c62828;
}

.order-pricing-value--due {
  font-size: calc(0.8125rem + 2px);
  font-weight: 700;
  color: var(--md-primary);
  line-height: 1.4;
}

.order-footer {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  padding-top: var(--md-spacing-sm);
  border-top: 1px solid var(--md-outline-variant);
  gap: var(--md-spacing-sm);
}

.footer-right {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: var(--md-spacing-md);
  flex-shrink: 0;
}

.payment-status {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
}

.order-actions {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
  height: 100%;
}

.edit-order-btn {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-xs);
  padding: var(--md-spacing-sm) var(--md-spacing-md);
  border: 2px solid transparent;
  background: #F59B34;
  color: white;
  border-radius: var(--md-radius-md);
  font-size: calc(var(--md-label-size) + 2px);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  line-height: 1.5;
  height: 38px;
  box-shadow: 0 2px 4px rgba(255, 165, 0, 0.2);
}

.edit-order-btn svg {
  width: 16px;
  height: 16px;
}

.edit-order-btn:hover {
  background: var(--md-primary);
  transform: translateY(-1px);
  box-shadow: 0 4px 8px rgba(255, 165, 0, 0.3);
}

.edit-order-btn:active {
  transform: translateY(0);
  box-shadow: 0 2px 4px rgba(255, 165, 0, 0.2);
}

.cancel-order-btn-small {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-xs);
  padding: var(--md-spacing-sm) var(--md-spacing-md);
  border: 2px solid transparent;
  background: #C62828;
  color: white;
  border-radius: var(--md-radius-md);
  font-size: calc(var(--md-label-size) + 2px);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  line-height: 1.5;
  height: 38px;
  box-shadow: 0 2px 4px rgba(198, 40, 40, 0.2);
}

.cancel-order-btn-small svg {
  width: 16px;
  height: 16px;
}

.cancel-order-btn-small:hover {
  background: #B71C1C;
  transform: translateY(-1px);
  box-shadow: 0 4px 8px rgba(198, 40, 40, 0.3);
}

.cancel-order-btn-small:active {
  transform: translateY(0);
  box-shadow: 0 2px 4px rgba(198, 40, 40, 0.2);
}

.cancel-btn {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-xs);
  padding: var(--md-spacing-sm) var(--md-spacing-md);
  border: none;
  background: #FFEBEE;
  color: #C62828;
  border-radius: var(--md-radius-md);
  font-size: var(--md-label-size);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  line-height: 1.5;
  height: 36px;
}

.cancel-btn svg {
  width: 16px;
  height: 16px;
}

.cancel-btn:hover {
  background: #C62828;
  color: white;
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(198, 40, 40, 0.3);
}

.cancel-btn:active {
  transform: translateY(0);
}

.deadline-badge {
  padding: 0.25rem 0.75rem;
  border-radius: var(--md-radius-xl);
  font-size: calc(var(--md-label-size) + 2px);
  font-weight: 500;
  background: #F5F5F5;
  color: #757575;
  white-space: nowrap;
  line-height: 1.5;
  display: inline-flex;
  align-items: center;
  height: 38px;
}

.completed-badge {
  padding: 0.25rem 0.75rem;
  border-radius: var(--md-radius-xl);
  font-size: calc(var(--md-label-size) + 2px);
  font-weight: 500;
  background: #4CAF50;
  color: white;
  white-space: nowrap;
  line-height: 1.5;
  display: inline-flex;
  align-items: center;
  height: 38px;
}

.order-total {
  display: flex;
  align-items: baseline;
  gap: var(--md-spacing-xs);
}

.total-label {
  font-size: var(--md-body-size);
  font-weight: 400;
  color: var(--md-on-surface-variant);
}

.total-amount {
  font-size: 1.25rem;
  font-weight: 600;
  color: var(--md-primary);
}

.payment-badge {
  padding: 0.25rem 0.75rem;
  border-radius: var(--md-radius-xl);
  font-size: calc(var(--md-label-size) + 2px);
  font-weight: 500;
  line-height: 1.5;
  display: inline-flex;
  align-items: center;
  min-height: 38px;
}

.payment-badge.pending {
  background: #FFF3E0;
  color: #D27529;
}

.payment-badge.paid {
  background: #E8F5E9;
  color: #2E7D32;
}

.payment-badge.failed {
  background: #FFEBEE;
  color: #C62828;
}

.payment-badge.card-on-file {
  background: rgba(245, 155, 52, 0.12);
  color: #D27529;
}

.bound-card-mini {
  display: block;
  margin-top: 4px;
  font-size: 0.75rem;
  color: var(--md-on-surface-variant);
}

.pay-again-list-btn {
  margin-left: 8px;
  padding: 6px 10px;
  border: none;
  border-radius: 8px;
  background: var(--md-primary);
  color: #fff;
  font-size: 0.75rem;
  font-weight: 600;
}

.payment-badge.refunded {
  background: #F3E5F5;
  color: #7B1FA2;
}

/* Modal Styles */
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
  z-index: 1000;
  padding: var(--md-spacing-md);
  animation: fadeIn 0.2s ease-out;
}

@keyframes fadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

.modal-content {
  background: var(--md-surface);
  border-radius: var(--md-radius-lg);
  max-width: 600px;
  width: 100%;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  animation: slideUp 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--md-spacing-lg);
  border-bottom: 1px solid var(--md-outline-variant);
}

.modal-header h2 {
  font-size: var(--md-title-size);
  color: var(--md-on-surface);
  font-weight: 500;
  margin: 0;
}

.close-btn {
  width: 32px;
  height: 32px;
  border: none;
  background: transparent;
  color: var(--md-on-surface-variant);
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
  background: var(--md-surface-variant);
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: var(--md-spacing-lg);
}

.error-message {
  padding: var(--md-spacing-md);
  background: #FFEBEE;
  color: #C62828;
  border-radius: var(--md-radius-md);
  font-size: var(--md-label-size);
  margin-top: var(--md-spacing-md);
}

.modal-footer {
  display: flex;
  gap: var(--md-spacing-md);
  padding: var(--md-spacing-lg);
  border-top: 1px solid var(--md-outline-variant);
}


/* Cancel Modal Styles */
.cancel-modal {
  max-width: 450px;
}

.cancel-warning {
  display: flex;
  gap: var(--md-spacing-md);
  padding: var(--md-spacing-lg);
  background: #FFF3E0;
  border-radius: var(--md-radius-md);
  border-left: 4px solid #FF6F00;
}

.cancel-warning svg {
  width: 48px;
  height: 48px;
  color: #FF6F00;
  flex-shrink: 0;
}

.warning-content h3 {
  font-size: var(--md-title-size);
  color: var(--md-on-surface);
  margin-bottom: var(--md-spacing-sm);
  font-weight: 600;
}

.warning-content p {
  font-size: var(--md-body-size);
  color: var(--md-on-surface-variant);
  margin-bottom: var(--md-spacing-xs);
}

.warning-text {
  color: #D27529 !important;
  font-weight: 500;
}

.cancel-btn-secondary {
  flex: 1;
  padding: var(--md-spacing-md);
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid var(--md-outline);
  background: transparent;
  color: var(--md-on-surface);
}

.cancel-btn-secondary:hover {
  background: var(--md-surface-variant);
}

.confirm-cancel-btn {
  flex: 1;
  padding: var(--md-spacing-md);
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  border: none;
  background: #C62828;
  color: white;
}

.confirm-cancel-btn:hover:not(:disabled) {
  background: #B71C1C;
  box-shadow: 0 2px 8px rgba(198, 40, 40, 0.3);
}

.confirm-cancel-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* QR Code Styles */
.qr-code-section {
  margin: var(--md-spacing-md) 0;
  padding: var(--md-spacing-md);
  background: linear-gradient(135deg, #E8F5E9 0%, #C8E6C9 100%);
  border-radius: var(--md-radius-lg);
  border: 2px solid #4CAF50;
}

.pickup-button-container {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: var(--md-spacing-md) 0;
}

.pickup-qr-btn {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
  padding: var(--md-spacing-md) var(--md-spacing-lg);
  background: #4CAF50;
  color: white;
  border: none;
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 0 2px 8px rgba(76, 175, 80, 0.3);
}

.pickup-qr-btn svg {
  width: 24px;
  height: 24px;
}

.pickup-qr-btn:hover {
  background: #45a049;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(76, 175, 80, 0.4);
}

.pickup-qr-btn:active {
  transform: translateY(0);
}

.qr-code-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--md-spacing-sm);
}

.qr-code-title {
  font-size: var(--md-title-size);
  color: #2E7D32;
  font-weight: 600;
  margin: 0;
  text-align: center;
}

.qr-code-wrapper {
  background: white;
  padding: var(--md-spacing-md);
  border-radius: var(--md-radius-md);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.qr-code-canvas {
  display: block;
  max-width: 100%;
  height: auto;
}

.pickup-code-text {
  font-size: 1.5rem;
  font-weight: 700;
  color: #1B5E20;
  letter-spacing: 0.2em;
  font-family: 'Courier New', monospace;
  margin-top: var(--md-spacing-xs);
}

.emt-instruction-btn {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-xs);
  padding: var(--md-spacing-sm) var(--md-spacing-md);
  background: rgba(255, 255, 255, 0.9);
  color: #2E7D32;
  border: 1px solid #4CAF50;
  border-radius: var(--md-radius-md);
  font-size: var(--md-label-size);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  margin-top: var(--md-spacing-sm);
}

.emt-instruction-btn svg {
  width: 16px;
  height: 16px;
}

.emt-instruction-btn:hover {
  background: white;
  box-shadow: 0 2px 8px rgba(76, 175, 80, 0.2);
}

/* Completed-order meta: inline with card, neutral “system UI” look */
.order-meta-strip {
  margin-top: var(--md-spacing-sm);
  padding-top: var(--md-spacing-sm);
  border-top: 1px solid rgba(28, 27, 31, 0.08);
  display: flex;
  flex-direction: column;
  gap: 0;
}

.order-meta-logistics {
  min-width: 0;
}

.order-meta-one-line {
  display: flex;
  align-items: center;
  gap: 5px;
  min-width: 0;
}

.order-meta-title-icon {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
  color: var(--md-on-surface-variant);
}

.order-meta-one-line-text {
  min-width: 0;
  flex: 1;
  font-size: calc(0.75rem + 2px);
  font-weight: 500;
  line-height: 1.25;
  letter-spacing: 0.01em;
  color: var(--md-on-surface-variant);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.order-meta-points {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--md-spacing-sm);
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid rgba(28, 27, 31, 0.06);
  min-height: 30px;
}

.order-meta-points-left {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-width: 0;
}

.order-meta-points-icon {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
  color: var(--md-on-surface-variant);
}

.order-meta-points-label {
  font-size: calc(0.75rem + 2px);
  font-weight: 500;
  color: var(--md-on-surface-variant);
  letter-spacing: 0.01em;
}

.order-meta-points-pill {
  flex-shrink: 0;
  font-size: calc(0.75rem + 2px);
  font-weight: 700;
  color: var(--md-primary);
  font-variant-numeric: tabular-nums;
  padding: 2px 9px;
  border-radius: 999px;
  background: linear-gradient(
    145deg,
    rgba(245, 155, 52, 0.14) 0%,
    rgba(245, 155, 52, 0.07) 100%
  );
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.35);
}

/* EMT Modal Styles */
.emt-modal {
  max-width: 500px;
}

.emt-modal-body {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-lg);
}

.emt-instruction-text {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
  font-size: var(--md-body-size);
  color: var(--md-on-surface);
  line-height: 1.6;
}

.emt-instruction-text p {
  margin: 0;
}

.emt-bold-text {
  font-weight: 600;
  color: #D27529;
}

.emt-info-lines {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-md);
}

.emt-info-line {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
  padding: var(--md-spacing-md);
  background: var(--md-surface-variant);
  border-radius: var(--md-radius-md);
  flex-wrap: wrap;
}

.emt-info-label {
  font-size: var(--md-label-size);
  font-weight: 600;
  color: var(--md-on-surface-variant);
  min-width: 80px;
}

.emt-info-value {
  flex: 1;
  font-size: var(--md-body-size);
  color: var(--md-on-surface);
  word-break: break-all;
  min-width: 0;
}

.copy-btn {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-xs);
  padding: var(--md-spacing-xs) var(--md-spacing-sm);
  background: var(--md-primary);
  color: white;
  border: none;
  border-radius: var(--md-radius-sm);
  font-size: var(--md-label-size);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
}

.copy-btn svg {
  width: 14px;
  height: 14px;
}

.copy-btn:hover {
  opacity: 0.9;
  transform: translateY(-1px);
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

.copy-btn:active {
  transform: translateY(0);
}

.confirm-btn-secondary {
  width: 100%;
  padding: var(--md-spacing-md);
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  border: none;
  background: var(--md-primary);
  color: white;
}

.confirm-btn-secondary:hover {
  opacity: 0.9;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}

@media (max-width: 480px) {
  .modal-content {
    max-height: 95vh;
  }

  .order-actions {
    flex-wrap: wrap;
  }
  
  .cancel-modal,
  .emt-modal {
    max-width: 95vw;
  }

  .emt-info-line {
    flex-direction: column;
    align-items: flex-start;
  }

  .emt-info-label {
    min-width: auto;
  }

  .copy-btn {
    width: 100%;
    justify-content: center;
  }
}
</style>

