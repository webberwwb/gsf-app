<template>
  <Teleport to="body">
    <div v-if="show" class="modal-overlay" @click="requestClose">
      <div class="modal-content order-detail-modal" @click.stop>
      <div class="modal-header">
        <div class="header-content">
          <div class="header-icon">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </div>
          <div class="header-text">
            <h2>订单详情</h2>
            <p class="order-number">{{ order?.order_number }}</p>
          </div>
          <div v-if="order" class="header-status-badges">
            <span v-if="hasMissingFinalWeight" class="missing-weight-badge-header" title="有按重计价商品未填写有效实际重量">
              缺称重
            </span>
            <span class="payment-status-badge-header" :class="`payment-${order.payment_status}`">
              {{ getPaymentStatusText(order.payment_status) }}
            </span>
          </div>
          <button @click="requestClose" class="close-btn">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      </div>
      <div class="modal-body">
        <div v-if="order" class="order-detail-content">
          <div v-if="orderMoneyLocked" class="money-locked-banner" role="status">
            订单金额已锁定。商品、重量和调整不会改变已记录的价格，备注仍可保存。
          </div>
          <div v-if="hasMissingFinalWeight" class="final-weight-alert-banner" role="alert">
            <strong>有 {{ missingFinalWeightCount }} 条按重计价商品未填写有效实际重量（或总重量）。</strong>
            请先填写重量并点击底部「更新订单」保存，避免金额与客户预期不符。
          </div>
          <!-- Customer & Order Status Section -->
          <div class="order-info-section">
            <div class="section-header">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
              </svg>
              <h3>客户信息</h3>
            </div>
            <div class="info-row">
              <div class="info-item-user">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                </svg>
                <span class="value">{{ order.user?.nickname || order.user?.phone || 'N/A' }}</span>
                <a
                  v-if="order.user?.phone && order.user?.nickname && !order.pii_locked"
                  class="phone-badge"
                  :href="`tel:${order.user.phone}`"
                >{{ order.user.phone }}</a>
                <span v-if="order.user?.wechat && !order.pii_locked" class="wechat-badge">微信: {{ order.user.wechat }}</span>
                <button 
                  v-if="!isFulfillmentOnly && order.user && !order.user.is_admin" 
                  @click.stop="impersonateUser(order.user.id)" 
                  class="impersonate-btn-small"
                  title="代登录此用户">
                  <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 16px; height: 16px;">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                  </svg>
                  代登录
                </button>
              </div>
            </div>
          </div>

          <div v-if="originalOrders.length" class="order-view-tabs" role="tablist">
            <button
              type="button"
              class="order-view-tab"
              role="tab"
              :aria-selected="detailTab === 'current'"
              :class="{ active: detailTab === 'current' }"
              @click="detailTab = 'current'">
              当前订单（合并后）
            </button>
            <button
              type="button"
              class="order-view-tab"
              role="tab"
              :aria-selected="detailTab === 'original'"
              :class="{ active: detailTab === 'original' }"
              @click="detailTab = 'original'">
              原始订单
              <span
                v-if="originalDeliveryMismatch || originalPaymentMismatch || originalAddressMismatch"
                class="tab-dot"
                aria-hidden="true"></span>
            </button>
          </div>

          <div v-if="originalOrders.length && detailTab === 'original'" class="order-info-section original-orders-section">
            <div v-if="originalDeliveryMismatch || originalPaymentMismatch || originalAddressMismatch" class="original-mismatch" role="status">
              <p v-if="originalDeliveryMismatch">
                配送方式不一致。当前订单：{{ fulfillmentLabel(order.delivery_method, order.pickup_location) }}
              </p>
              <p v-if="originalAddressMismatch">
                配送地址不一致。当前订单：{{ currentAddressText }}
              </p>
              <p v-if="originalPaymentMismatch">
                付款方式不一致。当前订单：{{ paymentLabel(order.payment_method) }}
              </p>
            </div>
            <article v-for="src in originalOrders" :key="src.order_id" class="original-order-card">
              <div class="original-order-head">
                <strong class="original-order-number">{{ src.order_number }}</strong>
                <span v-if="src.order_id === order.id" class="original-kept">合并前的本单</span>
                <span v-else class="original-merged">已并入本单</span>
              </div>
              <div class="original-chips">
                <span class="original-chip" :class="{ 'original-chip--warn': originalPaymentMismatch }">
                  付款 {{ paymentLabel(src.payment_method) }}
                </span>
                <span class="original-chip" :class="{ 'original-chip--warn': originalDeliveryMismatch }">
                  {{ fulfillmentLabel(src.delivery_method, src.pickup_location) }}
                </span>
                <span v-if="src.delivery_method === 'delivery' && Number(src.shipping_fee)" class="original-chip">
                  运费 ${{ Number(src.shipping_fee).toFixed(2) }}
                </span>
              </div>
              <div
                v-if="src.delivery_method === 'delivery'"
                class="original-address"
                :class="{ 'original-address--warn': originalAddressMismatch }">
                <AddressDetails v-if="src.address" :address="src.address" compact />
                <span v-else class="original-missing">未填配送地址</span>
              </div>
              <div v-if="src.notes" class="original-notes">
                <span class="detail-label">备注</span>
                <p>{{ src.notes }}</p>
              </div>
              <ul v-if="src.items?.length" class="original-lines">
                <li v-for="(line, idx) in src.items" :key="idx">{{ formatAuditLine(line) }}</li>
              </ul>
            </article>
          </div>

          <div v-show="!originalOrders.length || detailTab === 'current'" class="current-order-pane">
          <!-- Order Status & Payment Section -->
          <div class="order-info-section">
            <div class="section-header">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
              </svg>
              <h3>订单状态与支付</h3>
            </div>
            <div class="info-row compact-row">
              <div class="info-item-order-status">
                <label class="order-status-label">
                  <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 16px; height: 16px;">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                  </svg>
                  订单状态:
                </label>
                <select v-model="localOrderStatus" class="order-status-select" @change="handleOrderStatusChange">
                  <option value="draft">未提交订单</option>
                  <option value="submitted">已提交订单</option>
                  <option value="confirmed">已确认订单</option>
                  <option value="preparing">正在配货</option>
                  <option value="packing_complete">配货完成</option>
                  <option value="ready_for_pickup">可以取货</option>
                  <option value="out_for_delivery">正在配送</option>
                  <option value="delivered">已送达</option>
                  <option value="completed">订单完成</option>
                  <option value="cancelled">已取消</option>
                </select>
              </div>
              <div class="info-item-payment-method">
                <label class="payment-method-label">
                  <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 16px; height: 16px;">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z" />
                  </svg>
                  支付方式:
                </label>
                <select v-model="localPaymentMethod" class="payment-method-select" @change="handlePaymentMethodChange" :disabled="isFulfillmentOnly">
                  <option value="">未选择</option>
                  <option value="cash">现金</option>
                  <option value="etransfer">电子转账</option>
                  <option value="card">信用卡</option>
                </select>
              </div>
            </div>
            <!-- Payment Action Buttons -->
            <div v-if="!isFulfillmentOnly" class="info-row payment-actions">
              <button 
                v-if="order && localPaymentMethod === 'etransfer' && order.payment_status === 'unpaid'"
                @click="handleMarkAsPaid" 
                class="mark-paid-btn">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 18px; height: 18px;">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                标记为已付款
              </button>
              <button 
                v-if="order && order.payment_status === 'paid'"
                @click="handleMarkAsUnpaid" 
                class="mark-unpaid-btn">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 18px; height: 18px;">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                标记为未付款
              </button>
            </div>
            <div v-if="!isFulfillmentOnly && showStripePanel" class="stripe-panel">
              <div class="stripe-panel-title">信用卡扣款</div>
              <div v-if="orderCardLabel" class="stripe-row">卡：{{ orderCardLabel }}</div>
              <div class="stripe-row">状态：{{ stripeStatusLabel }}</div>
              <div class="stripe-row">应付：${{ Number(order.amount_due || 0).toFixed(2) }}</div>
              <div v-if="order.stripe_amount_charged != null" class="stripe-row">
                已扣：${{ Number(order.stripe_amount_charged).toFixed(2) }}
              </div>
              <div v-if="order.payment_transaction_id" class="stripe-row stripe-id">
                交易：{{ order.payment_transaction_id }}
              </div>
              <div v-if="order.stripe_last_error" class="stripe-error">{{ order.stripe_last_error }}</div>
              <div class="stripe-actions">
                <button
                  v-if="order.payment_status !== 'paid' && hasCardOnFile"
                  type="button"
                  class="stripe-charge-btn"
                  :disabled="chargingStripe"
                  @click="chargeStripe"
                >
                  {{ chargingStripe ? '扣款中...' : stripeChargeButtonLabel }}
                </button>
                <button
                  v-if="order.payment_status !== 'paid'"
                  type="button"
                  class="stripe-link-btn"
                  :disabled="copyingPaymentLink"
                  @click="copyPaymentLink"
                >
                  {{ copyingPaymentLink ? '生成中...' : '复制付款链接' }}
                </button>
                <a
                  v-if="order.stripe_dashboard_url"
                  :href="order.stripe_dashboard_url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="stripe-dashboard-link"
                >
                  在 Stripe 中打开
                </a>
              </div>
              <p v-if="stripeActionError" class="stripe-error">{{ stripeActionError }}</p>
            </div>
          </div>

          <!-- Delivery & Shipping Section -->
          <div class="order-info-section">
            <div class="section-header">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z" />
              </svg>
              <h3>配送方式</h3>
            </div>
            <div class="info-row">
              <div class="delivery-method-selector">
                <label>
                  <input type="radio" v-model="localDeliveryMethod" value="pickup" name="delivery_method">
                  <span>自取</span>
                </label>
                <label>
                  <input type="radio" v-model="localDeliveryMethod" value="delivery" name="delivery_method">
                  <span>配送</span>
                </label>
              </div>
            </div>
            
            <!-- Pickup Location (Markham only) -->
            <div v-if="localDeliveryMethod === 'pickup'" class="info-row">
              <div class="pickup-location-info">
                <label class="field-label">取货点:</label>
                <span class="pickup-location-value">Markham</span>
              </div>
            </div>

            <div v-if="localDeliveryMethod === 'delivery'" class="info-row slot-row">
              <label class="field-label">配送时段:</label>
              <div class="delivery-method-selector delivery-slot-selector">
                <label v-for="slot in adminAvailableTimeSlots" :key="slot.id">
                  <input
                    type="radio"
                    :checked="localDeliveryTimeSlot === slot.id"
                    :value="slot.id"
                    name="delivery_time_slot"
                    @change="onDeliveryTimeSlotChange(slot.id)"
                  >
                  <span>{{ slot.label }}（{{ slot.subtitle }}）</span>
                </label>
              </div>
            </div>
            
            <!-- Delivery Address Selection -->
            <div v-if="localDeliveryMethod === 'delivery'" class="info-row address-info-row">
              <div class="address-management">
                <div class="address-header">
                  <label class="field-label">配送地址:</label>
                  <div class="address-actions">
                    <button @click="loadUserAddresses" class="refresh-addresses-btn" :disabled="loadingAddresses">
                      <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 16px; height: 16px;">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                      </svg>
                    </button>
                    <button @click="showAddAddressForm = true" class="add-address-btn">
                      <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 16px; height: 16px;">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M12 4v16m8-8H4" />
                      </svg>
                      添加地址
                    </button>
                  </div>
                </div>
                
                <div v-if="loadingAddresses" class="loading-addresses">
                  <AddressDetails v-if="order.address" :address="order.address" show-email />
                  <span v-else>加载地址中...</span>
                </div>
                <div v-else-if="userAddresses.length === 0 && !showAddAddressForm" class="no-addresses">
                  <AddressDetails v-if="order.address" :address="order.address" show-email />
                  <span v-else>用户暂无保存的地址，请添加新地址</span>
                </div>
                <div v-else class="addresses-list">
                  <div 
                    v-for="address in userAddresses" 
                    :key="address.id"
                    :class="['address-item', { 'selected': localAddressId === address.id }]"
                    @click="selectAddress(address.id)">
                    <div class="address-radio">
                      <input type="radio" :checked="localAddressId === address.id" readonly>
                    </div>
                    <div class="address-content">
                      <AddressDetails :address="address" show-email />
                    </div>
                  </div>
                </div>
                
                <!-- Add New Address Form -->
                <div v-if="showAddAddressForm" class="add-address-form">
                  <div class="form-header">
                    <h4>添加新地址</h4>
                    <button @click="cancelAddAddress" class="cancel-form-btn">×</button>
                  </div>
                  <div class="form-group">
                    <label>收货人姓名 *</label>
                    <input v-model="newAddress.recipient_name" type="text" placeholder="收货人姓名" class="form-input" required>
                  </div>
                  <div class="form-group">
                    <label>联系电话 *</label>
                    <input v-model="newAddress.phone" type="tel" placeholder="联系电话" class="form-input" required>
                  </div>
                  <div class="form-group">
                    <label>地址第一行 *</label>
                    <input
                      ref="adminAddressInput"
                      v-model="newAddress.address_line1"
                      type="text"
                      placeholder="开始输入地址，选择自动完成建议"
                      class="form-input"
                      autocomplete="off"
                      required
                    >
                  </div>
                  <div class="form-group">
                    <label>地址第二行</label>
                    <input v-model="newAddress.address_line2" type="text" placeholder="公寓、单元等" class="form-input">
                  </div>
                  <div class="form-row">
                    <div class="form-group">
                      <label>城市 *</label>
                      <input v-model="newAddress.city" type="text" placeholder="城市" class="form-input" required>
                    </div>
                    <div class="form-group">
                      <label>邮编 *</label>
                      <input v-model="newAddress.postal_code" type="text" placeholder="M1A 2B3" class="form-input" required>
                    </div>
                  </div>
                  <div class="form-group">
                    <label>配送说明</label>
                    <textarea v-model="newAddress.delivery_instructions" rows="2" placeholder="例如：请放在门口" class="form-input"></textarea>
                  </div>
                  <div class="form-actions">
                    <button @click="saveNewAddress" class="save-address-btn" :disabled="savingAddress || !isAddressValid">
                      {{ savingAddress ? '保存中...' : '保存地址' }}
                    </button>
                  </div>
                  <div v-if="addressError" class="address-error">{{ addressError }}</div>
                </div>
              </div>
            </div>
          </div>

          <div v-if="order && order.delivery_photo_url" class="order-info-section">
            <div class="section-header">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0118.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z" />
                <path stroke-linecap="round" stroke-linejoin="round" d="M15 13a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
              <h3>送达照片</h3>
            </div>
            <button type="button" class="delivery-photo-btn" @click="viewingPhoto = order.delivery_photo_url">
              <img :src="order.delivery_photo_url" alt="送达照片" />
              <span>点击查看大图</span>
            </button>
            <button
              type="button"
              class="delete-delivery-photo-btn"
              :disabled="deletingPhoto"
              @click="deleteDeliveryPhoto"
            >
              {{ deletingPhoto ? '删除中...' : '删除照片' }}
            </button>
          </div>

          <!-- Order Notes Section -->
          <div class="order-info-section">
            <div class="section-header">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <h3>订单备注</h3>
            </div>
            <div class="info-row">
              <div class="order-notes-field">
                <textarea
                  v-model="localOrderNotes"
                  class="order-notes-textarea"
                  placeholder="订单备注（可选）"
                  rows="3"
                ></textarea>
              </div>
            </div>
          </div>

          <div class="order-items-section">
            <div class="section-header">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
              </svg>
              <h3>商品列表</h3>
              <button @click="openAddProductModal" class="add-item-btn" :disabled="orderMoneyLocked">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 18px; height: 18px;">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M12 4v16m8-8H4" />
                </svg>
                添加商品
              </button>
            </div>
            <div class="items-list">
              <div
                v-for="(item, index) in editableItems"
                :key="item.tempId || item.id"
                class="order-item-row"
                :class="{
                  'order-item-row--missing-weight': rowMissingFinalWeight(item),
                  'order-item-row--declined': item.is_unavailable && item.accept_substitute === false,
                  'order-item-row--pending-sub': item.is_unavailable && item.accept_substitute == null
                }"
              >
                <div class="item-info">
                  <div class="item-name">
                    {{ item.display_name || item.product?.name || 'N/A' }}
                    <span v-if="itemStockLabel(item)" class="item-stock-label" :class="{ 'item-stock-label--out': !canIncreaseItem(item) }">
                      {{ itemStockLabel(item) }}
                    </span>
                    <span v-if="item.is_substituted" class="item-badge sub">替代品</span>
                    <span v-if="item.is_unavailable && item.accept_substitute === false" class="item-badge declined">缺货·不要备选</span>
                    <span v-else-if="item.is_unavailable && item.accept_substitute == null" class="item-badge pending">待确认备选</span>
                    <div v-if="item.product" class="product-info-icon" @click.stop title="查看价格详情">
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
                                <span v-if="isProductOnSale(productForRecalc(item.product))" class="product-price-original">{{ formatProductCompareAt(productForRecalc(item.product)) }}</span>
                                ${{ formatProductListPrice(productForRecalc(item.product)) }}
                              </span>
                            </div>
                            <div v-else-if="item.product.pricing_type === 'weight_range'" class="tooltip-section">
                              <div class="tooltip-label">价格区间:</div>
                              <div v-for="(range, idx) in item.product.pricing_data?.ranges" :key="idx" class="tooltip-range">
                                <span>{{ range.min }}{{ range.max ? ` - ${range.max}` : '+' }} {{ item.product.pricing_data?.unit || 'lb' }}:</span>
                                <span class="tooltip-price">
                                  <span v-if="rangeHasSale(productForRecalc(item.product), range)" class="product-price-original">${{ formatStatMoney(range.price) }}</span>
                                  ${{ formatStatMoney(rangePaid(productForRecalc(item.product), range)) }}/{{ item.product.pricing_data?.unit || 'lb' }}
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
                  <p v-if="linePriceNotice(item)" class="price-notice" :class="item.price_choice === 'applied_new' ? 'is-new' : 'is-locked'">
                    {{ linePriceNotice(item) }}
                    <span v-if="item.price_choice === 'locked_old' && item.catalog_total_price != null">现价 ${{ formatStatMoney(item.catalog_total_price) }}</span>
                  </p>
                  <div class="item-meta">
                    <div class="item-meta-left">
                      <div class="quantity-controls">
                        <button @click="decreaseQuantity(index)" class="qty-btn" :disabled="orderMoneyLocked || item.quantity <= 1">-</button>
                        <input
                          type="number"
                          v-model.number="item.quantity"
                          @input="onQuantityInput(index)"
                          min="1"
                          :max="maxQtyForProduct(item.product_id) || undefined"
                          class="quantity-input"
                          :disabled="orderMoneyLocked"
                        />
                        <button
                          @click="increaseQuantity(index)"
                          class="qty-btn"
                          :disabled="orderMoneyLocked || !canIncreaseItem(item)"
                        >+</button>
                      </div>
                      <ProductVariantPicker
                        v-if="productVariants(item).length"
                        :variants="productVariants(item)"
                        :product="item.product"
                        :model-value="item.variant_id"
                        :allow-none="true"
                        @update:model-value="(id) => setItemVariant(index, id)"
                      />
                      <div
                        v-if="productOffersCutting(item)"
                        class="substitute-chips"
                        role="group"
                        aria-label="切分服务"
                      >
                        <button
                          type="button"
                          class="pref-chip"
                          :class="{ 'pref-chip--on': !item.cutting }"
                          @click.stop="setItemCutting(index, false)"
                        >
                          不切分
                        </button>
                        <button
                          type="button"
                          class="pref-chip"
                          :class="{ 'pref-chip--on': !!item.cutting }"
                          @click.stop="setItemCutting(index, true)"
                        >
                          切分{{ cuttingFeeHint(item) }}
                        </button>
                      </div>
                      <div
                        v-if="productHasSubstitute(item)"
                        class="substitute-chips"
                        role="group"
                        aria-label="备选选择"
                      >
                        <button
                          type="button"
                          class="pref-chip"
                          :class="{ 'pref-chip--on': item.accept_substitute === true }"
                          :disabled="substitutePrefLoading === item.id"
                        @click.stop="setAcceptSubstitute(index, true)"
                      >
                        接受备选
                      </button>
                      <button
                        type="button"
                        class="pref-chip"
                        :class="{ 'pref-chip--on': item.accept_substitute === false }"
                        :disabled="substitutePrefLoading === item.id"
                        @click.stop="setAcceptSubstitute(index, false)"
                        >
                          不要备选
                        </button>
                      </div>
                    </div>
                    <span class="item-price">${{ displayItemPrice(item) }}</span>
                  </div>
                  <div v-if="item.product?.pricing_type === 'weight_range' || item.product?.pricing_type === 'unit_weight' || item.product?.pricing_type === 'bundled_weight'" class="weight-input-group">
                    <label>
                      <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" style="width: 16px; height: 16px;">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M3 6l3 1m0 0l-3 9a5.002 5.002 0 006.001 0M6 7l3 9M6 7l6-2m6 2l3-1m-3 1l-3 9a5.002 5.002 0 006.001 0M18 7l3 9m-3-9l-6-2m0-2v2m0 16V5m0 16H9m3 0h3" />
                      </svg>
                      <span v-if="item.product?.pricing_type === 'bundled_weight'">总重量</span>
                      <span v-else>实际重量</span>
                      ({{ item.product?.pricing_data?.unit === 'kg' ? 'lb' : 'lb' }})
                    </label>
                    <input 
                      type="number" 
                      step="0.001"
                      v-model.number="item.final_weight"
                      :disabled="orderMoneyLocked"
                      @input="onWeightInput(index)"
                      @blur="persistItemWeight(index)"
                      @keydown.enter.prevent="$event.target.blur()"
                      :placeholder="item.final_weight ? item.final_weight.toString() : '输入重量'"
                      class="weight-input" />
                    <span
                      class="weight-save-status"
                      :class="'weight-save-status--' + weightStatus(item)"
                    >{{ weightStatusText(item) }}</span>
                  </div>
                </div>
                <div class="item-side-actions">
                  <button
                    v-if="item.id && productHasSubstitute(item)"
                    type="button"
                    class="side-action-btn"
                    :class="{ 'side-action-btn--active': item.is_unavailable }"
                    @click="toggleItemUnavailable(item)"
                  >
                    {{ item.is_unavailable ? '恢复原商品' : '切换备选' }}
                  </button>
                  <button
                    v-if="item.id && isDeclinedUnavailableLine(item) && !item.cannot_fulfill"
                    type="button"
                    class="side-action-btn side-action-btn--danger"
                    @click="markCannotFulfill(item)"
                  >
                    无法供应
                  </button>
                  <button @click="removeItem(index)" class="remove-item-btn" title="删除商品">
                    <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                  </button>
                </div>
              </div>
            </div>
            <div class="items-list-breakdown">
              <div class="breakdown-row">
                <span class="breakdown-label">商品小计:</span>
                <span class="breakdown-value">${{ editableItemsSubtotalFormatted }}</span>
              </div>
              <div
                v-if="previewCredit > 0"
                class="breakdown-row"
              >
                <span class="breakdown-label">代金券:</span>
                <span class="breakdown-value breakdown-value--credit">-${{ previewCreditFormatted }}</span>
              </div>
              <div
                v-if="previewAdjustment !== 0 && !Number.isNaN(previewAdjustment)"
                class="breakdown-row"
              >
                <span class="breakdown-label">价格调整:</span>
                <span
                  :class="['breakdown-value', previewAdjustment >= 0 ? 'adjust-positive' : 'adjust-negative']"
                >
                  {{ previewAdjustment >= 0 ? '+' : '-' }}${{ previewAdjustmentAbsFormatted }}
                </span>
              </div>
              <div
                v-if="previewDeliveryMethod === 'delivery'"
                class="breakdown-row"
              >
                <span class="breakdown-label">配送费:</span>
                <span class="breakdown-value">{{ modalShippingFeeDisplay }}</span>
              </div>
              <div class="breakdown-row breakdown-row--due">
                <span class="breakdown-label">应付金额:</span>
                <span class="breakdown-value breakdown-value--due">${{ previewAmountDueFormatted }}</span>
              </div>
            </div>
          </div>
          
          <!-- Add Product Modal -->
          <div v-if="showAddProductModal" class="modal-overlay-inner" @click.stop>
            <div class="modal-content-inner" @click.stop>
              <div class="modal-header-inner">
                <h3>选择商品</h3>
                <button @click="showAddProductModal = false" class="close-btn-small">×</button>
              </div>
              <div class="modal-body-inner">
                <div v-if="loadingProducts" class="empty-products">加载中...</div>
                <div v-else-if="availableProducts.length === 0" class="empty-products">暂无可用商品</div>
                <div v-else class="products-list">
                  <div 
                    v-for="product in availableProducts" 
                    :key="product.id"
                    @click="canIncreaseProduct(product) && addProductToOrder(product)"
                    class="product-item"
                    :class="{ 'out-of-stock': !canIncreaseProduct(product) }">
                    <div class="product-name">{{ product.name }}</div>
                    <div class="product-info">
                      <div class="product-price">
                        <span v-if="isProductOnSale(productForRecalc(product))" class="product-price-original">{{ formatProductCompareAt(productForRecalc(product)) }}</span>
                        ${{ formatProductListPrice(productForRecalc(product)) }}
                      </div>
                      <div v-if="stockLabel(product.id)" class="product-stock-label">{{ stockLabel(product.id) }}</div>
                      <div v-if="!canIncreaseProduct(product)" class="out-of-stock-badge">缺货</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Pricing & Adjustments Section -->
          <div class="order-info-section pricing-section">
            <div class="section-header">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <h3>价格与调整</h3>
            </div>
            
            <div v-if="!isFulfillmentOnly" class="adjustment-section">
              <div class="adjustment-header">
                <span class="total-label">订单调整:</span>
                <div class="adjustment-input-wrapper">
                  <span class="adjustment-currency">$</span>
                  <input
                    type="number"
                    step="0.01"
                    v-model.number="localAdjustmentAmount"
                    class="adjustment-input-inline"
                    placeholder="0.00"
                    :disabled="orderMoneyLocked"
                  />
                </div>
              </div>
              <div class="adjustment-hint">
                <small class="field-hint">正数表示增加，负数表示扣除/折扣（如：会员折扣、损坏赔偿、额外费用等）</small>
              </div>
              <div v-if="localAdjustmentAmount !== 0 && !isNaN(localAdjustmentAmount)" class="adjustment-display-row">
                <span class="total-label">调整金额:</span>
                <span :class="['total-value', localAdjustmentAmount >= 0 ? 'positive' : 'negative']">
                  {{ localAdjustmentAmount >= 0 ? '+' : '' }}${{ formatStatMoney(localAdjustmentAmount) }}
                </span>
              </div>
              <div class="adjustment-notes-wrapper">
                <textarea
                  v-model="localAdjustmentNotes"
                  class="adjustment-textarea-inline"
                  placeholder="调整说明（可选）"
                  rows="2"
                ></textarea>
              </div>
              <div class="adjustments-actions">
                <button
                  @click="handleSaveAdjustments"
                  class="save-adjustments-btn"
                  :disabled="savingAdjustment || orderMoneyLocked"
                >
                  {{ savingAdjustment ? '保存中...' : '保存调整' }}
                </button>
              </div>
            </div>
            
            <!-- Final amount due (same as 商品列表 bottom line) -->
            <div class="total-row final-total-row">
              <span class="total-label">应付金额:</span>
              <span class="total-value-large">${{ previewAmountDueFormatted }}</span>
            </div>
          </div>

          <!-- Operation audit trail -->
          <div class="order-info-section audit-section">
            <div class="section-header audit-section-header">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <h3>操作日志</h3>
              <button type="button" class="audit-refresh-btn" :disabled="auditLoading" @click="loadAuditTrail">
                {{ auditLoading ? '加载中…' : '刷新' }}
              </button>
            </div>

            <div v-if="auditLoading && !auditTrail" class="audit-muted">加载操作日志…</div>
            <div v-else-if="auditError" class="error-message">{{ auditError }}</div>
            <template v-else-if="auditTrail">
              <div v-if="auditTrail.merged_into" class="audit-callout audit-callout--info">
                本单已合并至
                <strong>{{ auditTrail.merged_into.order_number }}</strong>
                <span v-if="auditTrail.merged_into.merged_at">（{{ formatAuditTime(auditTrail.merged_into.merged_at) }}）</span>
              </div>

              <div v-if="auditTrail.merged_from_orders?.length" class="audit-block">
                <div class="audit-block-title">合并来源</div>
                <p class="audit-muted">配送、付款、地址和备注见上方「原始订单」。</p>
              </div>

              <div v-if="auditTrail.events?.length" class="audit-block">
                <div class="audit-block-title">操作记录</div>
                <div v-for="ev in auditTrail.events" :key="ev.id" class="audit-event">
                  <div class="audit-event-head">
                    <span class="audit-event-type">{{ formatAuditEventType(ev.event_type) }}</span>
                    <span class="audit-event-time">{{ formatAuditTime(ev.created_at) }}</span>
                  </div>
                  <div v-if="ev.event_type === 'merge' && ev.payload?.line_copies?.length" class="audit-event-body">
                    <div v-for="(copy, cidx) in ev.payload.line_copies" :key="cidx" class="audit-merge-line">
                      <span class="audit-merge-from">{{ copy.source_order_number }}</span>
                      → 行 #{{ copy.new_item_id }}
                      <span class="audit-merge-detail">{{ formatAuditLine(copy.source_snapshot) }}</span>
                    </div>
                  </div>
                  <div v-else-if="ev.payload?.items_before || ev.payload?.items_after" class="audit-event-body">
                    <div v-if="ev.payload.items_before?.length" class="audit-diff-block">
                      <span class="audit-diff-label">改前</span>
                      <span v-for="(line, bidx) in ev.payload.items_before" :key="'b' + bidx" class="audit-diff-line">
                        {{ formatAuditLine(line) }}
                      </span>
                    </div>
                    <div v-if="ev.payload.items_after?.length" class="audit-diff-block">
                      <span class="audit-diff-label">改后</span>
                      <span v-for="(line, aidx) in ev.payload.items_after" :key="'a' + aidx" class="audit-diff-line">
                        {{ formatAuditLine(line) }}
                      </span>
                    </div>
                  </div>
                </div>
              </div>

              <div v-if="auditTrail.archived_items?.length" class="audit-block">
                <div class="audit-block-title">本单已归档商品行（{{ auditTrail.archived_items.length }}）</div>
                <ul class="audit-line-list">
                  <li v-for="(line, idx) in auditTrail.archived_items" :key="idx">
                    {{ formatAuditLine(line) }}
                    <span v-if="line.deleted_at" class="audit-source-meta">{{ formatAuditTime(line.deleted_at) }}</span>
                  </li>
                </ul>
              </div>

              <div
                v-if="!auditTrail.events?.length && !auditTrail.merged_from_orders?.length && !auditTrail.merged_into && !auditTrail.archived_items?.length"
                class="audit-muted"
              >
                暂无操作记录（新合并/改单后会自动记录）
              </div>
            </template>
          </div>

          </div>
        </div>
      </div>
      <div v-show="!originalOrders.length || detailTab === 'current'" class="modal-footer">
        <div v-if="updateError" class="error-message footer-update-error">{{ updateError }}</div>
        <div class="footer-actions">
          <button 
            v-if="order && order.status !== 'completed'"
            @click="$emit('mark-complete', order)" 
            class="complete-order-btn"
            :disabled="updatingOrder || markingComplete">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" aria-hidden="true">
              <path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span class="btn-label-full">{{ markingComplete ? '处理中...' : '标记订单完成' }}</span>
            <span class="btn-label-short">{{ markingComplete ? '处理中' : '完成' }}</span>
          </button>
          <button 
            @click="handleUpdateOrder" 
            class="update-order-btn"
            :disabled="updatingOrder || markingComplete">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" aria-hidden="true">
              <path stroke-linecap="round" stroke-linejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            <span>{{ updatingOrder ? '更新中...' : (orderMoneyLocked ? '保存备注' : '更新订单') }}</span>
          </button>
        </div>
      </div>
    </div>
    </div>
    <ImageLightbox :src="viewingPhoto" @close="viewingPhoto = ''" />
  </Teleport>
</template>

<script>
import apiClient from '../api/client'
import { putOrderWeights } from '../utils/orderUpdateRequest'
import { useModal } from '../composables/useModal'
import {
  editableRowMissingFinalWeight as rowNeedsFinalWeight
} from '../utils/orderWeightValidation'
import {
  estimateAdminLinePrice,
  resolveOrderLineTotal,
  isDeclinedSubstituteLine,
  applyInfluencerDiscountToProduct,
  applySnapshotToProduct,
  linePriceNotice
} from '../utils/orderItemPricing'
import { previewOrderTotals, formatOrderMoney2 } from '../utils/orderPricing'
import {
  formatProductCompareAt,
  formatProductListPrice,
  isProductOnSale,
  weightRangePaidPrice
} from '../utils/productPriceDisplay'
import { fetchShippingConfig } from '../utils/shipping'
import { useAddressAutocomplete } from '../composables/useAddressAutocomplete'
import ProductVariantPicker from './ProductVariantPicker.vue'
import ImageLightbox from './ImageLightbox.vue'
import AddressDetails from './AddressDetails.vue'
import { isFulfillmentOnly } from '../utils/auth'
import {
  allDeliveryTimeSlots,
  DEFAULT_DELIVERY_TIME_SLOT,
  DELIVERY_TIME_SLOT,
  supportsAfternoonDelivery
} from '@shared/order-pricing/deliveryTimeSlots.js'

export default {
  name: 'OrderDetailModal',
  components: { ProductVariantPicker, ImageLightbox, AddressDetails },
  setup() {
    const { confirm, success, error, warning } = useModal()
    return { confirm, success, error, warning }
  },
  props: {
    show: {
      type: Boolean,
      default: false
    },
    order: {
      type: Object,
      default: null
    },
    availableProducts: {
      type: Array,
      default: () => []
    },
    updatingOrder: {
      type: Boolean,
      default: false
    },
    markingComplete: {
      type: Boolean,
      default: false
    },
    updateError: {
      type: String,
      default: null
    }
  },
  emits: ['close', 'update', 'mark-paid', 'mark-unpaid', 'mark-complete', 'status-change', 'payment-method-change', 'order-updated', 'weight-saved', 'update-error', 'products-loaded'],
  data() {
    return {
      localOrderStatus: '',
      localPaymentMethod: '',
      chargingStripe: false,
      copyingPaymentLink: false,
      stripeActionError: null,
      localDeliveryMethod: '',
      localPickupLocation: '',
      localAddressId: null,
      localDeliveryTimeSlot: DEFAULT_DELIVERY_TIME_SLOT,
      localOrderNotes: '',
      userAddresses: [],
      loadingAddresses: false,
      showAddAddressForm: false,
      savingAddress: false,
      addressError: null,
      newAddress: {
        recipient_name: '',
        phone: '',
        address_line1: '',
        address_line2: '',
        city: '',
        postal_code: '',
        delivery_instructions: '',
        latitude: null,
        longitude: null,
        place_id: null
      },
      addressAutocomplete: null,
      editableItems: [],
      cachedBuyerPricing: null,
      showAddProductModal: false,
      tempIdCounter: 0,
      substitutePrefLoading: null,
      isSyncingOrderPatch: false,
      isInitializingOrder: false,
      lastOrderId: null, // Track last initialized order ID to prevent duplicate initialization
      loadingProducts: false, // Track if products are being loaded
      // Order adjustments
      localAdjustmentAmount: 0,
      localAdjustmentNotes: '',
      savingAdjustment: false,
      formBaseline: null,
      shippingConfig: null,
      detailTab: 'current',
      auditTrail: null,
      auditLoading: false,
      auditError: null,
      shippingConfigReady: false,
      viewingPhoto: '',
      deletingPhoto: false,
      weightSaveState: {},
      savedWeights: {}
    }
  },
  computed: {
    isFulfillmentOnly() {
      return isFulfillmentOnly()
    },
    orderMoneyLocked() {
      const order = this.order
      if (!order) return false
      return order.status === 'completed' || order.status === 'cancelled' || order.payment_status === 'paid'
    },
    previewDeliveryMethod() {
      return this.localDeliveryMethod || this.order?.delivery_method || 'pickup'
    },
    adminAvailableTimeSlots() {
      // Admin has no FSA limit — always both slots
      return allDeliveryTimeSlots()
    },
    originalOrders() {
      return this.auditTrail?.original_orders || []
    },
    originalDeliveryMismatch() {
      return this.fulfillmentValues('delivery_method').size > 1
    },
    originalPaymentMismatch() {
      return this.fulfillmentValues('payment_method').size > 1
    },
    originalAddressMismatch() {
      const keys = new Set()
      const add = (method, addressId, address) => {
        if (method !== 'delivery') return
        const key = addressId || this.addressFingerprint(address)
        if (key) keys.add(String(key))
      }
      this.originalOrders.forEach((row) => add(row.delivery_method, row.address_id, row.address))
      if (this.order) add(this.order.delivery_method, this.order.address_id, this.order.address)
      return keys.size > 1
    },
    currentAddressText() {
      if (this.order?.delivery_method !== 'delivery') return '自取，无配送地址'
      return this.formatShortAddress(this.order.address) || '未填地址'
    },
    previewAddress() {
      if (this.localAddressId) {
        return this.userAddresses.find((addr) => addr.id === this.localAddressId) || this.order?.address || null
      }
      return this.order?.address || null
    },
    isAddressValid() {
      return this.newAddress.recipient_name?.trim() && 
             this.newAddress.phone?.trim() && 
             this.newAddress.address_line1?.trim() && 
             this.newAddress.city?.trim() && 
             this.newAddress.postal_code?.trim()
    },
    hasCardOnFile() {
      return Boolean(
        this.order?.has_card_on_file
        || this.order?.stripe_payment_method_id
        || this.order?.stripe_card_last4
      )
    },
    showStripePanel() {
      if (!this.order || this.order.status === 'cancelled') return false
      const hasChargeRecord = Boolean(
        this.order.stripe_charge_status
        || this.order.payment_transaction_id
        || this.order.stripe_last_error
        || this.order.stripe_amount_charged != null
      )
      if (!this.hasCardOnFile) return hasChargeRecord
      if (this.order.payment_status !== 'paid') return true
      return this.order.payment_method === 'card'
        || this.localPaymentMethod === 'card'
        || hasChargeRecord
    },
    stripeChargeButtonLabel() {
      const method = this.localPaymentMethod || this.order?.payment_method
      if (method === 'cash') return '未能收取现金，从绑卡扣款'
      return '收取信用卡'
    },
    orderCardLabel() {
      const brand = this.order?.stripe_card_brand
      const last4 = this.order?.stripe_card_last4
      if (!last4) return ''
      const name = brand ? brand.charAt(0).toUpperCase() + brand.slice(1) : '卡'
      return `${name} •••• ${last4}`
    },
    stripeStatusLabel() {
      if (this.order?.payment_status === 'paid' && this.order?.payment_method === 'card') {
        return '已付款'
      }
      if (this.order?.stripe_charge_status === 'failed') return '扣款失败'
      if (this.order?.stripe_charge_status === 'succeeded') return '扣款成功'
      if (this.order?.has_card_on_file || this.order?.stripe_card_last4) return '已绑卡，待扣款'
      return '未绑卡'
    },
    editableItemsSubtotal() {
      return this.editableItems.reduce((sum, i) => sum + resolveOrderLineTotal(i), 0)
    },
    editableItemsSubtotalFormatted() {
      return formatOrderMoney2(this.editableItemsSubtotal)
    },
    previewTotals() {
      return previewOrderTotals({
        items: this.editableItems,
        deliveryMethod: this.previewDeliveryMethod,
        shippingFee: this.order?.shipping_fee,
        adjustment: this.previewAdjustment,
        storeCredit: this.previewCredit,
        shippingConfig: this.shippingConfigReady ? this.shippingConfig : undefined,
        address: this.previewAddress
      })
    },
    previewShipping() {
      return this.previewTotals.shipping
    },
    modalShippingFeeDisplay() {
      const n = this.previewShipping
      if (!Number.isFinite(n) || n <= 0) return '免运费'
      return `$${formatOrderMoney2(n)}`
    },
    previewCredit() {
      return parseFloat(this.order?.store_credit_applied || 0) || 0
    },
    previewCreditFormatted() {
      return formatOrderMoney2(this.previewCredit)
    },
    previewAdjustment() {
      const a = parseFloat(this.localAdjustmentAmount)
      return Number.isFinite(a) ? a : 0
    },
    previewAdjustmentAbsFormatted() {
      return formatOrderMoney2(Math.abs(this.previewAdjustment))
    },
    previewAmountDue() {
      return this.previewTotals.amountDue
    },
    previewAmountDueFormatted() {
      return formatOrderMoney2(this.previewAmountDue)
    },
    hasMissingFinalWeight() {
      return this.editableItems.some((row) => rowNeedsFinalWeight(row))
    },
    missingFinalWeightCount() {
      return this.editableItems.filter((row) => rowNeedsFinalWeight(row)).length
    },
    hasUnsavedChanges() {
      if (!this.show || this.formBaseline === null) return false
      return this.serializeFormState() !== this.formBaseline
    }
  },
  watch: {
    showAddAddressForm(show) {
      if (show) {
        this.$nextTick(() => this.initAddressAutocomplete())
      } else {
        this.destroyAddressAutocomplete()
      }
    },
    show(newVal) {
      if (newVal && this.order) {
        this.ensureShippingConfig()
        this.initializeOrder()
      } else if (!newVal) {
        this.resetModal()
      }
    },
    // Watch order.id instead of deep watching the entire object for better performance
    'order.id'(newId, oldId) {
      // Only reinitialize if order actually changed and modal is visible
      if (newId && newId !== oldId && this.show) {
        this.initializeOrder()
      }
    },
    // Watch for order.items changes - this handles updates to the same order
    // This is a backup - the parent should explicitly call updateOrderData
    'order.items': {
      handler(newItems, oldItems) {
        // If modal is open and this is the same order (ID matches lastOrderId)
        if (
          this.isSyncingOrderPatch ||
          !this.show ||
          !this.order ||
          this.order.id !== this.lastOrderId ||
          this.isInitializingOrder
        ) {
          return
        }
        if (newItems && Array.isArray(newItems)) {
          this.$nextTick(() => {
            if (!this.isInitializingOrder && !this.isSyncingOrderPatch) {
              this.updateOrderData(this.order)
            }
          })
        }
      },
      deep: true,
      immediate: false
    },
    localPaymentMethod(newVal, oldVal) {
      // Auto-mark as paid when cash is selected and order is unpaid
      // Don't trigger for cancelled orders or during initialization
      if (!this.isInitializingOrder && 
          newVal === 'cash' && 
          oldVal !== 'cash' && 
          this.order && 
          this.order.payment_status === 'unpaid' &&
          this.order.status !== 'cancelled') {
        this.$emit('payment-method-change', 'cash')
      }
    },
    'order.buyer_pricing': {
      handler(pricing) {
        if (pricing) this.cachedBuyerPricing = pricing
      },
      immediate: true
    },
    availableProducts: {
      handler() {
        if (!this.show || !this.editableItems.length || this.isInitializingOrder) return
        this.hydrateItemProductsFromDeal()
      }
    },
    localDeliveryMethod(newVal, oldVal) {
      if (this.isInitializingOrder) return
      
      if (newVal === 'delivery' && oldVal !== 'delivery') {
        this.localPaymentMethod = this.order?.has_card_on_file ? 'card' : 'etransfer'
        if (this.order?.user_id && this.userAddresses.length === 0) {
          this.loadUserAddresses()
        }
      }
      
      // When switching to pickup, clear address selection
      if (newVal === 'pickup') {
        this.localAddressId = null
      }
    }
  },
  mounted() {
    this._onBeforeUnload = (e) => {
      if (this.show && this.hasUnsavedChanges) {
        e.preventDefault()
        e.returnValue = ''
      }
    }
    window.addEventListener('beforeunload', this._onBeforeUnload)
  },
  beforeUnmount() {
    if (this._onBeforeUnload) {
      window.removeEventListener('beforeunload', this._onBeforeUnload)
    }
  },
  methods: {
    async ensureShippingConfig() {
      if (this.shippingConfigReady) return
      try {
        this.shippingConfig = await fetchShippingConfig()
      } catch {
        this.shippingConfig = null
      } finally {
        this.shippingConfigReady = true
      }
    },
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
    displayItemPrice(item) {
      return formatOrderMoney2(resolveOrderLineTotal(item))
    },
    buyerRate(productId) {
      const rates = this.order?.buyer_pricing?.rates || this.cachedBuyerPricing?.rates
      if (!rates || productId == null) return null
      return rates[productId] || rates[String(productId)] || null
    },
    productForRecalc(product) {
      if (!product) return product
      return applyInfluencerDiscountToProduct(product, this.buyerRate(product.id))
    },
    pricingProductForItem(item) {
      if (item?.pricing_snapshot) {
        return applySnapshotToProduct(item.product || {}, item)
      }
      return this.productForRecalc(item?.product)
    },
    linePriceNotice,
    hydrateItemProductsFromDeal() {
      const items = this.editableItems || []
      if (!items.length) return false
      let changed = false
      for (const item of items) {
        const dealProduct = this.dealProductById(item.product_id)
        if (!dealProduct) {
          const priced = this.productForRecalc(item.product)
          if (priced !== item.product) {
            item.product = priced
            changed = true
          }
          continue
        }
        const next = this.productForRecalc({
          ...(item.product || {}),
          ...dealProduct,
          is_discount: !!dealProduct.is_discount,
          influencer_discount: false,
          pricing_data: dealProduct.pricing_data || item.product?.pricing_data
        })
        if (
          item.product?.is_discount !== next.is_discount ||
          item.product?.influencer_discount !== next.influencer_discount ||
          item.product?.price !== next.price ||
          item.product?.sale_price !== next.sale_price
        ) {
          changed = true
        }
        item.product = next
      }
      return changed
    },
    rowMissingFinalWeight(row) {
      return rowNeedsFinalWeight(row)
    },
    snapshotWeight(w) {
      if (w === null || w === undefined || w === '') return null
      const n = parseFloat(w)
      if (!Number.isFinite(n)) return '__nan__'
      return Math.round(n * 1e6) / 1e6
    },
    snapshotMoney(v) {
      const n = parseFloat(v)
      if (!Number.isFinite(n)) return 0
      return Math.round(n * 100) / 100
    },
    serializeFormState() {
      const items = this.editableItems.map((i) => ({
        id: i.id ?? null,
        tempId: typeof i.tempId === 'string' || typeof i.tempId === 'number' ? i.tempId : null,
        product_id: i.product_id,
        quantity: Math.max(1, parseInt(i.quantity, 10) || 1),
        final_weight: this.snapshotWeight(i.final_weight)
      }))
      return JSON.stringify({
        st: this.localOrderStatus || '',
        pm: this.localPaymentMethod || '',
        dm: this.localDeliveryMethod || '',
        pl: this.localPickupLocation || '',
        aid: this.localAddressId,
        notes: String(this.localOrderNotes ?? ''),
        adj: this.snapshotMoney(this.localAdjustmentAmount),
        adjN: String(this.localAdjustmentNotes ?? ''),
        items
      })
    },
    captureBaseline() {
      if (!this.show || !this.order) {
        this.formBaseline = null
        return
      }
      this.formBaseline = this.serializeFormState()
    },
    async requestClose() {
      if (this.hasUnsavedChanges) {
        const ok = await this.confirm(
          '您有未保存的修改（商品、称重、配送、备注等）。确定关闭吗？未保存的修改将丢失。',
          { type: 'warning', title: '未保存的修改' }
        )
        if (!ok) return
      }
      this.$emit('close')
    },
    initializeOrder() {
      if (!this.order || !this.show) {
        return
      }
      
      // Prevent duplicate initialization for the same order
      if (this.order.id === this.lastOrderId && this.editableItems.length > 0) {
        return
      }
      
      if (this.order.id !== this.lastOrderId) {
        this.detailTab = 'current'
      }
      // Set lastOrderId even if items aren't available yet (so watcher can detect updates)
      this.lastOrderId = this.order.id
      
      // Don't initialize if order doesn't have items yet (incomplete data)
      if (!this.order.items || !Array.isArray(this.order.items)) {
        // Wait for complete data - this will be handled by the order.items watcher
        this.isInitializingOrder = false
        return
      }
      
      this.isInitializingOrder = true
      
      // Initialize editable items
      this.editableItems = []
      if (this.order.items && Array.isArray(this.order.items)) {
        this.order.items.forEach(item => {
          // Check if product is weight-based
          const isWeightBased = item.product?.pricing_type === 'weight_range' || 
                               item.product?.pricing_type === 'unit_weight' || 
                               item.product?.pricing_type === 'bundled_weight'
          
          // For weight-based products with quantity > 1, split into separate items
          if (isWeightBased && item.quantity > 1) {
            // Create separate items for each unit
            for (let i = 0; i < item.quantity; i++) {
              if (i === 0) {
                // First item: keep original ID for update
                this.editableItems.push({
                  ...item,
                  tempId: item.id,
                  quantity: 1,
                  final_weight: item.final_weight ? parseFloat(item.final_weight) : null
                })
              } else {
                // Subsequent items: create new items (no ID, will be created on save)
                this.editableItems.push({
                  ...item,
                  id: undefined, // Remove ID so it's treated as new
                  tempId: `temp_${++this.tempIdCounter}`,
                  quantity: 1,
                  final_weight: null // Each needs its own weight
                })
              }
            }
          } else {
            // For non-weight-based or single quantity items, add as-is
            this.editableItems.push({
              ...item,
              tempId: item.id,
              final_weight: item.final_weight ? parseFloat(item.final_weight) : null
            })
          }
        })
      }
      
      // Initialize order status
      this.localOrderStatus = this.order.status || 'submitted'
      
      // Initialize payment method (watcher will check isInitializingOrder flag)
      this.localPaymentMethod = this.order.payment_method || ''
      
      // Initialize delivery method and location
      this.localDeliveryMethod = this.order.delivery_method || 'pickup'
      // Always set to markham for pickup orders
      this.localPickupLocation = this.order.delivery_method === 'pickup' ? 'markham' : ''
      this.localAddressId = this.order.address_id || null
      this.localDeliveryTimeSlot = this.order.delivery_time_slot || DEFAULT_DELIVERY_TIME_SLOT
      
      // Initialize order notes
      this.localOrderNotes = this.order.notes || ''
      
      // Load user addresses if delivery method is delivery
      if (this.localDeliveryMethod === 'delivery' && this.order.user_id) {
        this.loadUserAddresses()
      }
      
      // Initialize adjustments
      this.localAdjustmentAmount = parseFloat(this.order.adjustment_amount || 0) || 0
      this.localAdjustmentNotes = this.order.adjustment_notes || ''
      
      // lastOrderId was already set above
      
      // Reset initialization flag after watcher has had chance to see it
      // Use nextTick to ensure watcher checks complete before we clear the flag
      this.$nextTick(() => {
        this.isInitializingOrder = false
        this.hydrateItemProductsFromDeal()
        this.rememberSavedWeights()
        this.captureBaseline()
        this.loadAuditTrail()
      })
      this.ensureDealProducts()
    },
    recalculateAllItemPrices() {
      this.editableItems.forEach((_, index) => this.recalculateItemPrice(index))
    },
    resetModal() {
      this.localOrderStatus = ''
      this.localPaymentMethod = ''
      this.localDeliveryMethod = ''
      this.localPickupLocation = ''
      this.localAddressId = null
      this.localOrderNotes = ''
      this.userAddresses = []
      this.loadingAddresses = false
      this.showAddAddressForm = false
      this.savingAddress = false
      this.addressError = null
      this.newAddress = {
        recipient_name: '',
        phone: '',
        address_line1: '',
        address_line2: '',
        city: '',
        postal_code: '',
        delivery_instructions: '',
        latitude: null,
        longitude: null,
        place_id: null
      }
      this.weightSaveState = {}
      this.savedWeights = {}
      this.editableItems = []
      this.cachedBuyerPricing = null
      this.showAddProductModal = false
      this.tempIdCounter = 0
      this.isInitializingOrder = false
      this.lastOrderId = null
      this.loadingProducts = false
      // Reset adjustments
      this.localAdjustmentAmount = 0
      this.localAdjustmentNotes = ''
      this.savingAdjustment = false
      this.formBaseline = null
      this.detailTab = 'current'
      this.auditTrail = null
      this.auditLoading = false
      this.auditError = null
    },
    async loadAuditTrail() {
      if (!this.order?.id) return
      this.auditLoading = true
      this.auditError = null
      try {
        const res = await apiClient.get(`/admin/orders/${this.order.id}/audit-trail`)
        this.auditTrail = res.data
      } catch (err) {
        this.auditTrail = null
        this.auditError = err.response?.data?.error || err.response?.data?.message || '加载操作日志失败'
      } finally {
        this.auditLoading = false
      }
    },
    fulfillmentValues(field) {
      const values = new Set(this.originalOrders.map((row) => row[field] || ''))
      if (this.order) values.add(this.order[field] || '')
      values.delete('')
      return values
    },
    paymentLabel(method) {
      const map = { cash: '现金', etransfer: '电子转账', card: '信用卡' }
      return map[method] || method || '未选'
    },
    addressFingerprint(address) {
      if (!address) return ''
      return [address.address_line1, address.address_line2, address.city, address.postal_code]
        .filter(Boolean)
        .join('|')
    },
    formatShortAddress(address) {
      if (!address) return ''
      return [address.address_line1, address.address_line2, address.city, address.postal_code]
        .filter(Boolean)
        .join(', ')
    },
    fulfillmentLabel(method, pickupLocation) {
      if (method === 'delivery') return '配送'
      if (method === 'pickup') {
        const place = pickupLocation === 'markham' ? 'Markham' : (pickupLocation || '')
        return place ? `自取 · ${place}` : '自取'
      }
      return method || '未选'
    },
    formatAuditEventType(type) {
      const map = {
        merge: '合并订单',
        admin_create: '后台代客下单',
        admin_items_replace: '后台修改商品',
        customer_items_replace: '顾客修改商品'
      }
      return map[type] || type
    },
    formatAuditTime(iso) {
      if (!iso) return ''
      try {
        const d = new Date(iso)
        return d.toLocaleString('zh-CN', { hour12: false })
      } catch {
        return iso
      }
    },
    formatAuditLine(line) {
      if (!line) return ''
      const name = line.product_name || `商品#${line.product_id}`
      const variant = line.variant_name ? ` · ${line.variant_name}` : ''
      const sub = this.formatAuditSubstitute(line)
      const qty = line.quantity != null ? ` ×${line.quantity}` : ''
      const price = line.total_price != null ? ` $${Number(line.total_price).toFixed(2)}` : ''
      return `${name}${variant}${qty}${sub}${price}`
    },
    formatAuditSubstitute(line) {
      if (line.is_unavailable && line.accept_substitute === true) return ' · 备选'
      if (line.is_unavailable && line.accept_substitute === false) return ' · 不要备选'
      if (line.is_unavailable && line.accept_substitute == null) return ' · 待确认备选'
      if (line.accept_substitute === true) return ' · 接受备选'
      if (line.accept_substitute === false) return ' · 不要备选'
      return ''
    },
    updateOrderData(updatedOrder) {
      // Update local state from updated order without full reinitialization
      // This is called when the same order is updated (ID stays the same)
      if (!updatedOrder) {
        return
      }
      
      // Don't update if we're currently initializing
      if (this.isInitializingOrder) {
        return
      }
      
      // Ensure we have items - if not, wait for complete data
      if (!updatedOrder.items || !Array.isArray(updatedOrder.items)) {
        console.warn('Order update received without items, waiting for complete data')
        return
      }
      
      // Update editable items from order items
      this.editableItems = []
      updatedOrder.items.forEach(item => {
        // Check if product is weight-based
        const isWeightBased = item.product?.pricing_type === 'weight_range' || 
                             item.product?.pricing_type === 'unit_weight' || 
                             item.product?.pricing_type === 'bundled_weight'
        
        // For weight-based products with quantity > 1, split into separate items
        if (isWeightBased && item.quantity > 1) {
          // Create separate items for each unit
          for (let i = 0; i < item.quantity; i++) {
            if (i === 0) {
              // First item: keep original ID for update
              this.editableItems.push({
                ...item,
                tempId: item.id,
                quantity: 1,
                final_weight: item.final_weight ? parseFloat(item.final_weight) : null
              })
            } else {
              // Subsequent items: create new items (no ID, will be created on save)
              this.editableItems.push({
                ...item,
                id: undefined, // Remove ID so it's treated as new
                tempId: `temp_${++this.tempIdCounter}`,
                quantity: 1,
                final_weight: null // Each needs its own weight
              })
            }
          }
        } else {
          // For non-weight-based or single quantity items, add as-is
          this.editableItems.push({
            ...item,
            tempId: item.id,
            final_weight: item.final_weight ? parseFloat(item.final_weight) : null
          })
        }
      })
      
      // Update order status and payment method (preserve current values if not provided)
      if (updatedOrder.status !== undefined) {
        this.localOrderStatus = updatedOrder.status
      }
      if (updatedOrder.payment_method !== undefined) {
        this.localPaymentMethod = updatedOrder.payment_method || ''
      }
      
      // Update adjustments
      if (updatedOrder.adjustment_amount !== undefined) {
        this.localAdjustmentAmount = parseFloat(updatedOrder.adjustment_amount || 0) || 0
      }
      if (updatedOrder.adjustment_notes !== undefined) {
        this.localAdjustmentNotes = updatedOrder.adjustment_notes || ''
      }
      
      // Update order notes
      if (updatedOrder.notes !== undefined) {
        this.localOrderNotes = updatedOrder.notes || ''
      }
      
      if (updatedOrder.id) {
        this.lastOrderId = updatedOrder.id
      }

      this.$nextTick(() => {
        if (!this.isInitializingOrder) {
          this.hydrateItemProductsFromDeal()
          this.rememberSavedWeights()
          this.captureBaseline()
          this.loadAuditTrail()
        }
      })
    },
    async openAddProductModal() {
      // If products are already loaded, just show the modal
      if (this.availableProducts && this.availableProducts.length > 0) {
        this.showAddProductModal = true
        return
      }
      
      // Otherwise, load products first
      if (!this.order?.group_deal_id) {
        await this.error('无法加载商品：订单没有关联的团购活动')
        return
      }
      
      this.loadingProducts = true
      try {
        const response = await apiClient.get(`/admin/group-deals/${this.order.group_deal_id}`)
        const products = response.data.group_deal?.products || []
        
        // Emit event to update parent's availableProducts
        this.$emit('products-loaded', products)
        
        // Show modal after products are loaded
        this.showAddProductModal = true
      } catch (error) {
        console.error('Failed to load products:', error)
        await this.error('加载商品失败，请稍后重试')
      } finally {
        this.loadingProducts = false
      }
    },
    addProductToOrder(product) {
      if (!this.canIncreaseProduct(product)) return
      // For weight-based products, always create a new item (don't stack) because each can have different weight
      const isWeightBased = product.pricing_type === 'weight_range' || 
                           product.pricing_type === 'unit_weight' || 
                           product.pricing_type === 'bundled_weight'
      
      if (!isWeightBased) {
        // For non-weight-based products, check if product already exists in order
        const existingIndex = this.editableItems.findIndex(item => item.product_id === product.id)
        if (existingIndex >= 0) {
          // Increase quantity if already exists
          this.editableItems[existingIndex].quantity += 1
          this.recalculateItemPrice(existingIndex)
          this.showAddProductModal = false
          return
        }
      }
      
      // Add new item (always for weight-based products, or if product doesn't exist for non-weight-based)
      const priced = this.productForRecalc(product)
      let initialPrice = 0
      if (priced.pricing_type === 'per_item') {
        initialPrice = parseFloat(priced.price || 0)
      }
      
      const activeVariants = (product.variants || []).filter((v) => v.is_active !== false)
      const defaultVariant = activeVariants.length === 1 ? activeVariants[0] : null
      this.editableItems.push({
        tempId: `temp_${++this.tempIdCounter}`,
        product_id: product.id,
        product: priced,
        quantity: 1,
        unit_price: initialPrice,
        total_price: initialPrice,
        final_weight: null,
        variant_id: defaultVariant?.id ?? null,
        variant_name: defaultVariant?.name ?? null,
        variant_price_delta: defaultVariant ? parseFloat(defaultVariant.price_delta || 0) : null,
        cutting: false,
        cutting_fee: null
      })
      const newIndex = this.editableItems.length - 1
      this.recalculateItemPrice(newIndex)
      this.showAddProductModal = false
    },
    removeItem(index) {
      this.editableItems.splice(index, 1)
    },
    increaseQuantity(index) {
      const item = this.editableItems[index]
      if (!this.canIncreaseItem(item)) return
      item.quantity += 1
      this.recalculateItemPrice(index)
    },
    decreaseQuantity(index) {
      if (this.editableItems[index].quantity > 1) {
        this.editableItems[index].quantity -= 1
        this.recalculateItemPrice(index)
      }
    },
    productVariants(item) {
      return item.product?.variants || []
    },
    setItemVariant(index, variantId) {
      const item = this.editableItems[index]
      if (item.variant_id === variantId) return
      const variants = this.productVariants(item)
      if (variantId == null) {
        item.variant_id = null
        item.variant_name = null
        item.variant_price_delta = null
      } else {
        const v = variants.find((x) => x.id === variantId || String(x.id) === String(variantId))
        if (!v) return
        item.variant_id = v.id
        item.variant_name = v.name
        item.variant_price_delta = parseFloat(v.price_delta || 0)
      }
      const snapId = item.pricing_snapshot?.variant?.id
      if (item.pricing_snapshot && String(item.variant_id ?? '') !== String(snapId ?? '')) {
        item.pricing_snapshot = null
        item.price_choice = null
      }
      const variantMax = this.maxQtyForVariant(item.product_id, item.variant_id)
      if (variantMax != null) {
        const others = this.editableQtyForVariant(item.product_id, item.variant_id) - (parseInt(item.quantity, 10) || 0)
        const allowed = Math.max(1, variantMax - others)
        if ((parseInt(item.quantity, 10) || 0) > allowed) item.quantity = allowed
      }
      this.recalculateItemPrice(index)
    },
    recalculateItemPrice(index, { skipSiblings = false } = {}) {
      const item = this.editableItems[index]
      const product = this.pricingProductForItem(item)
      if (!product) return

      item.quantity = Math.max(1, parseInt(item.quantity, 10) || 1)
      const pooled = this.editableItems
        .filter(i => i.product_id === item.product_id)
        .reduce((sum, i) => sum + (parseInt(i.quantity, 10) || 0), 0)

      const { unitPrice, totalPrice } = estimateAdminLinePrice(product, {
        quantity: item.quantity,
        final_weight: item.final_weight,
        variant_id: item.variant_id,
        variant_price_delta: item.variant_price_delta,
        accept_substitute: item.accept_substitute,
        is_unavailable: item.is_unavailable,
        cannot_fulfill: item.cannot_fulfill,
        cutting: !!item.cutting,
        product_qty: pooled
      })
      item.unit_price = unitPrice
      item.total_price = totalPrice
      if (!skipSiblings) {
        this.editableItems.forEach((_, i) => {
          if (i !== index && this.editableItems[i].product_id === item.product_id) {
            this.recalculateItemPrice(i, { skipSiblings: true })
          }
        })
      }
    },
    async setAcceptSubstitute(index, value) {
      const item = this.editableItems[index]
      if (!this.productHasSubstitute(item) || item.accept_substitute === value) return

      if (!item.id || !this.order?.id) {
        item.accept_substitute = value
        this.recalculateItemPrice(index)
        return
      }

      this.substitutePrefLoading = item.id
      const prev = item.accept_substitute
      item.accept_substitute = value
      this.recalculateItemPrice(index)
      try {
        const res = await apiClient.patch(
          `/admin/orders/${this.order.id}/items/${item.id}/substitute-preference`,
          { accept_substitute: value }
        )
        await this.syncOrderFromServer(res.data?.order)
      } catch (err) {
        item.accept_substitute = prev
        this.recalculateItemPrice(index)
        const msg = err.response?.data?.error || err.response?.data?.message
        await this.error(msg || '更新备选选择失败')
      } finally {
        this.substitutePrefLoading = null
      }
    },
    async syncOrderFromServer(partialOrder) {
      let updated = partialOrder
      if (!updated?.items?.length && this.order?.id) {
        const refetch = await apiClient.get(`/admin/orders/${this.order.id}`)
        updated = refetch.data?.order
      }
      if (!updated?.items) {
        console.warn('syncOrderFromServer: missing items', partialOrder)
        return
      }
      this.isSyncingOrderPatch = true
      try {
        this.$emit('order-updated', updated)
        await this.$nextTick()
        this.updateOrderData(updated)
      } finally {
        await this.$nextTick()
        this.isSyncingOrderPatch = false
        this.loadAuditTrail()
      }
    },
    async toggleItemUnavailable(item) {
      if (!item.id || !this.order?.id) return
      try {
        const res = await apiClient.patch(
          `/admin/orders/${this.order.id}/items/${item.id}/availability`,
          { is_unavailable: !item.is_unavailable }
        )
        await this.syncOrderFromServer(res.data?.order)
      } catch (err) {
        await this.error(err.response?.data?.error || err.response?.data?.message || '更新失败')
      }
    },
    isDeclinedUnavailableLine(item) {
      return isDeclinedSubstituteLine(item) && item.is_unavailable
    },
    async markCannotFulfill(item) {
      if (!item.id || !this.order?.id) return
      const ok = await this.confirm('确认无法供应此商品？该行将不计费。')
      if (!ok) return
      try {
        const res = await apiClient.patch(
          `/admin/orders/${this.order.id}/items/${item.id}/availability`,
          { is_unavailable: true, cannot_fulfill: true }
        )
        await this.syncOrderFromServer(res.data?.order)
      } catch (err) {
        await this.error(err.response?.data?.error || err.response?.data?.message || '更新失败')
      }
    },
    async deleteDeliveryPhoto() {
      if (!this.order?.id) return
      const ok = await this.confirm('删除这张送达照片？', { type: 'warning' })
      if (!ok) return
      this.deletingPhoto = true
      try {
        const res = await apiClient.delete(`/admin/fulfillment/orders/${this.order.id}/photo`)
        this.viewingPhoto = ''
        const updated = res.data?.order || { ...this.order, delivery_photo_url: null }
        this.$emit('order-updated', { ...this.order, ...updated, delivery_photo_url: null })
      } catch (err) {
        await this.error(err.response?.data?.error || err.response?.data?.message || '删除照片失败')
      } finally {
        this.deletingPhoto = false
      }
    },
    handleUpdateOrder() {
      if (!this.order || this.editableItems.length === 0) {
        this.$emit('update-error', '订单必须至少包含一个商品')
        return
      }
      
      // Pickup location is always markham for pickup orders
      if (this.localDeliveryMethod === 'pickup') {
        this.localPickupLocation = 'markham'
      }
      
      if (this.localDeliveryMethod === 'delivery' && !this.localAddressId) {
        this.$emit('update-error', '请选择配送地址')
        return
      }
      
      const items = this.editableItems.map(item => ({
        id: item.id,
        product_id: item.product_id,
        quantity: item.quantity,
        final_weight: item.final_weight || null,
        variant_id: item.variant_id ?? null,
        accept_substitute: item.accept_substitute,
        cutting: !!item.cutting,
        is_unavailable: item.is_unavailable || false
      }))
      
      const updateData = {
        items: items,
        delivery_method: this.localDeliveryMethod
      }
      
      if (this.localPaymentMethod) {
        updateData.payment_method = this.localPaymentMethod
      }
      
      if (this.localDeliveryMethod === 'pickup') {
        updateData.pickup_location = 'markham'
      } else if (this.localDeliveryMethod === 'delivery') {
        updateData.address_id = this.localAddressId
        updateData.delivery_time_slot = this.localDeliveryTimeSlot || DEFAULT_DELIVERY_TIME_SLOT
      }
      
      // Include order notes
      if (this.localOrderNotes !== undefined) {
        updateData.notes = this.localOrderNotes || ''
      }
      
      this.$emit('update', this.order.id, updateData)
    },
        async handleSaveAdjustments() {
          if (!this.order || this.orderMoneyLocked) {
            return
          }

          try {
            this.savingAdjustment = true

            // Handle empty/NaN values - treat as 0
            const safeAdjustmentAmount = parseFloat(this.localAdjustmentAmount) || 0

            await apiClient.put(`/admin/orders/${this.order.id}/adjustment`, {
              adjustment_amount: safeAdjustmentAmount,
              adjustment_notes: this.localAdjustmentNotes || ''
            })

            await this.success('订单调整保存成功')

            const refreshed = await apiClient.get(`/admin/orders/${this.order.id}`)
            this.$emit('order-updated', refreshed.data.order)

          } catch (err) {
            await this.error(err.response?.data?.message || err.response?.data?.error || '保存调整失败')
            console.error('Failed to save order adjustments:', err)
          } finally {
            this.savingAdjustment = false
          }
        },
    handleOrderUpdated(order) {
      // Update local state when order is updated from parent
      if (order && order.id === this.order?.id) {
        // Reset lastOrderId to force re-initialization
        this.lastOrderId = null
        this.initializeOrder()
      }
    },
    handleOrderStatusChange() {
      if (!this.order || !this.localOrderStatus) {
        return
      }

      if (this.localOrderStatus === this.order.status) {
        return
      }

      this.$emit('status-change', this.order.id, this.localOrderStatus)
    },
    dealProductById(productId) {
      return (this.availableProducts || []).find((p) => p.id === productId) || null
    },
    dealStockCap(productId) {
      const deal = this.dealProductById(productId)
      if (!deal) return null
      if (deal.deal_stock_limit === undefined || deal.deal_stock_limit === null) return null
      return Number(deal.deal_stock_limit)
    },
    serverRemaining(productId) {
      const deal = this.dealProductById(productId)
      if (!deal) return null
      if (deal.deal_stock_remaining !== undefined && deal.deal_stock_remaining !== null) {
        return Number(deal.deal_stock_remaining)
      }
      return null
    },
    remainingDealStock(product) {
      const productId = product?.id ?? product?.product_id
      return this.serverRemaining(productId)
    },
    draftRemaining(productId) {
      const server = this.serverRemaining(productId)
      if (server == null) return null
      const extra = this.editableQtyForProduct(productId) - this.originalQtyForProduct(productId)
      return Math.max(0, server - extra)
    },
    stockLabel(productId) {
      const cap = this.dealStockCap(productId)
      const left = this.draftRemaining(productId)
      if (cap == null || left == null) return ''
      return `库存${cap} 剩余${left}`
    },
    dealVariant(productId, variantId) {
      if (variantId == null) return null
      const deal = this.dealProductById(productId)
      return (deal?.variants || []).find((variant) => String(variant.id) === String(variantId)) || null
    },
    variantStockCap(productId, variantId) {
      const variant = this.dealVariant(productId, variantId)
      if (!variant || variant.deal_stock_limit == null) return null
      return Number(variant.deal_stock_limit)
    },
    variantServerRemaining(productId, variantId) {
      const variant = this.dealVariant(productId, variantId)
      if (!variant || variant.deal_stock_remaining == null) return null
      return Number(variant.deal_stock_remaining)
    },
    originalQtyForVariant(productId, variantId) {
      return (this.order?.items || [])
        .filter((item) => item.product_id === productId && String(item.variant_id) === String(variantId))
        .reduce((sum, item) => sum + (parseInt(item.quantity, 10) || 0), 0)
    },
    editableQtyForVariant(productId, variantId) {
      return (this.editableItems || [])
        .filter((item) => item.product_id === productId && String(item.variant_id) === String(variantId))
        .reduce((sum, item) => sum + (parseInt(item.quantity, 10) || 0), 0)
    },
    maxQtyForVariant(productId, variantId) {
      const remaining = this.variantServerRemaining(productId, variantId)
      if (remaining == null) return null
      return this.originalQtyForVariant(productId, variantId) + remaining
    },
    variantDraftRemaining(productId, variantId) {
      const server = this.variantServerRemaining(productId, variantId)
      if (server == null) return null
      const extra = this.editableQtyForVariant(productId, variantId) - this.originalQtyForVariant(productId, variantId)
      return Math.max(0, server - extra)
    },
    itemStockLabel(item) {
      const base = this.stockLabel(item.product_id)
      const cap = this.variantStockCap(item.product_id, item.variant_id)
      const left = this.variantDraftRemaining(item.product_id, item.variant_id)
      if (cap == null || left == null) return base
      const flavor = item.variant_name ? `${item.variant_name} ` : ''
      const variantText = `${flavor}库存${cap} 剩余${left}`
      return base ? `${base} · ${variantText}` : variantText
    },
    maxQtyForProduct(productId) {
      const remaining = this.serverRemaining(productId)
      if (remaining == null) return null
      return this.originalQtyForProduct(productId) + remaining
    },
    originalQtyForProduct(productId) {
      return (this.order?.items || [])
        .filter((item) => item.product_id === productId)
        .reduce((sum, item) => sum + (parseInt(item.quantity, 10) || 0), 0)
    },
    editableQtyForProduct(productId) {
      return (this.editableItems || [])
        .filter((item) => item.product_id === productId)
        .reduce((sum, item) => sum + (parseInt(item.quantity, 10) || 0), 0)
    },
    canIncreaseProduct(product) {
      const productId = product?.id ?? product?.product_id
      const maxQty = this.maxQtyForProduct(productId)
      if (maxQty == null) return true
      return this.editableQtyForProduct(productId) < maxQty
    },
    canIncreaseItem(item) {
      if (!this.canIncreaseProduct({ id: item.product_id })) return false
      const maxQty = this.maxQtyForVariant(item.product_id, item.variant_id)
      if (maxQty == null) return true
      return this.editableQtyForVariant(item.product_id, item.variant_id) < maxQty
    },
    isOutOfStock(product) {
      return !this.canIncreaseProduct(product)
    },
    onWeightInput(index) {
      this.recalculateItemPrice(index)
      const item = this.editableItems[index]
      if (!item?.id) return
      const weight = this.snapshotWeight(item.final_weight)
      const status = weight === this.savedWeights[item.id] ? 'saved' : 'draft'
      this.weightSaveState = { ...this.weightSaveState, [item.id]: status }
    },
    rememberSavedWeights() {
      const saved = {}
      for (const item of this.editableItems) {
        if (!item?.id) continue
        saved[item.id] = this.snapshotWeight(item.final_weight)
      }
      this.savedWeights = saved
      this.weightSaveState = {}
    },
    weightStatus(item) {
      if (!item?.id) return 'hint'
      return this.weightSaveState[item.id] || 'hint'
    },
    weightStatusText(item) {
      const status = this.weightStatus(item)
      if (status === 'draft') return '还没保存'
      if (status === 'saving') return '保存中'
      if (status === 'saved') return '已保存'
      if (status === 'error') return '没保存上，再点到输入框外'
      return '离开输入框后自动保存'
    },
    async persistItemWeight(index) {
      const item = this.editableItems[index]
      if (!item?.id || !this.order?.id) return
      const weight = this.snapshotWeight(item.final_weight)
      if (typeof weight !== 'number' || weight <= 0) return
      if (this.savedWeights[item.id] === weight) return
      if (this.weightSaveState[item.id] === 'saving') return
      this.weightSaveState = { ...this.weightSaveState, [item.id]: 'saving' }
      try {
        const response = await putOrderWeights(this.order.id, [{ item_id: item.id, final_weight: weight }])
        const current = this.snapshotWeight(this.editableItems[index]?.final_weight)
        if (current !== weight) {
          this.weightSaveState = { ...this.weightSaveState, [item.id]: 'draft' }
          return
        }
        this.savedWeights = { ...this.savedWeights, [item.id]: weight }
        this.weightSaveState = { ...this.weightSaveState, [item.id]: 'saved' }
        this.noteWeightInBaseline(item.id, weight)
        const order = response.data?.order
        if (order) {
          this.$emit('weight-saved', {
            id: order.id,
            subtotal: order.subtotal,
            total: order.total,
            tax: order.tax,
            shipping_fee: order.shipping_fee,
            points_earned: order.points_earned
          })
        }
      } catch (error) {
        this.weightSaveState = { ...this.weightSaveState, [item.id]: 'error' }
        console.error('Failed to save weight:', error)
      }
    },
    noteWeightInBaseline(itemId, weight) {
      if (!this.formBaseline) return
      try {
        const baseline = JSON.parse(this.formBaseline)
        const row = (baseline.items || []).find((entry) => entry.id === itemId)
        if (!row) return
        row.final_weight = weight
        this.formBaseline = JSON.stringify(baseline)
      } catch {
        // Leave the close warning in place if the baseline cannot be updated.
      }
    },
    onQuantityInput(index) {
      const item = this.editableItems[index]
      if (!item) return
      const maxQty = this.maxQtyForProduct(item.product_id)
      const variantMax = this.maxQtyForVariant(item.product_id, item.variant_id)
      let qty = parseInt(item.quantity, 10) || 1
      if (qty < 1) qty = 1
      const capQty = (limit, others) => {
        if (limit == null) return qty
        return Math.min(qty, Math.max(1, limit - others))
      }
      if (maxQty != null) {
        const others = this.editableQtyForProduct(item.product_id) - (parseInt(item.quantity, 10) || 0)
        qty = capQty(maxQty, others)
      }
      if (variantMax != null) {
        const others = this.editableQtyForVariant(item.product_id, item.variant_id) - (parseInt(item.quantity, 10) || 0)
        qty = capQty(variantMax, others)
      }
      item.quantity = qty
      this.recalculateItemPrice(index)
    },
    async ensureDealProducts() {
      if (!this.order?.group_deal_id) return
      const products = this.availableProducts || []
      const needsRefresh = products.length === 0 || products.some(
        (p) => p.deal_stock_limit != null && p.deal_stock_remaining == null
      )
      if (!needsRefresh) return
      this.loadingProducts = true
      try {
        const response = await apiClient.get(`/admin/group-deals/${this.order.group_deal_id}`)
        this.$emit('products-loaded', response.data.group_deal?.products || [])
      } catch (error) {
        console.error('Failed to load deal products for stock:', error)
      } finally {
        this.loadingProducts = false
      }
    },
    handlePaymentMethodChange() {
      if (this.localPaymentMethod === 'cash' && this.order && this.order.payment_status === 'unpaid') {
        this.$emit('payment-method-change', 'cash')
      }
    },
    handleMarkAsPaid() {
      if (this.order && this.localPaymentMethod) {
        this.$emit('mark-paid', {
          orderId: this.order.id,
          paymentMethod: this.localPaymentMethod
        })
      }
    },
    async chargeStripe() {
      if (!this.order) return
      this.chargingStripe = true
      this.stripeActionError = null
      try {
        const { data } = await apiClient.post(`/admin/orders/${this.order.id}/stripe-charge`)
        await this.success(data.message || '扣款成功')
        if (data.order) {
          this.$emit('order-updated', data.order)
        }
      } catch (err) {
        const payload = err.response?.data || {}
        this.stripeActionError = payload.error || '扣款失败'
        if (payload.order) {
          this.$emit('order-updated', payload.order)
        }
        await this.error(this.stripeActionError)
      } finally {
        this.chargingStripe = false
      }
    },
    async copyPaymentLink() {
      if (!this.order) return
      this.copyingPaymentLink = true
      this.stripeActionError = null
      try {
        let url = this.order.stripe_payment_link_url
        if (!url) {
          const { data } = await apiClient.post(`/admin/orders/${this.order.id}/stripe-payment-link`)
          url = data.url
          if (data.order) this.$emit('order-updated', data.order)
        }
        if (!url) {
          throw new Error('未生成付款链接')
        }
        await navigator.clipboard.writeText(url)
        await this.success('付款链接已复制')
      } catch (err) {
        this.stripeActionError = err.response?.data?.error || err.message || '无法复制付款链接'
        await this.error(this.stripeActionError)
      } finally {
        this.copyingPaymentLink = false
      }
    },
    handleMarkAsUnpaid() {
      // Emit order ID to mark as unpaid
      if (this.order) {
        this.$emit('mark-unpaid', {
          orderId: this.order.id
        })
      }
    },
    getPaymentStatusText(paymentStatus) {
      const paymentMap = {
        'unpaid': '未付款',
        'paid': '已付款'
      }
      return paymentMap[paymentStatus] || paymentStatus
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
    async loadUserAddresses() {
      console.log('[loadUserAddresses] Called with order:', this.order)
      console.log('[loadUserAddresses] order.user_id:', this.order?.user_id)
      
      if (!this.order?.user_id) {
        console.error('[loadUserAddresses] No user_id found in order')
        // Show error to user
        if (this.error) {
          await this.error('无法加载地址：订单中未找到用户信息')
        }
        return
      }
      
      this.loadingAddresses = true
      this.userAddresses = [] // Clear previous addresses
      
      try {
        console.log(`[loadUserAddresses] Fetching addresses for user ${this.order.user_id}`)
        const response = await apiClient.get(`/admin/users/${this.order.user_id}/addresses`)
        console.log('[loadUserAddresses] Response:', response.data)
        this.userAddresses = response.data.addresses || []
        
        if (this.userAddresses.length === 0) {
          console.log('[loadUserAddresses] No addresses found for user')
        } else {
          console.log(`[loadUserAddresses] Loaded ${this.userAddresses.length} addresses`)
        }
      } catch (error) {
        console.error('[loadUserAddresses] Failed to load user addresses:', error)
        console.error('[loadUserAddresses] Error response:', error.response)
        this.userAddresses = []
        
        // Show error to user
        if (this.error) {
          const errorMsg = error.response?.data?.message || error.response?.data?.error || '加载地址失败'
          await this.error(`加载地址失败: ${errorMsg}`)
        }
      } finally {
        this.loadingAddresses = false
      }
    },
    warnIfOutsideAfternoonRegion(postalCode) {
      if (supportsAfternoonDelivery(postalCode)) return
      this.warning(
        '该地址不在设置的下午配送区域内。您作为管理员可以跳过此限制，但需要确认配送安排。',
        { title: '下午配送区域提示' }
      )
    },
    onDeliveryTimeSlotChange(slotId) {
      this.localDeliveryTimeSlot = slotId
      if (slotId !== DELIVERY_TIME_SLOT.AFTERNOON) return
      const address = this.userAddresses.find((addr) => addr.id === this.localAddressId)
        || this.order?.address
      this.warnIfOutsideAfternoonRegion(address?.postal_code)
    },
    selectAddress(addressId) {
      this.localAddressId = addressId
      this.showAddAddressForm = false
      const address = this.userAddresses.find((addr) => addr.id === addressId)
      this.warnIfOutsideAfternoonRegion(address?.postal_code)
    },
    async initAddressAutocomplete() {
      await this.$nextTick()
      const input = this.$refs.adminAddressInput
      if (!input) return
      this.destroyAddressAutocomplete()
      const { initAutocomplete, destroy } = useAddressAutocomplete(
        { value: input },
        {
          onPlaceSelected: (parsed) => {
            this.newAddress.address_line1 = parsed.address_line1 || this.newAddress.address_line1
            this.newAddress.city = parsed.city || this.newAddress.city
            this.newAddress.postal_code = parsed.postal_code || this.newAddress.postal_code
            this.newAddress.latitude = parsed.latitude
            this.newAddress.longitude = parsed.longitude
            this.newAddress.place_id = parsed.place_id
            if (!this.newAddress.address_line2 && parsed.address_line2) {
              this.newAddress.address_line2 = parsed.address_line2
            }
          }
        }
      )
      this.addressAutocomplete = { destroy }
      await initAutocomplete()
    },
    destroyAddressAutocomplete() {
      if (this.addressAutocomplete) {
        this.addressAutocomplete.destroy()
        this.addressAutocomplete = null
      }
    },
    cancelAddAddress() {
      this.showAddAddressForm = false
      this.addressError = null
      this.newAddress = {
        recipient_name: '',
        phone: '',
        address_line1: '',
        address_line2: '',
        city: '',
        postal_code: '',
        delivery_instructions: '',
        latitude: null,
        longitude: null,
        place_id: null
      }
    },
    async saveNewAddress() {
      console.log('[saveNewAddress] Called')
      console.log('[saveNewAddress] newAddress:', this.newAddress)
      console.log('[saveNewAddress] order:', this.order)
      console.log('[saveNewAddress] order.user_id:', this.order?.user_id)
      
      // Validate required fields with friendly error messages
      const validationErrors = []
      
      if (!this.newAddress.recipient_name?.trim()) {
        validationErrors.push('收货人姓名不能为空')
      }
      
      if (!this.newAddress.phone?.trim()) {
        validationErrors.push('联系电话不能为空')
      }
      
      if (!this.newAddress.address_line1?.trim()) {
        validationErrors.push('地址第一行不能为空')
      }
      
      if (!this.newAddress.city?.trim()) {
        validationErrors.push('城市不能为空')
      }
      
      if (!this.newAddress.postal_code?.trim()) {
        validationErrors.push('邮编不能为空')
      }
      
      if (validationErrors.length > 0) {
        this.addressError = validationErrors.join('；')
        console.error('[saveNewAddress] Validation errors:', this.addressError)
        return
      }
      
      if (!this.order?.user_id) {
        this.addressError = '无法获取用户信息'
        console.error('[saveNewAddress] No user_id in order')
        return
      }
      
      this.savingAddress = true
      this.addressError = null
      
      try {
        // Prepare payload with trimmed required fields
        const payload = {
          recipient_name: this.newAddress.recipient_name.trim(),
          phone: this.newAddress.phone.trim(),
          address_line1: this.newAddress.address_line1.trim(),
          address_line2: this.newAddress.address_line2?.trim() || null,
          city: this.newAddress.city.trim(),
          postal_code: this.newAddress.postal_code.trim(),
          delivery_instructions: this.newAddress.delivery_instructions?.trim() || null,
          latitude: this.newAddress.latitude,
          longitude: this.newAddress.longitude,
          place_id: this.newAddress.place_id
        }
        
        console.log('[saveNewAddress] Payload:', payload)
        console.log(`[saveNewAddress] POST /admin/users/${this.order.user_id}/addresses`)
        
        const response = await apiClient.post(`/admin/users/${this.order.user_id}/addresses`, payload)
        const savedAddress = response.data.address
        
        console.log('[saveNewAddress] Address saved successfully:', savedAddress)
        
        // Add to addresses list
        this.userAddresses.unshift(savedAddress)
        
        // Select the new address
        this.localAddressId = savedAddress.id
        
        // Reset form
        this.showAddAddressForm = false
        this.newAddress = {
          recipient_name: '',
          phone: '',
          address_line1: '',
          address_line2: '',
          city: '',
          postal_code: '',
          delivery_instructions: '',
          latitude: null,
          longitude: null,
          place_id: null
        }
        
        await this.success('地址已添加')
      } catch (error) {
        const errorMsg = error.response?.data?.message || error.response?.data?.error || '保存地址失败'
        this.addressError = errorMsg
        console.error('[saveNewAddress] Failed to save address:', error)
        console.error('[saveNewAddress] Error response:', error.response)
        console.error('[saveNewAddress] Error data:', error.response?.data)
        
        // Also show error modal
        if (this.error) {
          await this.error(`保存地址失败: ${errorMsg}`)
        }
      } finally {
        this.savingAddress = false
      }
    },
    formatPricingType(pricingType) {
      const typeMap = {
        'per_item': '按件计价',
        'weight_range': '按重量区间计价',
        'unit_weight': '按单位重量计价',
        'bundled_weight': '按捆绑重量计价'
      }
      return typeMap[pricingType] || pricingType
    },
    productHasSubstitute(item) {
      const p = item?.product
      return !!(p?.substitute_enabled || p?.substitute?.enabled)
    },
    productOffersCutting(item) {
      return !!(item?.product?.cutting_enabled)
    },
    cuttingFeeHint(item) {
      const fee = parseFloat(item?.product?.cutting_fee)
      if (!Number.isFinite(fee) || fee <= 0) return ''
      return ` +$${fee.toFixed(2)}`
    },
    setItemCutting(index, value) {
      const item = this.editableItems[index]
      if (!this.productOffersCutting(item) || !!item.cutting === !!value) return
      item.cutting = !!value
      item.cutting_fee = value ? (parseFloat(item.product?.cutting_fee) || 0) : null
      this.recalculateItemPrice(index)
    }
  }
}
</script>

<style scoped>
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
  z-index: 10000;
  padding: var(--md-spacing-md);
}

.modal-content {
  background: var(--surface-card);
  border-radius: 24px;
  max-width: 800px;
  width: 100%;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0px 11px 15px -7px rgba(0, 0, 0, 0.2), 0px 24px 38px 3px rgba(0, 0, 0, 0.14), 0px 9px 46px 8px rgba(0, 0, 0, 0.12);
  overflow: visible;
}

.order-detail-modal {
  max-width: 900px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--md-spacing-md) var(--md-spacing-lg);
  padding-top: calc(var(--md-spacing-md) + var(--app-safe-top, env(safe-area-inset-top, 0px)));
  background: var(--surface-card);
  border-bottom: 1px solid var(--border-default);
  border-radius: 24px 24px 0 0;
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
  width: 100%;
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
  width: 20px;
  height: 20px;
}

.header-text {
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex: 1;
}

.header-status-badges {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--md-spacing-sm);
  margin-left: auto;
}

.missing-weight-badge-header,
.payment-status-badge-header {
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

.missing-weight-badge-header {
  background: #FFEBEE;
  color: #B71C1C;
  border: 1px solid rgba(183, 28, 28, 0.25);
}

.payment-status-badge-header {
  border: 1px solid color-mix(in srgb, currentColor 26%, transparent);
}

.payment-status-badge-header.payment-unpaid {
  background: var(--warning-bg);
  color: var(--warning-text);
}

.payment-status-badge-header.payment-paid {
  background: #E8F5E9;
  color: #1B5E20;
}

.modal-header h2 {
  font-size: 1.125rem;
  color: rgba(0, 0, 0, 0.9);
  font-weight: 600;
  margin: 0;
}

.order-number {
  font-size: 0.8125rem;
  color: rgba(0, 0, 0, 0.7);
  font-family: 'Courier New', monospace;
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
  padding: var(--md-spacing-sm) var(--md-spacing-md);
  background: var(--surface-subtle);
}

.money-locked-banner {
  margin-bottom: var(--md-spacing-md);
  padding: 12px 14px;
  border-radius: 8px;
  background: var(--md-surface-variant, #f3efe8);
  border: 1px solid var(--md-outline, #d7d0c4);
  color: var(--md-on-surface, #2b2620);
  font-size: 0.875rem;
  line-height: 1.45;
}

.price-notice {
  margin: 0.35rem 0 0;
  padding: 0.35rem 0.5rem;
  font-size: 0.75rem;
  line-height: 1.4;
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 0.5rem;
  border-radius: var(--md-radius-sm);
  max-width: 100%;
}

.price-notice.is-new {
  color: #2e7d32;
  background: #e8f5e9;
}

.price-notice.is-locked {
  color: var(--warning-text);
  background: var(--warning-bg);
}

.final-weight-alert-banner {
  margin-bottom: var(--md-spacing-md);
  padding: 12px 14px;
  border-radius: 8px;
  background: #FFEBEE;
  border: 1px solid rgba(183, 28, 28, 0.35);
  color: rgba(0, 0, 0, 0.88);
  font-size: 0.875rem;
  line-height: 1.5;
}

.final-weight-alert-banner strong {
  display: block;
  margin-bottom: 4px;
  color: #B71C1C;
}

.adjustments-actions {
  margin-top: var(--md-spacing-sm);
  display: flex;
  justify-content: flex-end;
  padding-top: var(--md-spacing-xs);
  border-top: 1px solid rgba(240, 168, 0, 0.15);
}

.save-adjustments-btn {
  padding: 6px 16px;
  background: var(--md-primary);
  color: var(--text-on-brand);
  border: none;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.save-adjustments-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px var(--brand-focus);
}

.save-adjustments-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Totals Breakdown */
.totals-breakdown {
  margin-bottom: var(--md-spacing-sm);
  padding-bottom: var(--md-spacing-sm);
  border-bottom: 1px solid rgba(0, 0, 0, 0.08);
}

.total-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 0;
}

.total-row.final-total-row {
  padding-top: var(--md-spacing-sm);
  border-top: 2px solid rgba(240, 168, 0, 0.3);
  margin-top: var(--md-spacing-sm);
}

/* Adjustment Section */
.adjustment-section {
  margin: var(--md-spacing-sm) 0;
  padding: var(--md-spacing-sm);
  background: rgba(255, 255, 255, 0.7);
  border-radius: 8px;
  border: 1px solid rgba(240, 168, 0, 0.2);
}

.adjustment-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--md-spacing-xs);
}

.adjustment-input-wrapper {
  display: flex;
  align-items: center;
  gap: 4px;
  background: var(--surface-card);
  border: 1px solid #d1d5db;
  border-radius: 6px;
  padding: 6px 10px;
  transition: border-color 0.2s;
}

.adjustment-input-wrapper:focus-within {
  border-color: var(--brand-ink);
  box-shadow: 0 0 0 3px var(--brand-focus);
}

.adjustment-currency {
  font-size: 14px;
  font-weight: 500;
  color: #6b7280;
}

.adjustment-input-inline {
  border: none;
  outline: none;
  font-size: 14px;
  font-weight: 500;
  color: #111827;
  width: 100px;
  text-align: right;
  padding: 0;
}

.adjustment-input-inline::placeholder {
  color: #9ca3af;
}

.adjustment-display-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 0;
  margin-top: var(--md-spacing-xs);
}

.adjustment-notes-wrapper {
  margin-top: var(--md-spacing-xs);
}

.adjustment-textarea-inline {
  width: 100%;
  padding: 8px 10px;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  font-size: 13px;
  color: #111827;
  background: var(--surface-card);
  font-family: inherit;
  resize: vertical;
  transition: border-color 0.2s;
}

.adjustment-textarea-inline:focus {
  outline: none;
  border-color: var(--brand-ink);
  box-shadow: 0 0 0 3px var(--brand-focus);
}

.adjustment-textarea-inline::placeholder {
  color: #9ca3af;
}

.adjustment-hint {
  margin-top: 6px;
  margin-bottom: 4px;
}

.field-hint {
  font-size: 12px;
  color: #6b7280;
  font-style: italic;
  line-height: 1.4;
}

.total-label {
  font-size: 14px;
  font-weight: 500;
  color: #374151;
}

.total-value {
  font-size: 16px;
  font-weight: 600;
  color: #6b7280;
}

.total-value.positive {
  color: #16a34a;
}

.total-value.negative {
  color: #dc2626;
}

.total-value-large {
  font-size: 24px;
  font-weight: 700;
  color: var(--brand-ink);
}

.modal-footer {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
  padding: var(--md-spacing-md);
  border-top: 1px solid rgba(0, 0, 0, 0.08);
  background: var(--surface-card);
  border-radius: 0 0 24px 24px;
}

.footer-update-error {
  margin-top: 0;
}

.footer-actions {
  display: flex;
  gap: var(--md-spacing-md);
}

.footer-actions .complete-order-btn,
.footer-actions .update-order-btn {
  flex: 1;
  min-width: 0;
}

.complete-order-btn svg,
.update-order-btn svg {
  width: 18px;
  height: 18px;
  flex-shrink: 0;
}

.btn-label-short {
  display: none;
}

.update-order-btn {
  flex: 1;
  padding: 10px 24px;
  border-radius: 24px;
  font-size: 14px;
  font-weight: 500;
  letter-spacing: 0.1px;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  border: none;
  background: var(--md-primary);
  color: var(--text-on-brand);
  min-height: 40px;
  box-shadow: none;
  position: relative;
  overflow: hidden;
  outline: none;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.update-order-btn::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  width: 0;
  height: 0;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.2);
  transform: translate(-50%, -50%);
  transition: width 0.6s, height 0.6s, opacity 0.3s;
  opacity: 0;
}

.update-order-btn:hover:not(:disabled) {
  background: var(--brand-hover);
  box-shadow: none;
  transform: none;
}

.update-order-btn:active:not(:disabled) {
  background: var(--brand-pressed);
  box-shadow: none;
  transform: none;
}

.update-order-btn:active:not(:disabled)::before {
  width: 300px;
  height: 300px;
  opacity: 1;
  transition: width 0s, height 0s, opacity 0.3s;
}

.update-order-btn:disabled {
  opacity: 0.38;
  cursor: not-allowed;
  box-shadow: none;
}

/* Add Product Modal Styles */
.modal-overlay-inner {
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

.modal-content-inner {
  background: var(--surface-card);
  border-radius: 16px;
  max-width: 500px;
  width: 100%;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0px 11px 15px -7px rgba(0, 0, 0, 0.2), 0px 24px 38px 3px rgba(0, 0, 0, 0.14), 0px 9px 46px 8px rgba(0, 0, 0, 0.12);
  overflow: hidden;
}

.modal-header-inner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--md-spacing-md) var(--md-spacing-lg);
  border-bottom: 1px solid rgba(0, 0, 0, 0.08);
}

.modal-header-inner h3 {
  margin: 0;
  font-size: 1.125rem;
  font-weight: 600;
}

.close-btn-small {
  width: 32px;
  height: 32px;
  border: none;
  background: transparent;
  color: rgba(0, 0, 0, 0.7);
  cursor: pointer;
  border-radius: 50%;
  font-size: 24px;
  line-height: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.close-btn-small:hover {
  background: rgba(0, 0, 0, 0.05);
}

.modal-body-inner {
  flex: 1;
  overflow-y: auto;
  padding: var(--md-spacing-md);
}

.products-list {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
}

.product-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--md-spacing-sm) var(--md-spacing-md);
  background: var(--surface-subtle);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.product-item:hover {
  background: #EEEEEE;
  transform: translateX(4px);
}

.product-item.out-of-stock {
  border-left: 3px solid var(--md-primary);
}

.product-name {
  font-weight: 500;
  color: rgba(0, 0, 0, 0.87);
}

.product-info {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
}

.product-price {
  font-weight: 600;
  color: var(--md-primary);
}

.product-price-original {
  margin-right: 6px;
  font-weight: 500;
  color: rgba(0, 0, 0, 0.45);
  text-decoration: line-through;
}

.out-of-stock-badge {
  padding: 2px 8px;
  background: var(--md-primary);
  color: var(--text-on-brand);
  border-radius: 12px;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
}

.empty-products {
  text-align: center;
  padding: var(--md-spacing-xl);
  color: var(--md-on-surface-variant);
}

.order-detail-content {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
  overflow: visible;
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

.order-info-section,
.order-items-section {
  background: var(--surface-card);
  border-radius: 8px;
  padding: var(--md-spacing-md);
  box-shadow: 0px 1px 3px rgba(0, 0, 0, 0.08), 0px 1px 2px rgba(0, 0, 0, 0.06);
  overflow: visible;
  margin-bottom: var(--md-spacing-sm);
  border: 1px solid rgba(0, 0, 0, 0.05);
}

.order-items-section .section-header {
  margin-bottom: var(--md-spacing-sm);
}

.pricing-section {
  background: var(--brand-tint);
  border: 2px solid rgba(240, 168, 0, 0.15);
}

.audit-section-header {
  justify-content: flex-start;
}

.audit-section-header h3 {
  flex: 1;
}

.audit-refresh-btn {
  margin-left: auto;
  padding: 4px 12px;
  font-size: 0.75rem;
  border-radius: 16px;
  border: 1px solid rgba(0, 0, 0, 0.12);
  background: var(--surface-card);
  color: rgba(0, 0, 0, 0.7);
  cursor: pointer;
}

.audit-refresh-btn:hover:not(:disabled) {
  background: rgba(240, 168, 0, 0.08);
  border-color: rgba(240, 168, 0, 0.3);
}

.audit-refresh-btn:disabled {
  opacity: 0.6;
  cursor: default;
}

.audit-muted {
  font-size: 0.8125rem;
  color: rgba(0, 0, 0, 0.5);
  padding: var(--md-spacing-xs) 0;
}

.audit-callout {
  font-size: 0.8125rem;
  padding: var(--md-spacing-xs) var(--md-spacing-sm);
  border-radius: 6px;
  margin-bottom: var(--md-spacing-sm);
}

.audit-callout--info {
  background: rgba(33, 150, 243, 0.08);
  border: 1px solid rgba(33, 150, 243, 0.2);
  color: rgba(0, 0, 0, 0.75);
}

.original-mismatch {
  background: #FFF8E1;
  border: 2px solid #F0A800;
  border-radius: 10px;
  padding: 10px 12px;
  margin-bottom: 10px;
}

.original-mismatch p {
  margin: 0 0 4px;
  font-size: 0.875rem;
  line-height: 1.4;
}

.original-mismatch p:last-child {
  margin-bottom: 0;
}

.original-order-card {
  padding: 10px 12px;
  margin-bottom: 8px;
  border-radius: 10px;
  background: var(--surface-subtle);
  border: 1px solid rgba(0, 0, 0, 0.08);
}

.original-order-card:last-child {
  margin-bottom: 0;
}

.original-order-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
}

.original-order-number {
  font-size: 0.8125rem;
  word-break: break-all;
}

.original-kept,
.original-merged {
  font-size: 0.75rem;
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(0, 0, 0, 0.06);
}

.original-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 6px;
}

.original-chip {
  font-size: 0.75rem;
  padding: 2px 8px;
  border-radius: 8px;
  background: rgba(240, 168, 0, 0.12);
}

.original-chip--warn {
  background: #FFEBEE;
  color: #C62828;
  font-weight: 700;
}

.original-address,
.original-notes {
  font-size: 0.875rem;
  line-height: 1.4;
  margin-bottom: 6px;
}

.original-address--warn {
  padding: 8px;
  border-radius: 8px;
  background: #FFEBEE;
  border: 1px solid #E57373;
}

.original-notes p {
  margin: 2px 0 0;
  white-space: pre-wrap;
  word-break: break-word;
}

.detail-label {
  font-size: 0.75rem;
  font-weight: 600;
  color: rgba(0, 0, 0, 0.5);
}

.original-missing {
  color: #C62828;
  font-size: 0.875rem;
}

.original-lines {
  margin: 0;
  padding-left: 1.1rem;
  font-size: 0.8125rem;
  color: rgba(0, 0, 0, 0.75);
}

.audit-block {
  margin-top: var(--md-spacing-sm);
}

.audit-block-title {
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: rgba(0, 0, 0, 0.45);
  margin-bottom: var(--md-spacing-xs);
}

.audit-source-order {
  padding: var(--md-spacing-xs) var(--md-spacing-sm);
  background: rgba(0, 0, 0, 0.02);
  border-radius: 6px;
  margin-bottom: var(--md-spacing-xs);
  border: 1px solid rgba(0, 0, 0, 0.06);
}

.audit-source-head {
  display: flex;
  flex-wrap: wrap;
  gap: var(--md-spacing-xs);
  align-items: baseline;
  margin-bottom: 4px;
}

.audit-source-number {
  font-weight: 600;
  font-size: 0.875rem;
}

.audit-source-meta {
  font-size: 0.75rem;
  color: rgba(0, 0, 0, 0.45);
}

.audit-line-list {
  margin: 0;
  padding-left: 1.25rem;
  font-size: 0.8125rem;
  color: rgba(0, 0, 0, 0.7);
}

.audit-line-list li {
  margin-bottom: 2px;
}

.audit-event {
  padding: var(--md-spacing-xs) var(--md-spacing-sm);
  border-left: 3px solid rgba(240, 168, 0, 0.5);
  background: rgba(240, 168, 0, 0.04);
  border-radius: 0 6px 6px 0;
  margin-bottom: var(--md-spacing-xs);
}

.audit-event-head {
  display: flex;
  justify-content: space-between;
  gap: var(--md-spacing-sm);
  flex-wrap: wrap;
  margin-bottom: 4px;
}

.audit-event-type {
  font-weight: 600;
  font-size: 0.8125rem;
}

.audit-event-time {
  font-size: 0.75rem;
  color: rgba(0, 0, 0, 0.45);
}

.audit-event-body {
  font-size: 0.8125rem;
  color: rgba(0, 0, 0, 0.7);
}

.audit-merge-line {
  margin-bottom: 4px;
}

.audit-merge-from {
  font-weight: 500;
}

.audit-merge-detail {
  display: block;
  margin-left: 0.5rem;
  color: rgba(0, 0, 0, 0.55);
  font-size: 0.75rem;
}

.audit-diff-block {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-bottom: var(--md-spacing-xs);
}

.audit-diff-label {
  font-size: 0.7rem;
  font-weight: 600;
  color: rgba(0, 0, 0, 0.4);
}

.audit-diff-line {
  padding-left: 0.5rem;
}

.section-header {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-xs);
  margin-bottom: var(--md-spacing-sm);
  padding-bottom: var(--md-spacing-xs);
  border-bottom: 1px solid rgba(240, 168, 0, 0.2);
}

.section-header svg {
  width: 18px;
  height: 18px;
  color: var(--warning-text);
  flex-shrink: 0;
}

.section-header h3 {
  font-size: 0.9375rem;
  color: rgba(0, 0, 0, 0.87);
  margin: 0;
  font-weight: 600;
}

.add-item-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: #E8F5E9;
  color: #2E7D32;
  border: 1px solid rgba(46, 125, 50, 0.2);
  border-radius: 16px;
  font-size: 0.8125rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.add-item-btn:hover {
  background: #C8E6C9;
  border-color: rgba(46, 125, 50, 0.4);
}

.section-header svg {
  width: 20px;
  height: 20px;
  color: var(--warning-text);
}


.info-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--md-spacing-md);
  margin-top: var(--md-spacing-sm);
  padding: var(--md-spacing-xs) 0;
}

.info-row:first-of-type {
  margin-top: 0;
}

.payment-actions {
  display: flex;
  gap: var(--md-spacing-xs);
  flex-wrap: wrap;
  margin-top: var(--md-spacing-sm);
  padding-top: var(--md-spacing-sm);
  border-top: 1px solid rgba(0, 0, 0, 0.08);
}

.info-item-user {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.info-item-user svg {
  width: 18px;
  height: 18px;
  color: rgba(0, 0, 0, 0.6);
}

.info-item-user .phone-badge,
.info-item-user .wechat-badge {
  margin-left: 0;
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: 500;
  text-decoration: none;
}

.info-item-user .phone-badge {
  background: var(--brand-tint);
  color: var(--text-primary);
}

.info-item-user .wechat-badge {
  background: #E8F5E9;
  color: #2E7D32;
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

.info-item-price {
  display: flex;
  align-items: center;
}

.info-item-price .value.price {
  color: var(--md-primary);
  font-weight: 600;
  font-size: 1.1rem;
}

.price-note {
  font-size: 0.75rem;
  color: #6b7280;
  margin-left: 6px;
  font-weight: normal;
}

.info-item-payment-method {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
  width: 100%;
}

.payment-method-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.875rem;
  font-weight: 500;
  color: rgba(0, 0, 0, 0.7);
  white-space: nowrap;
}

.payment-method-select {
  flex: 1;
  padding: 6px var(--md-spacing-sm);
  border: 1px solid var(--md-outline);
  border-radius: var(--md-radius-md);
  font-size: 0.875rem;
  background: var(--md-surface);
  color: var(--md-on-surface);
  cursor: pointer;
  max-width: 200px;
}

.compact-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--md-spacing-sm);
}

.payment-method-select:focus {
  outline: none;
  border-color: var(--brand-ink);
  border-width: 2px;
}

.stripe-panel {
  margin-top: 12px;
  padding: 12px 14px;
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  background: #f8fafc;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.stripe-panel-title {
  font-weight: 600;
  font-size: 0.875rem;
}

.stripe-row {
  font-size: 0.8125rem;
  color: #374151;
}

.stripe-id {
  word-break: break-all;
  color: #6b7280;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.75rem;
}

.stripe-error {
  margin: 0;
  font-size: 0.8125rem;
  color: #b71c1c;
}

.stripe-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.stripe-charge-btn,
.stripe-link-btn {
  padding: 8px 12px;
  border: none;
  border-radius: 8px;
  font-size: 0.8125rem;
  font-weight: 600;
  cursor: pointer;
}

.stripe-charge-btn {
  background: var(--md-primary);
  color: var(--text-on-brand);
}

.stripe-link-btn {
  background: var(--surface-card);
  border: 1px solid var(--md-primary);
  color: var(--warning-text);
}

.stripe-dashboard-link {
  font-size: 0.8125rem;
  color: var(--warning-text);
}

.info-item-order-status {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
  width: 100%;
}

.order-status-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.875rem;
  font-weight: 500;
  color: rgba(0, 0, 0, 0.7);
  white-space: nowrap;
}

.order-status-select {
  flex: 1;
  padding: 6px var(--md-spacing-sm);
  border: 1px solid var(--md-outline);
  border-radius: var(--md-radius-md);
  font-size: 0.875rem;
  background: var(--md-surface);
  color: var(--md-on-surface);
  cursor: pointer;
  max-width: 200px;
}

.order-status-select:focus {
  outline: none;
  border-color: var(--brand-ink);
  border-width: 2px;
}

.mark-paid-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 12px;
  border: 1px solid rgba(46, 125, 50, 0.2);
  border-radius: 16px;
  font-size: 12px;
  font-weight: 500;
  letter-spacing: 0.1px;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  background: #E8F5E9;
  color: #2E7D32;
  min-height: 32px;
  box-shadow: 0px 1px 2px rgba(0, 0, 0, 0.1);
  position: relative;
  overflow: hidden;
  outline: none;
  width: auto;
  justify-content: center;
  white-space: nowrap;
}

.mark-paid-btn::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  width: 0;
  height: 0;
  border-radius: 50%;
  background: rgba(46, 125, 50, 0.1);
  transform: translate(-50%, -50%);
  transition: width 0.6s, height 0.6s, opacity 0.3s;
  opacity: 0;
}

.mark-paid-btn:hover {
  background: #C8E6C9;
  border-color: rgba(46, 125, 50, 0.4);
  box-shadow: var(--md-elevation-2);
  transform: translateY(-1px);
}

.mark-paid-btn:active {
  background: #A5D6A7;
  box-shadow: var(--md-elevation-1);
  transform: translateY(0);
}

.mark-paid-btn:active::before {
  width: 300px;
  height: 300px;
  opacity: 1;
  transition: width 0s, height 0s, opacity 0.3s;
}

.mark-unpaid-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 12px;
  border: 1px solid rgba(229, 57, 53, 0.2);
  border-radius: 16px;
  font-size: 12px;
  font-weight: 500;
  letter-spacing: 0.1px;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  background: #FFEBEE;
  color: #C62828;
  min-height: 32px;
  box-shadow: 0px 1px 2px rgba(0, 0, 0, 0.1);
  position: relative;
  overflow: hidden;
  outline: none;
  width: auto;
  justify-content: center;
  white-space: nowrap;
}

.mark-unpaid-btn::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  width: 0;
  height: 0;
  border-radius: 50%;
  background: rgba(229, 57, 53, 0.1);
  transform: translate(-50%, -50%);
  transition: width 0.6s, height 0.6s, opacity 0.3s;
  opacity: 0;
}

.mark-unpaid-btn:hover {
  background: #FFCDD2;
  border-color: rgba(229, 57, 53, 0.4);
  box-shadow: var(--md-elevation-2);
  transform: translateY(-1px);
}

.mark-unpaid-btn:active {
  background: #EF9A9A;
  transform: translateY(0);
  box-shadow: var(--md-elevation-1);
}

.mark-unpaid-btn:active::before {
  width: 300px;
  height: 300px;
  opacity: 1;
  transition: width 0s, height 0s, opacity 0.3s;
}

.complete-order-btn {
  padding: 10px 24px;
  border-radius: 24px;
  font-size: 14px;
  font-weight: 500;
  letter-spacing: 0.1px;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  border: 1px solid rgba(46, 125, 50, 0.2);
  background: #E8F5E9;
  color: #2E7D32;
  min-height: 40px;
  box-shadow: var(--md-elevation-1);
  position: relative;
  overflow: hidden;
  outline: none;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.complete-order-btn::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  width: 0;
  height: 0;
  border-radius: 50%;
  background: rgba(46, 125, 50, 0.1);
  transform: translate(-50%, -50%);
  transition: width 0.6s, height 0.6s, opacity 0.3s;
  opacity: 0;
}

.complete-order-btn:hover:not(:disabled) {
  background: #C8E6C9;
  border-color: rgba(46, 125, 50, 0.4);
  box-shadow: var(--md-elevation-2);
  transform: translateY(-1px);
}

.complete-order-btn:active:not(:disabled) {
  background: #A5D6A7;
  box-shadow: var(--md-elevation-1);
  transform: translateY(0);
}

.complete-order-btn:active:not(:disabled)::before {
  width: 300px;
  height: 300px;
  opacity: 1;
  transition: width 0s, height 0s, opacity 0.3s;
}

.complete-order-btn:disabled {
  opacity: 0.38;
  cursor: not-allowed;
  box-shadow: none;
}

.info-item .value {
  color: rgba(0, 0, 0, 0.87);
  font-size: 0.875rem;
  line-height: 1.2;
}

.items-list {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-xs);
  overflow: visible;
  margin-top: var(--md-spacing-sm);
}

.items-list-breakdown {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: var(--md-spacing-md);
  padding-top: var(--md-spacing-md);
  border-top: 2px solid rgba(0, 0, 0, 0.1);
}

.items-list-breakdown .breakdown-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
  font-size: 0.875rem;
}

.items-list-breakdown .breakdown-label {
  color: rgba(0, 0, 0, 0.65);
  font-weight: 500;
}

.items-list-breakdown .breakdown-value {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: rgba(0, 0, 0, 0.87);
}

.items-list-breakdown .breakdown-value--credit {
  color: #2e7d32;
}

.items-list-breakdown .adjust-positive {
  color: #1565c0;
}

.items-list-breakdown .adjust-negative {
  color: #c62828;
}

.items-list-breakdown .breakdown-row--due {
  margin-top: 4px;
  padding: 8px 10px;
  border-radius: 8px;
  background: var(--warning-bg);
  border: 1px solid rgba(240, 168, 0, 0.45);
}

.items-list-breakdown .breakdown-row--due .breakdown-label {
  font-weight: 700;
  color: var(--warning-text);
}

.items-list-breakdown .breakdown-value--due {
  font-size: 1.1rem;
  font-weight: 800;
  color: #bf360c;
}

.order-item-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: var(--md-spacing-sm);
  background: var(--surface-subtle);
  border-radius: 6px;
  border: 1px solid rgba(0, 0, 0, 0.08);
  transition: all 0.2s;
  gap: var(--md-spacing-sm);
  position: relative;
  overflow: visible;
  z-index: 1;
}

.order-item-row:hover {
  background: var(--surface-subtle);
  border-color: rgba(240, 168, 0, 0.3);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  z-index: 2002;
}

.order-item-row--declined {
  background: #ffebee;
  border-left: 3px solid #c62828;
}

.order-item-row--pending-sub {
  background: var(--warning-bg);
  border-left: 3px solid var(--warning-text);
}

.item-variant-tag {
  font-size: 0.8125rem;
  color: var(--md-on-surface-variant);
  margin-left: 0.25rem;
}

.item-badge {
  font-size: 0.6875rem;
  padding: 0.125rem 0.375rem;
  border-radius: 4px;
  margin-left: 0.35rem;
}

.item-meta-left {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  flex: 1;
  min-width: 0;
}

.substitute-chips {
  display: inline-flex;
  gap: 0.35rem;
  flex-wrap: wrap;
}

.pref-chip {
  padding: 0.2rem 0.55rem;
  border-radius: 999px;
  border: 1px solid rgba(0, 0, 0, 0.12);
  background: var(--surface-card);
  color: var(--md-on-surface-variant);
  font-size: 0.6875rem;
  font-weight: 500;
  line-height: 1.3;
  cursor: pointer;
  transition: border-color 0.15s, color 0.15s, background 0.15s;
}

.pref-chip:hover:not(:disabled):not(.pref-chip--on) {
  border-color: rgba(240, 168, 0, 0.45);
  color: var(--md-on-surface);
}

.pref-chip--on {
  border-color: var(--md-primary);
  background: rgba(240, 168, 0, 0.1);
  color: var(--md-primary);
  font-weight: 600;
}

.pref-chip:disabled {
  opacity: 0.55;
  cursor: wait;
}

.item-side-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.35rem;
  flex-shrink: 0;
}

.side-action-btn {
  font-size: 0.6875rem;
  padding: 0.25rem 0.5rem;
  border: 1px solid rgba(0, 0, 0, 0.1);
  border-radius: 6px;
  background: var(--surface-card);
  color: var(--md-on-surface-variant);
  cursor: pointer;
  white-space: nowrap;
}

.side-action-btn:hover {
  border-color: var(--brand-ink);
  color: var(--brand-ink);
}

.side-action-btn--active {
  border-color: #c62828;
  color: #c62828;
  background: #ffebee;
}

.side-action-btn--danger {
  border-color: #ef5350;
  color: #c62828;
}

.side-action-btn--danger:hover {
  background: #ffebee;
}

.item-badge.sub {
  background: #e8f5e9;
  color: #2e7d32;
}

.item-badge.declined {
  background: #ffcdd2;
  color: #b71c1c;
  font-weight: 600;
}

.item-badge.pending {
  background: var(--warning-bg);
  color: var(--warning-text);
}

.unavailable-btn {
  font-size: 0.75rem;
  padding: 0.35rem 0.5rem;
  border: 1px solid var(--md-outline-variant);
  border-radius: var(--md-radius-sm);
  background: var(--md-surface);
  cursor: pointer;
  white-space: nowrap;
}

.order-item-row--missing-weight {
  border-color: rgba(183, 28, 28, 0.45);
  background: #FFF8F8;
  box-shadow: 0 0 0 2px rgba(183, 28, 28, 0.12);
}

.order-item-row--missing-weight:hover {
  border-color: rgba(183, 28, 28, 0.55);
  background: #FFF5F5;
}

.item-info {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
  flex: 1;
  overflow: visible;
}

.item-name {
  font-size: var(--md-body-size);
  font-weight: 500;
  color: var(--md-on-surface);
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}

.item-stock-label,
.product-stock-label {
  font-size: 12px;
  font-weight: 500;
  color: #546e7a;
  background: #eceff1;
  border-radius: 999px;
  padding: 2px 8px;
}

.item-stock-label--out {
  color: #c62828;
  background: #ffebee;
}

.item-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  margin-top: var(--md-spacing-xs);
  gap: var(--md-spacing-sm);
}

.quantity-controls {
  display: flex;
  align-items: center;
  gap: 4px;
}

.qty-btn {
  width: 28px;
  height: 28px;
  border: 1px solid rgba(0, 0, 0, 0.12);
  border-radius: 4px;
  background: var(--surface-card);
  color: rgba(0, 0, 0, 0.87);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  font-weight: 500;
  transition: all 0.2s;
}

.qty-btn:hover:not(:disabled) {
  background: var(--surface-subtle);
  border-color: rgba(0, 0, 0, 0.2);
}

.qty-btn:disabled {
  opacity: 0.38;
  cursor: not-allowed;
}

.quantity-input {
  width: 50px;
  padding: 4px 8px;
  border: 1px solid rgba(0, 0, 0, 0.12);
  border-radius: 4px;
  text-align: center;
  font-size: 0.875rem;
}

.remove-item-btn {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(244, 67, 54, 0.1);
  border: 1px solid rgba(244, 67, 54, 0.3);
  border-radius: 50%;
  color: #F44336;
  cursor: pointer;
  transition: all 0.2s;
  flex-shrink: 0;
}

.remove-item-btn:hover {
  background: rgba(244, 67, 54, 0.2);
  border-color: rgba(244, 67, 54, 0.5);
}

.remove-item-btn svg {
  width: 18px;
  height: 18px;
}

.item-price {
  font-weight: 600;
  color: var(--md-primary);
}

.weight-input-group {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-xs);
  margin-top: var(--md-spacing-xs);
  padding-top: var(--md-spacing-xs);
  border-top: 1px solid rgba(0, 0, 0, 0.08);
}

.weight-input-group label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: var(--md-label-size);
  color: rgba(0, 0, 0, 0.7);
  font-weight: 500;
  min-width: 120px;
}

.weight-input-group label svg {
  color: var(--warning-text);
}

.weight-input {
  flex: 1;
  padding: var(--md-spacing-sm) var(--md-spacing-md);
  border: 1px solid var(--md-outline);
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  background: var(--md-surface);
  color: var(--md-on-surface);
  max-width: 200px;
}

.weight-save-status {
  font-size: 12px;
  line-height: 1.2;
}

.weight-save-status--hint,
.weight-save-status--draft {
  color: var(--warning-text);
}

.weight-save-status--saving {
  color: #6b7280;
}

.weight-save-status--saved {
  color: #15803d;
}

.weight-save-status--error {
  color: #b91c1c;
}

.weight-input:focus {
  outline: none;
  border-color: var(--brand-ink);
  border-width: 2px;
}

.error-message {
  padding: var(--md-spacing-md);
  background: #FFEBEE;
  color: #C62828;
  border-radius: var(--md-radius-md);
  font-size: var(--md-label-size);
  margin-top: var(--md-spacing-md);
}

/* Delivery Method Section */
.delivery-method-selector {
  display: flex;
  gap: var(--md-spacing-md);
  width: 100%;
}

.delivery-method-selector label {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
  padding: var(--md-spacing-sm) var(--md-spacing-md);
  border: 2px solid rgba(0, 0, 0, 0.12);
  border-radius: var(--md-radius-md);
  cursor: pointer;
  transition: all 0.2s;
  flex: 1;
}

.delivery-method-selector label:hover {
  border-color: var(--md-primary);
  background: rgba(240, 168, 0, 0.05);
}

.delivery-method-selector input[type="radio"] {
  width: 18px;
  height: 18px;
  cursor: pointer;
}

.delivery-method-selector input[type="radio"]:checked + span {
  color: var(--brand-ink);
  font-weight: 600;
}

.delivery-method-selector label:has(input:checked) {
  border-color: var(--md-primary);
  background: rgba(240, 168, 0, 0.1);
  border-width: 2px;
}

.slot-row {
  flex-direction: column;
  align-items: stretch;
  gap: var(--md-spacing-sm);
}

.delivery-slot-selector {
  flex-direction: column;
}

.pickup-location-info {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
  width: 100%;
}

.field-label {
  font-size: 0.875rem;
  font-weight: 500;
  color: rgba(0, 0, 0, 0.7);
  white-space: nowrap;
}

.pickup-location-value {
  font-size: 0.875rem;
  font-weight: 500;
  color: rgba(0, 0, 0, 0.87);
  padding: 6px 12px;
  background: rgba(240, 168, 0, 0.1);
  border-radius: 6px;
  border: 1px solid rgba(240, 168, 0, 0.2);
}

.address-info-row {
  display: block;
  width: 100%;
}

/* Address Management */
.address-management {
  width: 100%;
  min-width: 0;
}

.address-management :deep(.address-details),
.address-management :deep(.civic-row),
.address-management :deep(.address-contact) {
  width: 100%;
}

.address-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--md-spacing-sm);
}

.address-actions {
  display: flex;
  gap: var(--md-spacing-sm);
}

.refresh-addresses-btn,
.add-address-btn {
  padding: 6px 12px;
  background: rgba(0, 0, 0, 0.05);
  border: 1px solid rgba(0, 0, 0, 0.12);
  border-radius: var(--md-radius-sm);
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 0.8125rem;
  font-weight: 500;
}

.add-address-btn {
  background: #E8F5E9;
  color: #2E7D32;
  border-color: rgba(46, 125, 50, 0.2);
}

.refresh-addresses-btn:hover:not(:disabled),
.add-address-btn:hover:not(:disabled) {
  background: rgba(0, 0, 0, 0.08);
  border-color: rgba(0, 0, 0, 0.2);
}

.add-address-btn:hover:not(:disabled) {
  background: #C8E6C9;
  border-color: rgba(46, 125, 50, 0.4);
}

.refresh-addresses-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.delivery-photo-btn {
  display: block;
  width: 100%;
  padding: 0;
  border: none;
  background: transparent;
  text-align: left;
  cursor: pointer;
}
.delivery-photo-btn img {
  width: 100%;
  max-height: 220px;
  object-fit: contain;
  background: #111;
  border-radius: var(--md-radius-md);
}
.delivery-photo-btn span {
  display: block;
  margin-top: 0.4rem;
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--brand-ink);
}
.delete-delivery-photo-btn {
  margin-top: 0.6rem;
  min-height: 40px;
  padding: 0.45rem 0.75rem;
  border: 1px solid rgba(198, 40, 40, 0.28);
  border-radius: var(--md-radius-sm);
  background: var(--surface-card);
  color: #C62828;
  font-weight: 500;
  cursor: pointer;
}

.loading-addresses,
.no-addresses {
  padding: var(--md-spacing-md);
  text-align: left;
  color: rgba(0, 0, 0, 0.6);
  font-size: 0.875rem;
}

.addresses-list {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
}

.address-item {
  display: flex;
  gap: var(--md-spacing-sm);
  padding: var(--md-spacing-sm);
  border: 2px solid rgba(0, 0, 0, 0.08);
  border-radius: var(--md-radius-md);
  cursor: pointer;
  transition: all 0.2s;
  width: 100%;
  box-sizing: border-box;
}

.address-item:hover {
  border-color: rgba(240, 168, 0, 0.5);
  background: rgba(240, 168, 0, 0.05);
}

.address-item.selected {
  border-color: var(--md-primary);
  background: rgba(240, 168, 0, 0.1);
  border-width: 2px;
}

.address-radio {
  display: flex;
  align-items: flex-start;
  padding-top: 2px;
}

.address-radio input[type="radio"] {
  width: 18px;
  height: 18px;
  cursor: pointer;
  pointer-events: none;
}

.address-content {
  flex: 1;
  min-width: 0;
  width: 100%;
}

.address-content :deep(.address-details),
.address-content :deep(.civic-row),
.address-content :deep(.address-contact) {
  width: 100%;
}

/* Add Address Form */
.add-address-form {
  margin-top: var(--md-spacing-md);
  padding: var(--md-spacing-md);
  background: rgba(46, 125, 50, 0.05);
  border: 2px solid rgba(46, 125, 50, 0.2);
  border-radius: var(--md-radius-md);
}

.form-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--md-spacing-md);
}

.form-header h4 {
  margin: 0;
  font-size: 1rem;
  color: rgba(0, 0, 0, 0.87);
}

.cancel-form-btn {
  width: 28px;
  height: 28px;
  border: none;
  background: transparent;
  color: rgba(0, 0, 0, 0.6);
  cursor: pointer;
  border-radius: 50%;
  font-size: 24px;
  line-height: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.cancel-form-btn:hover {
  background: rgba(0, 0, 0, 0.1);
  color: rgba(0, 0, 0, 0.87);
}

.form-group {
  margin-bottom: var(--md-spacing-md);
}

.form-group label {
  display: block;
  margin-bottom: var(--md-spacing-xs);
  font-size: 0.875rem;
  font-weight: 500;
  color: rgba(0, 0, 0, 0.7);
}

.form-input {
  width: 100%;
  padding: var(--md-spacing-sm);
  border: 1px solid rgba(0, 0, 0, 0.12);
  border-radius: var(--md-radius-sm);
  font-size: 0.875rem;
  background: var(--surface-card);
}

.form-input:focus {
  outline: none;
  border-color: var(--brand-ink);
  border-width: 2px;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--md-spacing-md);
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: var(--md-spacing-md);
}

.save-address-btn {
  padding: 10px 24px;
  background: #2E7D32;
  color: var(--text-on-brand);
  border: none;
  border-radius: var(--md-radius-md);
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.save-address-btn:hover:not(:disabled) {
  background: #1B5E20;
  transform: translateY(-1px);
}

.save-address-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.address-error {
  margin-top: var(--md-spacing-sm);
  padding: var(--md-spacing-sm);
  background: #FFEBEE;
  color: #C62828;
  border-radius: var(--md-radius-sm);
  font-size: 0.8125rem;
}

.order-notes-field {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-xs);
}

.order-notes-textarea {
  width: 100%;
  padding: var(--md-spacing-sm);
  border: 1px solid var(--md-outline);
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  font-family: var(--md-font-family);
  resize: vertical;
  min-height: 60px;
  background: var(--md-surface);
  color: var(--md-on-surface);
  transition: all 0.2s;
}

.order-notes-textarea:focus {
  outline: none;
  border-color: var(--brand-ink);
  border-width: 2px;
  box-shadow: 0 0 0 3px var(--brand-focus);
}

.order-notes-textarea::placeholder {
  color: var(--md-on-surface-variant);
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
  z-index: 2001;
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

/* Mobile Responsive Styles */
@media (max-width: 767px) {
  .modal-overlay {
    padding: 0;
    display: flex;
    flex-direction: column;
    align-items: stretch;
    justify-content: flex-start;
  }
  
  .modal-content {
    max-width: 100%;
    width: 100%;
    flex: 1 1 auto;
    min-height: 0;
    height: 100%;
    max-height: none;
    border-radius: 0;
    margin: 0;
    align-self: stretch;
    /* Single top inset for the full-screen sheet */
    box-sizing: border-box;
    padding-top: var(--app-safe-top, env(safe-area-inset-top, 0px));
    overflow: hidden;
  }

  .modal-header {
    padding: 8px 10px;
    border-radius: 0;
    position: relative;
    flex-shrink: 0;
    z-index: 2;
    background: var(--surface-card);
  }
  
  /* Remove the ::before pseudo-element on mobile - not needed with full screen modal */
  .modal-header::before {
    display: none;
  }
  
  .header-content {
    gap: 8px;
    width: 100%;
    position: relative;
    flex-wrap: nowrap;
    min-height: 36px;
  }

  .header-icon {
    display: none;
  }

  .header-text {
    gap: 0;
    min-width: 0;
  }
  
  .modal-header h2 {
    font-size: 0.9375rem;
    line-height: 1.2;
  }
  
  .order-number {
    font-size: 0.6875rem;
    line-height: 1.2;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  
  .header-status-badges {
    margin-left: 0;
    flex-shrink: 0;
    flex-wrap: nowrap;
    gap: 4px;
  }
  
  .missing-weight-badge-header,
  .payment-status-badge-header {
    font-size: 0.625rem;
    padding: 3px 6px;
    border-radius: 8px;
  }
  
  .close-btn {
    flex-shrink: 0;
    margin-left: 0;
    width: 36px;
    height: 36px;
  }
  
  .modal-body {
    padding: var(--md-spacing-sm);
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    overflow-x: hidden;
    -webkit-overflow-scrolling: touch;
  }
  
  .order-info-section,
  .order-items-section {
    padding: var(--md-spacing-sm);
    margin-bottom: var(--md-spacing-xs);
    overflow-x: hidden;
  }
  
  .section-header {
    flex-wrap: wrap;
    gap: var(--md-spacing-xs);
  }
  
  .section-header h3 {
    font-size: 0.875rem;
  }
  
  .section-header svg {
    width: 16px;
    height: 16px;
  }
  
  .add-item-btn {
    font-size: 0.75rem;
    padding: 4px 8px;
    width: 100%;
    justify-content: center;
    margin-top: var(--md-spacing-xs);
  }
  
  .info-row {
    flex-direction: column;
    gap: var(--md-spacing-sm);
  }
  
  .compact-row {
    grid-template-columns: 1fr;
    gap: var(--md-spacing-sm);
  }
  
  .info-item-order-status,
  .info-item-payment-method {
    flex-direction: column;
    align-items: flex-start;
    gap: var(--md-spacing-xs);
  }
  
  .order-status-select,
  .payment-method-select {
    max-width: 100%;
    width: 100%;
  }
  
  .payment-actions {
    flex-direction: column;
    gap: var(--md-spacing-sm);
  }
  
  .mark-paid-btn,
  .mark-unpaid-btn {
    width: 100%;
    justify-content: center;
  }
  
  .delivery-method-selector {
    flex-direction: column;
    gap: var(--md-spacing-sm);
  }
  
  .delivery-method-selector label {
    padding: var(--md-spacing-sm);
  }
  
  .address-item {
    padding: var(--md-spacing-sm);
  }
  
  .form-row {
    grid-template-columns: 1fr;
  }
  
  .order-item-row {
    flex-direction: column;
    padding: var(--md-spacing-sm);
    gap: var(--md-spacing-sm);
  }
  
  .item-meta {
    width: 100%;
    justify-content: space-between;
  }
  
  .weight-input-group {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .weight-input-group label {
    min-width: auto;
  }
  
  .weight-input {
    max-width: 100%;
    width: 100%;
  }
  
  .remove-item-btn {
    position: absolute;
    top: var(--md-spacing-sm);
    right: var(--md-spacing-sm);
  }
  
  .totals-breakdown {
    font-size: 0.875rem;
  }
  
  .total-row {
    font-size: 0.8125rem;
  }
  
  .total-label {
    font-size: 0.8125rem;
  }
  
  .total-value {
    font-size: 0.875rem;
  }
  
  .total-value-large {
    font-size: 1.5rem;
  }
  
  .adjustment-section {
    padding: var(--md-spacing-sm);
  }
  
  .adjustment-header {
    flex-direction: column;
    align-items: flex-start;
    gap: var(--md-spacing-sm);
  }
  
  .adjustment-input-wrapper {
    width: 100%;
  }
  
  .adjustment-input-inline {
    width: 100%;
  }
  
  .modal-footer {
    gap: var(--md-spacing-sm);
    padding: var(--md-spacing-sm);
    flex-shrink: 0;
    position: relative;
    background: var(--surface-card);
    border-top: 2px solid rgba(0, 0, 0, 0.08);
    padding-bottom: calc(var(--md-spacing-sm) + env(safe-area-inset-bottom));
  }

  .footer-actions {
    gap: var(--md-spacing-sm);
  }
  
  .update-order-btn,
  .complete-order-btn {
    width: auto;
    min-height: 44px;
    padding: 10px 12px;
    font-size: 0.875rem;
  }

  .btn-label-full {
    display: none;
  }

  .btn-label-short {
    display: inline;
  }
  
  .modal-overlay-inner {
    padding: 0;
  }
  
  .modal-content-inner {
    max-width: 100%;
    width: 100%;
    max-height: 90vh;
    border-radius: 16px 16px 0 0;
  }
  
  .modal-header-inner {
    padding: var(--md-spacing-sm) var(--md-spacing-md);
  }
  
  .modal-header-inner h3 {
    font-size: 1rem;
  }
  
  .modal-body-inner {
    padding: var(--md-spacing-sm);
  }
  
  .product-info-icon:hover .price-tooltip {
    left: auto;
    right: 0;
    transform: translateY(-50%);
  }
  
  .tooltip-content {
    min-width: 220px;
    max-width: 280px;
  }
  
  .tooltip-content::after {
    left: auto;
    right: 12px;
    transform: translateY(-50%) rotate(45deg);
  }
}

</style>

