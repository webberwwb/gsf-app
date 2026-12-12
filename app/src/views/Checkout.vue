<template>
  <div class="checkout-page">
    <header class="page-header">
      <button @click="$router.back()" class="back-btn">
        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M15 19l-7-7 7-7" />
        </svg>
      </button>
      <div class="header-center">
        <h1>确认订单</h1>
      </div>
      <div class="header-spacer"></div>
    </header>

    <div v-if="loading" class="loading">加载中...</div>
    <div v-else-if="error && !needsPhoneValidation && !needsWechatInfo" class="error">{{ error }}</div>
    
    <!-- Authentication Required Section -->
    <div v-else-if="needsPhoneValidation || needsWechatInfo" class="auth-required-section">
      <div class="auth-card">
        <h2 class="auth-title">完善个人信息</h2>
        <p v-if="needsPhoneValidation" class="auth-subtitle">为了完成订单，请先用手机号验证登录</p>
        <p v-else-if="needsWechatInfo" class="auth-subtitle">请完善个人信息，便于订单联系和通知</p>
        
        <!-- Phone Validation Form -->
        <div v-if="needsPhoneValidation" class="auth-form">
          <div class="form-group">
            <label class="form-label">手机号码</label>
            <input
              v-model="phone"
              type="tel"
              placeholder="例如: 4161234567"
              class="form-input"
              :disabled="otpSent || verifyingOTP"
              @input="formatPhoneInput"
            />
            <p class="form-hint">输入10位号码即可，自动添加 +1 区号</p>
          </div>
          
          <button 
            v-if="!otpSent"
            @click="sendOTP" 
            class="auth-btn primary"
            :disabled="!isPhoneValid || verifyingOTP"
          >
            发送验证码
          </button>
          
          <div v-if="otpSent" class="otp-form">
            <div class="form-group">
              <label class="form-label">验证码</label>
              <input
                v-model="otp"
                type="text"
                placeholder="请输入6位验证码"
                class="form-input"
                maxlength="6"
                :disabled="verifyingOTP"
              />
            </div>
            <button 
              @click="verifyOTP" 
              class="auth-btn primary"
              :disabled="!otp || otp.length !== 6 || verifyingOTP"
            >
              {{ verifyingOTP ? '验证中...' : '验证并继续' }}
            </button>
          </div>
        </div>
        
        <!-- WeChat Info Form -->
        <div v-else-if="needsWechatInfo" class="auth-form">
          <div class="form-group">
            <label class="form-label">姓名/昵称</label>
            <input
              v-model="nickname"
              type="text"
              placeholder="请输入您的姓名或昵称"
              class="form-input"
              :disabled="updatingWechat"
            />
          </div>
          
          <div class="form-group">
            <label class="form-label">微信号</label>
            <input
              v-model="wechat"
              type="text"
              placeholder="请输入您的微信号"
              class="form-input"
              :disabled="updatingWechat"
            />
          </div>
          
          <button 
            @click="updateWechat" 
            class="auth-btn primary"
            :disabled="!nickname || !nickname.trim() || !wechat || !wechat.trim() || updatingWechat"
          >
            {{ updatingWechat ? '保存中...' : '保存并继续' }}
          </button>
        </div>
        
        <div v-if="error" class="auth-error">{{ error }}</div>
      </div>
    </div>
    
    <!-- Checkout Content -->
    <div v-else class="checkout-content">
      <!-- Order Summary -->
      <div class="order-summary-section">
        <h3 class="section-title">订单摘要</h3>
        <div v-if="deal" class="deal-info">
          <h4>{{ deal.title }}</h4>
          <p class="deal-date">取货日期: {{ formatDate(deal.pickup_date) }}</p>
        </div>
        <div class="products-section">
          <div class="items-list">
          <OrderLineDisplay
            v-for="(item, index) in orderItems"
            :key="checkoutLineKey(item, index)"
            :item="toCheckoutLineDisplay(item)"
            class="order-item-summary"
          />
          </div>
        </div>
        <div class="order-breakdown">
          <div class="breakdown-row">
            <span class="breakdown-label">小计:</span>
            <span class="breakdown-amount">${{ calculateSubtotal() }}</span>
          </div>
          <div
            v-if="creditApplyActive"
            class="breakdown-row breakdown-row--store-credit"
          >
            <span class="breakdown-label">使用代金券</span>
            <span class="breakdown-amount breakdown-amount--credit">-${{ appliedStoreCreditLineAmount }}</span>
          </div>
          <div v-if="deliveryMethod === 'delivery'" class="breakdown-row">
            <span class="breakdown-label">运费:</span>
            <span class="breakdown-amount">{{ shippingFeeDisplay }}</span>
          </div>
          <p v-if="deliveryMethod === 'delivery' && shippingBreakdownText" class="shipping-split">
            {{ shippingBreakdownText }}
          </p>
          <div class="breakdown-row total-row">
            <span class="total-label">{{ orderTotalRowLabel }}:</span>
            <span class="total-amount">${{ calculateTotal() }}</span>
          </div>
          <div v-if="deliveryMethod === 'delivery'" class="pricing-disclaimer">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span>{{ deliveryPolicyText }}</span>
          </div>
          <div class="pricing-disclaimer">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span>最终价格以实际称重为准</span>
          </div>
        </div>
      </div>

      <div class="credit-referral-section">
        <h3 class="section-title">优惠与推荐</h3>
        <p v-if="currentUser?.referrer_is_influencer" class="referrer-bound-note">
          已使用推荐官邀请码{{ currentUser.referrer_display_name ? `（${currentUser.referrer_display_name}）` : '' }}
        </p>
        <p v-else-if="currentUser?.referrer_display_name" class="referrer-bound-note">
          已绑定邀请人：{{ currentUser.referrer_display_name }}
        </p>
        <div class="credit-referral-stack">
          <div
            v-if="showReferralInviteRow"
            :class="['delivery-option', 'credit-promo-row', { active: referralRowActive }]"
          >
            <div class="option-icon">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M21 11.25v8.25a1.5 1.5 0 01-1.5 1.5H5.25a1.5 1.5 0 01-1.5-1.5v-8.25M12 4.875A2.625 2.625 0 109.375 7.5H12m0-2.625V7.5m0-2.625A2.625 2.625 0 1114.625 7.5H12m0 0V21m-8.625-9.75h17.25c.621 0 1.125-.504 1.125-1.125V11.25c0-.621-.504-1.125-1.125-1.125H3.375c-.621 0-1.125.504-1.125 1.125v2.625c0 .621.504 1.125 1.125 1.125z" />
              </svg>
            </div>
            <div class="option-content">
              <h4>好友推荐码（选填）</h4>
              <p class="form-hint subtle">若尚未绑定过推荐人，可在此填写，并获取代金券（仅一次）</p>
              <input
                v-model="referralCodeInput"
                type="text"
                class="form-input credit-input"
                placeholder="推荐码"
                autocomplete="off"
                autocapitalize="characters"
              />
              <p v-if="referralFeedback?.kind === 'loading'" class="referral-live-msg referral-live-msg--muted">
                验证中…
              </p>
              <p v-else-if="referralFeedback?.kind === 'err'" class="referral-live-msg referral-live-msg--err">
                {{ referralFeedback.text }}
              </p>            </div>
            <div class="option-check">
              <svg
                v-if="referralRowActive"
                xmlns="http://www.w3.org/2000/svg"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                stroke-width="2"
              >
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </div>
          </div>
          <button
            v-if="currentUser"
            type="button"
            :class="[
              'delivery-option',
              'credit-promo-row',
              'credit-voucher-summary',
              'credit-voucher-toggle',
              {
                active: creditApplyActive,
                'credit-voucher-toggle--disabled': maxStoreCreditApplicable <= 0
              }
            ]"
            :aria-pressed="creditApplyActive ? 'true' : 'false'"
            :aria-disabled="maxStoreCreditApplicable <= 0 ? 'true' : 'false'"
            @click="toggleApplyStoreCredit"
          >
            <div class="option-icon">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M2.25 18.75a60.07 60.07 0 0115.797 2.101c.727.198 1.453-.342 1.453-1.096V18.75M3.75 4.5v.75A.75.75 0 003 6h-.75m0 0v-.375c0-.621.504-1.125 1.125-1.125H20.25M2.25 6v9m18-10.5v.75c0 .414.336.75.75.75h.75m-1.5-1.5h.375c.621 0 1.125.504 1.125 1.125v9.75c0 .621-.504 1.125-1.125 1.125h-.375m0 0H15M3.75 19.5h-.375A1.5 1.5 0 012.25 18V9.75a1.5 1.5 0 011.5-1.5h.375m0 0V9.75A2.25 2.25 0 015.25 7.5h13.5a2.25 2.25 0 012.25 2.25v9.75A2.25 2.25 0 0118.75 21H5.25a2.25 2.25 0 01-2.25-2.25V9.75m9 0v9.75" />
              </svg>
            </div>
            <div class="option-content">
              <h4>代金券</h4>
              <div class="credit-voucher-summary-rows">
                <p class="credit-voucher-summary-line">
                  <span class="credit-voucher-summary-label">账户余额</span>
                  <span class="credit-voucher-summary-value">${{ storeCreditBalanceDisplay }}</span>
                </p>
                <p class="credit-voucher-summary-line">
                  <span class="credit-voucher-summary-label">本单抵扣</span>
                  <span class="credit-voucher-summary-value">${{ storeCreditAppliedDisplay }}</span>
                </p>
              </div>
            </div>
            <div class="option-check">
              <svg
                v-if="creditApplyActive"
                xmlns="http://www.w3.org/2000/svg"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                stroke-width="2"
              >
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </div>
          </button>
        </div>
      </div>

      <!-- Delivery Method Selection -->
      <div class="delivery-section">
        <h3 class="section-title">取货方式</h3>
        <div class="delivery-options">
          <button 
            @click="setDeliveryMethod('pickup')" 
            :class="['delivery-option', { active: deliveryMethod === 'pickup' }]"
          >
            <div class="option-icon">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                <path stroke-linecap="round" stroke-linejoin="round" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
            </div>
            <div class="option-content">
              <h4>自取</h4>
              <p>到指定地点自取</p>
            </div>
            <div class="option-check">
              <svg v-if="deliveryMethod === 'pickup'" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </div>
          </button>

          <div
            role="button"
            tabindex="0"
            :class="['delivery-option', { active: deliveryMethod === 'delivery' }]"
            @click="setDeliveryMethod('delivery')"
            @keydown.enter.prevent="setDeliveryMethod('delivery')"
            @keydown.space.prevent="setDeliveryMethod('delivery')"
          >
            <div class="option-icon">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <div class="option-content">
              <h4>配送</h4>
              <p>配送到指定地址</p>
              <DeliveryAgreementLink @open="openDeliveryAgreement" />
            </div>
            <div class="option-check">
              <svg v-if="deliveryMethod === 'delivery'" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </div>
          </div>
        </div>

        <!-- Pickup Location Selection -->
        <div v-if="deliveryMethod === 'pickup'" class="pickup-location-selection">
          <h4 class="selection-subtitle">选择自取点</h4>
          <div class="pickup-locations">
            <div 
              @click="selectedPickupLocation = 'markham'"
              :class="['pickup-location-card', { active: selectedPickupLocation === 'markham' }]"
            >
              <div class="location-icon">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                  <path stroke-linecap="round" stroke-linejoin="round" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
              </div>
              <div class="location-content">
                <h5>Markham</h5>
                <p>Woodbine Ave & 16th Avenue</p>
              </div>
              <div class="location-check">
                <svg v-if="selectedPickupLocation === 'markham'" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
                </svg>
              </div>
            </div>
          </div>
        </div>

        <!-- Address Selection for Delivery -->
        <div v-if="deliveryMethod === 'delivery'" class="address-selection">
          <button @click="openAddressModal" class="select-address-btn">
            <div class="btn-content">
              <div class="btn-icon">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                  <path stroke-linecap="round" stroke-linejoin="round" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
              </div>
              <div class="btn-text">
                <div v-if="selectedAddress" class="selected-address-preview">
                  <div class="preview-header">
                    <span class="preview-name">{{ selectedAddress.recipient_name }}</span>
                    <span class="preview-phone">{{ selectedAddress.phone }}</span>
                  </div>
                  <div class="preview-address">
                    {{ selectedAddress.address_line1 }}, {{ selectedAddress.city }}
                  </div>
                </div>
                <div v-else class="no-address-selected">
                  <span>选择配送地址</span>
                  <span class="hint">点击选择或添加新地址</span>
                </div>
              </div>
              <div class="btn-arrow">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M9 5l7 7-7 7" />
                </svg>
              </div>
            </div>
          </button>

          <div
            class="delivery-slot-selection"
            :class="{ 'slot-highlight': slotSectionHighlight }"
          >
            <div class="selection-subtitle-row">
              <h4 class="selection-subtitle">配送时段</h4>
              <AfternoonDeliveryBadge />
            </div>
            <div class="delivery-slots">
              <button
                v-for="slot in availableTimeSlots"
                :key="slot.id"
                type="button"
                @click="!slot.disabled && (deliveryTimeSlot = slot.id)"
                :disabled="slot.disabled"
                :class="['pickup-location-card', 'delivery-slot-card', { active: deliveryTimeSlot === slot.id, disabled: slot.disabled }]"
              >
                <div class="location-content">
                  <h5>{{ slot.label }}</h5>
                  <p>{{ slot.disabled ? '该地址不支持下午配送' : slot.subtitle }}</p>
                </div>
                <div class="location-check">
                  <svg v-if="deliveryTimeSlot === slot.id && !slot.disabled" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
                  </svg>
                </div>
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Payment Method Selection -->
      <div class="payment-section">
        <h3 class="section-title">支付方式</h3>
        <div class="payment-options">
          <label 
            :class="['payment-option', { active: paymentMethod === 'cash' }]"
          >
            <input 
              type="radio" 
              name="paymentMethod" 
              value="cash" 
              v-model="paymentMethod"
              class="payment-radio"
            />
            <div class="option-icon">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M17 9V7a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2m2 4h10a2 2 0 002-2v-6a2 2 0 00-2-2H9a2 2 0 00-2 2v6a2 2 0 002 2zm7-5a2 2 0 11-4 0 2 2 0 014 0z" />
              </svg>
            </div>
            <div class="option-content">
              <h4>现金</h4>
              <p v-if="deliveryMethod === 'delivery'">配送时当面支付</p>
            </div>
            <div class="option-check">
              <svg v-if="paymentMethod === 'cash'" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </div>
          </label>

          <label 
            :class="['payment-option', { active: paymentMethod === 'etransfer' }]"
          >
            <input 
              type="radio" 
              name="paymentMethod" 
              value="etransfer" 
              v-model="paymentMethod"
              class="payment-radio"
            />
            <div class="option-icon">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z" />
              </svg>
            </div>
            <div class="option-content">
              <h4>EMT</h4>
              <p>配货称重完成后按提示完成电子转账</p>
            </div>
            <div class="option-check">
              <svg v-if="paymentMethod === 'etransfer'" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </div>
          </label>

          <label
            v-if="deliveryMethod === 'delivery'"
            :class="['payment-option', { active: paymentMethod === 'card' }]"
          >
            <input
              type="radio"
              name="paymentMethod"
              value="card"
              v-model="paymentMethod"
              class="payment-radio"
            />
            <div class="option-icon">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z" />
              </svg>
            </div>
            <div class="option-content">
              <h4>在线支付</h4>
              <p>称重后从已绑银行卡扣款</p>
            </div>
            <div class="option-check">
              <svg v-if="paymentMethod === 'card'" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </div>
          </label>
        </div>
        <div v-if="deliveryMethod === 'delivery' && paymentMethod === 'card'" class="card-bind-panel">
          <div v-if="hasCardOnFile" class="card-on-file">
            <div>
              <span class="card-on-file-label">已绑卡</span>
              <span class="card-on-file-detail">{{ savedCardLabel }}</span>
            </div>
            <div class="card-on-file-status">{{ deliveryCardStatus }}</div>
          </div>
          <div v-else class="card-on-file card-on-file--empty">
            在线支付需先绑定银行卡（信用卡或 Visa/Mastercard 借记卡）
          </div>
          <button
            type="button"
            class="bind-card-btn"
            :disabled="bindingCard"
            @click="startCardSetup"
          >
            {{ hasCardOnFile ? '更换银行卡' : '绑定银行卡' }}
          </button>
          <p class="card-privacy-note">{{ cardPrivacyNote }}</p>
          <p v-if="cardSetupError" class="card-setup-error">{{ cardSetupError }}</p>
        </div>
        <p class="payment-note">{{ paymentNote }}</p>
      </div>

      <!-- Notes Section -->
      <div class="notes-section">
        <h3 class="section-title">备注</h3>
        <textarea
          v-model="notes"
          placeholder="请输入您的特殊要求或备注（选填）"
          class="notes-input"
          rows="3"
          maxlength="1000"
        ></textarea>
        <p class="notes-hint">{{ notes.length }}/1000</p>
      </div>

      <!-- Submit Order Button -->
      <div v-if="deal && orderItems.length > 0" class="confirm-order-section">
        <div class="submit-order-hint">
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <span v-if="draftSaveError">{{ draftSaveError }}</span>
          <span v-else-if="ensuringDraft">正在保存订单…</span>
          <span v-else-if="checkoutStore.editingOrderStatus && checkoutStore.editingOrderStatus !== 'draft'">
            请核对配送、时段与支付后保存修改。
          </span>
          <span v-else>请先核对配送、时段与支付，确认后提交订单。</span>
        </div>
        <button 
          v-if="isAuthenticated"
          type="button"
          @click="confirmOrder" 
          :disabled="!canConfirm || submittingOrder"
          class="confirm-order-btn"
        >
          <span class="btn-text">{{ submitButtonLabel }}</span>
          <span class="btn-amount">{{ submitAmountLabel }}</span>
        </button>
        <button 
          v-else
          type="button"
          @click="goToLogin"
          class="confirm-order-btn login-btn"
        >
          <span class="btn-text">登陆下单</span>
          <span class="btn-amount">{{ submitAmountLabel }}</span>
        </button>
      </div>
    </div>

    <!-- Address Selection Modal -->
    <div v-if="showAddressModal" class="modal-overlay" @click="closeAddressModal">
      <div class="modal-content" @click.stop>
        <div class="modal-header">
          <h2>选择配送地址</h2>
          <button @click="closeAddressModal" class="close-btn">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div class="modal-body">
          <div v-if="addressesLoading" class="loading-addresses">加载地址中...</div>
          <div v-else-if="addresses.length === 0" class="no-addresses">
            <div class="empty-icon">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                <path stroke-linecap="round" stroke-linejoin="round" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
            </div>
            <p>您还没有添加配送地址</p>
            <button @click="openAddAddressModal" class="add-first-address-btn">添加新地址</button>
          </div>
          <div v-else class="addresses-list-modal">
            <div 
              v-for="address in addresses" 
              :key="address.id"
              @click="selectAddress(address.id)"
              :class="['address-card-modal', { active: selectedAddressId === address.id }]"
            >
              <div class="address-header">
                <span class="recipient-name">{{ address.recipient_name }}</span>
                <span class="recipient-phone">{{ address.phone }}</span>
                <span v-if="address.is_default" class="default-badge">默认</span>
              </div>
              <div class="address-details">
                <p>{{ address.address_line1 }}</p>
                <p v-if="address.address_line2">{{ address.address_line2 }}</p>
                <p>{{ address.city }}, {{ address.postal_code }}</p>
              </div>
              <div class="address-check">
                <svg v-if="selectedAddressId === address.id" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
                </svg>
              </div>
            </div>
            <button @click="openAddAddressModal" class="add-new-address-btn">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M12 4v16m8-8H4" />
              </svg>
              <span>添加新地址</span>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Add/Edit Address Form Modal -->
    <AddressForm
      :show="showAddressForm"
      :address="editingAddress"
      @close="closeAddressForm"
      @saved="handleAddressSaved"
    />
    <CardSetupModal
      :show="showCardSetup"
      :customer-name="currentUser?.nickname || currentUser?.wechat || ''"
      :customer-phone="currentUser?.phone || ''"
      @close="onCardSetupModalClose"
      @saved="onCardSaved"
    />
    <DeliveryConsentModal
      :show="showConsentModal"
      :saving="consentSaving"
      :error="consentError"
      :view-only="consentViewOnly"
      @accept="acceptDeliveryConsent"
      @cancel="cancelDeliveryConsent"
    />
  </div>
</template>

<script>
import apiClient from '../api/client'
import AddressForm from '../components/AddressForm.vue'
import CardSetupModal from '../components/CardSetupModal.vue'
import DeliveryConsentModal from '../components/DeliveryConsentModal.vue'
import DeliveryAgreementLink from '../components/DeliveryAgreementLink.vue'
import AfternoonDeliveryBadge from '../components/AfternoonDeliveryBadge.vue'
import deliveryConsentGate from '../mixins/deliveryConsentGate'
import OrderLineDisplay from '../components/OrderLineDisplay.vue'
import { useCheckoutStore } from '../stores/checkout'
import { toCheckoutLineDisplay } from '../utils/orderItemPricing'
import { useAuthStore } from '../stores/auth'
import { formatDateEST_CN } from '../utils/date'
import { useModal } from '../composables/useModal'
import { REFERRAL_BIND_DEBOUNCE_MS } from '../utils/referralLiveBind'
import {
  getUserHasCompletedOrderCached,
  invalidateReferralInviteCompletedCache
} from '../utils/referralInviteUi'
import { formatOrderMoney2 } from '../utils/orderPricing'
import { cardLabel, hasSavedCard, CARD_PRIVACY_NOTE } from '../utils/stripeCard'
import { previewShippingBreakdown, regionListedFee, regionSurchargesFrom, DEFAULT_REGION_LABEL } from '../utils/shipping'
import {
  availableDeliveryTimeSlots,
  DEFAULT_DELIVERY_TIME_SLOT,
  DELIVERY_TIME_SLOT
} from '@shared/order-pricing/deliveryTimeSlots.js'

export default {
  name: 'Checkout',
  components: {
    AddressForm,
    CardSetupModal,
    DeliveryConsentModal,
    DeliveryAgreementLink,
    AfternoonDeliveryBadge,
    OrderLineDisplay
  },
  mixins: [deliveryConsentGate],
  setup() {
    const checkoutStore = useCheckoutStore()
    const authStore = useAuthStore()
    const { success, error: showError, warning } = useModal()
    return { checkoutStore, authStore, success, showError, warning }
  },
  data() {
    return {
      loading: true,
      error: null,
      addresses: [],
      addressesLoading: false,
      showAddressModal: false,
      showAddressForm: false,
      editingAddress: null,
      // Auth flow data
      phone: '',
      otp: '',
      otpSent: false,
      verifyingOTP: false,
      nickname: '',
      wechat: '',
      updatingWechat: false,
      referralCodeInput: '',
      /** Inline messages: loading | err | ok (invite bind) */
      referralFeedback: null,
      referralBindTimer: null,
      /** User can opt out of applying store credit (when balance allows). */
      applyStoreCredit: true,
      /** null: loading / unknown; true: has completed order — hide new-user referral row */
      referralUiHadCompletedOrder: null,
      cardOnFile: null,
      bindingCard: false,
      cardSetupError: null,
      showCardSetup: false,
      cardPrivacyNote: CARD_PRIVACY_NOTE,
      submittingOrder: false,
      ensuringDraft: false,
      draftSaveError: null,
      slotSectionHighlight: false,
      slotHighlightTimer: null
    }
  },
  computed: {
    isAuthenticated() {
      return this.authStore.isAuthenticated
    },
    currentUser() {
      return this.authStore.currentUser
    },
    needsPhoneValidation() {
      return !this.isAuthenticated || !this.currentUser?.phone
    },
    needsWechatInfo() {
      return this.isAuthenticated && this.currentUser && (!this.currentUser.wechat || !this.currentUser.nickname)
    },
    isPhoneValid() {
      if (!this.phone) return false
      const digits = this.phone.replace(/\D/g, '')
      return digits.length === 10 || (digits.length >= 11 && digits.startsWith('1'))
    },
    deal() {
      return this.checkoutStore.deal
    },
    orderItems() {
      return this.checkoutStore.orderItems
    },
    paymentMethod: {
      get() {
        return this.checkoutStore.paymentMethod
      },
      set(value) {
        this.checkoutStore.setPaymentMethod(value)
      }
    },
    deliveryMethod: {
      get() {
        return this.checkoutStore.deliveryMethod
      },
      set(value) {
        this.checkoutStore.setDeliveryMethod(value)
      }
    },
    selectedPickupLocation: {
      get() {
        return this.checkoutStore.selectedPickupLocation
      },
      set(value) {
        this.checkoutStore.setPickupLocation(value)
      }
    },
    selectedAddressId: {
      get() {
        return this.checkoutStore.selectedAddressId
      },
      set(value) {
        this.checkoutStore.setAddress(value)
      }
    },
    notes: {
      get() {
        return this.checkoutStore.notes
      },
      set(value) {
        this.checkoutStore.setNotes(value)
      }
    },
    deliveryTimeSlot: {
      get() {
        return this.checkoutStore.deliveryTimeSlot
      },
      set(value) {
        this.checkoutStore.setDeliveryTimeSlot(value)
      }
    },
    availableTimeSlots() {
      return availableDeliveryTimeSlots(this.selectedAddress?.postal_code)
    },
    hasCardOnFile() {
      return hasSavedCard(this.cardOnFile) || hasSavedCard(this.currentUser)
    },
    savedCardLabel() {
      const src = this.cardOnFile || this.currentUser || {}
      return cardLabel(src.brand || src.stripe_card_brand, src.last4 || src.stripe_card_last4)
    },
    deliveryCardStatus() {
      return '称重后从该卡扣款'
    },
    paymentNote() {
      if (this.paymentMethod === 'etransfer') {
        return '配货称重完成后按提示完成电子转账'
      }
      if (this.deliveryMethod === 'delivery') {
        if (this.paymentMethod === 'card') {
          return '下单不扣款，称重后扣款。未扣款不发货'
        }
        return '配送时当面支付现金'
      }
      return '根据实际重量支付（现金或电子转账）'
    },
    submitButtonLabel() {
      if (this.submittingOrder) {
        return this.checkoutStore.editingOrderStatus && this.checkoutStore.editingOrderStatus !== 'draft'
          ? '保存中…'
          : '提交中…'
      }
      if (this.checkoutStore.editingOrderStatus && this.checkoutStore.editingOrderStatus !== 'draft') {
        return '保存修改'
      }
      return '提交订单'
    },
    canConfirm() {
      if (this.ensuringDraft || !this.checkoutStore.orderId) {
        return false
      }
      if (this.deliveryMethod === 'delivery') {
        const payOk = this.paymentMethod === 'cash' || this.paymentMethod === 'etransfer' || this.paymentMethod === 'card'
        const cardOk = this.paymentMethod !== 'card' || this.hasCardOnFile
        const slotOk = !!this.deliveryTimeSlot
        return this.selectedAddressId !== null && this.hasDeliveryConsent && payOk && cardOk && slotOk
      }
      if (this.deliveryMethod === 'pickup') {
        return this.selectedPickupLocation !== null
      }
      return true
    },
    submitAmountLabel() {
      const prefix = this.hasEstimatedTotal ? '预估' : ''
      return `${prefix}$${this.calculateTotal()}`
    },
    hasEstimatedTotal() {
      return this.checkoutStore.hasEstimatedTotal
    },
    selectedAddress() {
      if (!this.selectedAddressId) return null
      return this.addresses.find(addr => addr.id === this.selectedAddressId)
    },
    shippingFee() {
      return this.checkoutStore.shippingFee
    },
    shippingFeeDisplay() {
      if (this.shippingFee === 0) {
        return '免运费'
      }
      return `$${formatOrderMoney2(this.shippingFee)}`
    },
    shippingConfig() {
      return this.checkoutStore.shippingConfig
    },
    shippingBreakdownText() {
      if (this.deliveryMethod !== 'delivery') return ''
      const breakdown = previewShippingBreakdown({
        items: this.checkoutStore.previewLines,
        deliveryMethod: 'delivery',
        shippingConfig: this.shippingConfig,
        storeCredit: this.checkoutStore.storeCreditToApply,
        address: this.selectedAddress
      })
      if (!breakdown.surcharge) return ''
      return `跨区运费: $${formatOrderMoney2(breakdown.surcharge)}`
    },
    maxStoreCreditApplicable() {
      const bal = Number(this.currentUser?.store_credit_balance) || 0
      const t = parseFloat(this.checkoutStore.total) || 0
      return Math.min(bal, t)
    },
    storeCreditBalanceDisplay() {
      return formatOrderMoney2(this.currentUser?.store_credit_balance || 0)
    },
    /** 本单抵扣 preview: max when toggle on, else $0. */
    storeCreditAppliedDisplay() {
      if (!this.applyStoreCredit) return '0.00'
      return formatOrderMoney2(this.maxStoreCreditApplicable || 0)
    },
    referralRowActive() {
      const s =
        this.referralCodeInput != null ? String(this.referralCodeInput).trim() : ''
      return s.length > 0
    },
    /** Friend referral code field: only for users who never had a completed order */
    showReferralInviteRow() {
      const u = this.currentUser
      if (!u || u.referred_by_user_id) return false
      return this.referralUiHadCompletedOrder === false
    },
    creditApplyActive() {
      return this.applyStoreCredit && Number(this.maxStoreCreditApplicable) > 0
    },
    /** Dollar amount applied in order breakdown when toggle on. */
    appliedStoreCreditLineAmount() {
      if (!this.creditApplyActive) return '0.00'
      return formatOrderMoney2(this.maxStoreCreditApplicable || 0)
    },
    orderTotalRowLabel() {
      if (this.creditApplyActive) return '应付金额'
      return this.hasEstimatedTotal ? '预估总计' : '总计'
    },
    deliveryPolicyText() {
      const config = this.checkoutStore.shippingConfig
      if (!config || !config.tiers || config.tiers.length === 0) {
        return '团购商品价格超过$150免运费 (不计入免运的商品除外）'
      }
      
      // Get tiers sorted by threshold
      const tiers = [...config.tiers].sort((a, b) => a.threshold - b.threshold)
      
      // Build policy text in a readable format
      const parts = []
      
      for (let i = 0; i < tiers.length; i++) {
        const tier = tiers[i]
        const nextTier = i < tiers.length - 1 ? tiers[i + 1] : null
        
        if (i === 0) {
          // Base fee
          if (nextTier) {
            parts.push(`订单小计 < $${formatOrderMoney2(nextTier.threshold)}: 运费 $${formatOrderMoney2(tier.fee)}`)
          } else {
            parts.push(`运费 $${formatOrderMoney2(tier.fee)}`)
          }
        } else if (nextTier) {
          // Middle tiers
          const feeText = tier.fee === 0 ? '免运费' : `运费 $${formatOrderMoney2(tier.fee)}`
          parts.push(`$${formatOrderMoney2(tier.threshold)} ≤ 订单小计 < $${formatOrderMoney2(nextTier.threshold)}: ${feeText}`)
        } else {
          // Last tier
          const feeText = tier.fee === 0 ? '免运费' : `运费 $${formatOrderMoney2(tier.fee)}`
          parts.push(`订单小计 ≥ $${formatOrderMoney2(tier.threshold)}: ${feeText}`)
        }
      }
      
      return `运费规则: ${parts.join('; ')} (不计入免运的商品除外）。${this.regionPolicySuffix}`
    },
    regionPolicySuffix() {
      const groups = regionSurchargesFrom(this.shippingConfig)
      if (!groups.length) return ''
      const bits = [
        `${DEFAULT_REGION_LABEL} $${formatOrderMoney2(regionListedFee(this.shippingConfig, 0))}`,
        ...groups.map((group) => `${group.label} $${formatOrderMoney2(regionListedFee(this.shippingConfig, group.surcharge))}`)
      ]
      return `地区运费起步: ${bits.join('；')}。满额只免基础运费，地区差额仍收`
    }
  },
  async mounted() {
    // Load shipping config
    await this.checkoutStore.loadShippingConfig()
    
    // Load auth from storage if not already loaded
    if (!this.authStore.token) {
      this.authStore.loadFromStorage()
    }
    
    // Check authentication first
    if (!this.isAuthenticated) {
      // Try to load from storage
      await this.checkAuth()
    }

    if (this.isAuthenticated && this.currentUser?.id) {
      await this.refreshReferralInviteUiGate()
      await this.syncCardSetupReturn()
      await this.loadCardOnFile()
    }

    // If authenticated, check if we need wechat/nickname
    if (this.isAuthenticated) {
      if (this.needsWechatInfo) {
        // Pre-fill nickname if user already has one
        if (this.currentUser?.nickname) {
          this.nickname = this.currentUser.nickname
        }
        // Pre-fill wechat if user already has one
        if (this.currentUser?.wechat) {
          this.wechat = this.currentUser.wechat
        }
        this.loading = false
      } else {
        await this.loadCheckoutData()
      }
    } else {
      // Show auth form
      this.loading = false
    }
  },
  watch: {
    selectedAddress: {
      immediate: true,
      handler(address, prevAddress) {
        this.checkoutStore.setSelectedAddress(address)
        // Notify only on real address change (not initial hydrate)
        this.clampDeliveryTimeSlotToAddress({ notify: !!prevAddress })
      }
    },
    deliveryMethod(newVal) {
      if (newVal === 'delivery' && this.addresses.length === 0) {
        // Load addresses when switching to delivery mode
        this.loadAddresses()
      }
    },
    referralCodeInput() {
      this.scheduleReferralCodeLiveBind()
    },
    isAuthenticated(val) {
      if (val) {
        this.$nextTick(async () => {
          await this.refreshReferralInviteUiGate()
          this.scheduleReferralCodeLiveBind()
        })
      }
    },
    'currentUser.id'(id) {
      if (id) this.refreshReferralInviteUiGate()
    },
    creditApplyActive() {
      this.syncShippingCreditPreview()
    },
    maxStoreCreditApplicable() {
      this.syncShippingCreditPreview()
    },
    hasDeliveryConsent() {
      this.enforceDeliveryEligibility()
    }
  },
  beforeUnmount() {
    if (this.referralBindTimer) {
      clearTimeout(this.referralBindTimer)
      this.referralBindTimer = null
    }
    if (this.slotHighlightTimer) {
      clearTimeout(this.slotHighlightTimer)
      this.slotHighlightTimer = null
    }
  },
  methods: {
    clampDeliveryTimeSlotToAddress({ notify = false } = {}) {
      const afternoonDisabled = this.availableTimeSlots.some(
        (s) => s.id === DELIVERY_TIME_SLOT.AFTERNOON && s.disabled
      )
      if (this.deliveryTimeSlot !== DELIVERY_TIME_SLOT.AFTERNOON || !afternoonDisabled) {
        return false
      }
      this.deliveryTimeSlot = DEFAULT_DELIVERY_TIME_SLOT
      this.pulseSlotSectionHighlight()
      if (notify) {
        this.warning(
          '当前地址不支持下午配送（13:30-17:30），已自动改为晚间档（17:30-22:00）。请确认配送时段。',
          { title: '配送时段已调整' }
        )
      }
      return true
    },
    pulseSlotSectionHighlight() {
      this.slotSectionHighlight = true
      if (this.slotHighlightTimer) clearTimeout(this.slotHighlightTimer)
      this.slotHighlightTimer = setTimeout(() => {
        this.slotSectionHighlight = false
        this.slotHighlightTimer = null
      }, 2800)
    },
    setDeliveryMethod(method) {
      if (method === 'pickup') {
        this.stayPickupAfterGate()
        return
      }
      this.requestDelivery()
    },
    applyDeliveryAfterGate() {
      this.checkoutStore.setDeliveryMethod('delivery')
      this.loadCardOnFile()
      if (this.addresses.length === 0) {
        this.loadAddresses()
      }
    },
    stayPickupAfterGate() {
      this.checkoutStore.setDeliveryMethod('pickup')
    },
    onCardSetupModalClose() {
      this.showCardSetup = false
      this.onCardSetupClosed()
    },
    async loadCardOnFile() {
      if (!this.isAuthenticated) return
      try {
        const { data } = await apiClient.get('/payments/card')
        this.cardOnFile = data
        if (!hasSavedCard(data) && this.currentUser?.has_card_on_file) {
          await this.authStore.checkAuth()
        }
      } catch (e) {
        this.cardOnFile = this.currentUser?.has_card_on_file
          ? {
              has_card: true,
              brand: this.currentUser.stripe_card_brand,
              last4: this.currentUser.stripe_card_last4
            }
          : { has_card: false }
      }
    },
    async syncCardSetupReturn() {
      const setupIntentId = this.$route.query.setup_intent
      const redirectStatus = this.$route.query.redirect_status
      if (setupIntentId && redirectStatus === 'succeeded') {
        try {
          const { data } = await apiClient.post(`/payments/setup-intent/${setupIntentId}`)
          this.cardOnFile = data
          await this.authStore.checkAuth()
        } catch (e) {
          this.cardSetupError = e.response?.data?.error || '同步绑卡失败，请重试'
        }
      }
      const setup = this.$route.query.card_setup
      const sessionId = this.$route.query.session_id
      if (setup === 'success' && sessionId) {
        try {
          const { data } = await apiClient.get(`/payments/setup-session/${sessionId}`)
          this.cardOnFile = data
          await this.authStore.checkAuth()
        } catch (e) {
          this.cardSetupError = e.response?.data?.error || '同步绑卡失败，请重试'
        }
      } else if (setup === 'cancel') {
        this.cardSetupError = '已取消绑卡'
      }
      if (setup || setupIntentId) {
        const query = { ...this.$route.query }
        delete query.card_setup
        delete query.session_id
        delete query.setup_intent
        delete query.setup_intent_client_secret
        delete query.redirect_status
        this.$router.replace({ path: this.$route.path, query }).catch(() => {})
      }
    },
    startCardSetup() {
      this.cardSetupError = null
      this.showCardSetup = true
    },
    async onCardSaved(card) {
      this.cardOnFile = card
      this.showCardSetup = false
      try {
        await this.authStore.checkAuth()
      } catch (e) { /* card already saved */ }
      this.onCardSavedForGate()
    },
    toggleApplyStoreCredit() {
      if (this.maxStoreCreditApplicable <= 0) return
      this.applyStoreCredit = !this.applyStoreCredit
    },
    async refreshReferralInviteUiGate() {
      const u = this.currentUser
      if (!u?.id) {
        this.referralUiHadCompletedOrder = null
        return
      }
      this.referralUiHadCompletedOrder = await getUserHasCompletedOrderCached(u.id)
    },
    scheduleReferralCodeLiveBind() {
      if (this.referralBindTimer) {
        clearTimeout(this.referralBindTimer)
        this.referralBindTimer = null
      }
      const raw = this.referralCodeInput != null ? String(this.referralCodeInput).trim() : ''
      if (!raw) {
        this.referralFeedback = null
        return
      }
      if (
        !this.isAuthenticated ||
        !this.currentUser ||
        this.currentUser.referred_by_user_id ||
        !this.showReferralInviteRow
      ) {
        this.referralFeedback = null
        return
      }
      if (this.needsPhoneValidation || this.needsWechatInfo) {
        this.referralFeedback = null
        return
      }
      this.referralBindTimer = setTimeout(() => {
        this.referralBindTimer = null
        this.runReferralCodeLiveBind(raw)
      }, REFERRAL_BIND_DEBOUNCE_MS)
    },
    async runReferralCodeLiveBind(raw) {
      if (
        !this.isAuthenticated ||
        this.currentUser?.referred_by_user_id ||
        !this.showReferralInviteRow
      ) {
        return
      }
      if (this.needsPhoneValidation || this.needsWechatInfo) return
      const latest = this.referralCodeInput != null ? String(this.referralCodeInput).trim() : ''
      if (latest !== raw) return
      this.referralFeedback = { kind: 'loading' }
      try {
        const v = await apiClient.get('/referrals/validate-code', { params: { code: raw } })
        const d = v.data || {}
        if (!d.valid) {
          this.referralFeedback = { kind: 'err', text: d.message || '邀请码无效' }
          return
        }
        if ((this.referralCodeInput || '').trim() !== raw) return
        const r = await apiClient.post('/referrals/apply', { code: raw })
        if (r.data?.user) {
          this.authStore.setUser(r.data.user)
        } else {
          await this.authStore.checkAuth()
        }
        this.referralCodeInput = ''
        this.applyStoreCredit = true
        this.referralFeedback = null
      } catch (e) {
        const msg = e.response?.data?.error || e.response?.data?.message || '绑定失败'
        this.referralFeedback = { kind: 'err', text: msg }
      }
    },
    async checkAuth() {
      if (this.authStore.token) {
        const isValid = await this.authStore.checkAuth()
        return isValid
      }
      return false
    },
    async sendOTP() {
      this.error = null
      if (!this.isPhoneValid) {
        this.error = '请输入有效的手机号码'
        return
      }
      
      try {
        const response = await apiClient.post('/auth/phone/send-otp', {
          phone: this.phone,
          channel: 'sms'
        })
        
        this.otpSent = true
        if (response.data.otp) {
          await this.success(`验证码: ${response.data.otp}\n\n(开发模式)`)
        }
      } catch (error) {
        this.error = error.response?.data?.message || error.response?.data?.error || '发送验证码失败'
        console.error('OTP send error:', error)
      }
    },
    async verifyOTP() {
      if (!this.otp || this.otp.length !== 6) {
        this.error = '请输入6位验证码'
        return
      }
      
      this.verifyingOTP = true
      this.error = null
      
      try {
        await this.authStore.login(this.phone, this.otp, this.$route.query.ref || this.referralCodeInput)
        // After successful login, check if wechat/nickname is needed
        if (this.needsWechatInfo) {
          // Pre-fill nickname if user already has one
          if (this.currentUser?.nickname) {
            this.nickname = this.currentUser.nickname
          }
          // Pre-fill wechat if user already has one
          if (this.currentUser?.wechat) {
            this.wechat = this.currentUser.wechat
          }
          // Will show wechat/nickname form
        } else {
          // Proceed with checkout
          await this.loadCheckoutData()
        }
      } catch (error) {
        this.error = error.response?.data?.message || error.response?.data?.error || '验证码错误'
        console.error('OTP verification error:', error)
      } finally {
        this.verifyingOTP = false
      }
    },
    async updateWechat() {
      if (!this.nickname || !this.nickname.trim()) {
        this.error = '请输入姓名/昵称'
        return
      }
      
      if (!this.wechat || !this.wechat.trim()) {
        this.error = '请输入微信号'
        return
      }
      
      this.updatingWechat = true
      this.error = null
      
      try {
        // Update both nickname and wechat
        const response = await apiClient.put('/auth/me/wechat', {
          wechat: this.wechat.trim(),
          nickname: this.nickname.trim()
        })
        
        if (response.data.user) {
          this.authStore.setUser(response.data.user)
          // After updating, proceed with checkout
          await this.loadCheckoutData()
        }
      } catch (error) {
        this.error = error.response?.data?.message || error.response?.data?.error || '更新信息失败'
        console.error('Update wechat/nickname error:', error)
      } finally {
        this.updatingWechat = false
      }
    },
    async loadCheckoutData() {
      this.loading = true
      this.error = null
      
      try {
        // Check if we have data in the store
        if (!this.checkoutStore.deal || this.checkoutStore.orderItems.length === 0) {
          this.error = '请先在商品详情页选择商品'
          this.loading = false
          return
        }
        
        await this.authStore.checkAuth()
        await this.refreshReferralInviteUiGate()
        const qref = this.$route.query.ref
        if (qref && !this.currentUser?.referred_by_user_id && this.showReferralInviteRow) {
          this.referralCodeInput = String(qref).trim()
        } else if (!this.showReferralInviteRow) {
          this.referralCodeInput = ''
        }
        this.applyStoreCredit = this.maxStoreCreditApplicable > 0
          || Number(this.checkoutStore.storeCreditToApply) > 0
        if (this.deliveryMethod === 'delivery') {
          this.seedConsentIfExistingDelivery()
          await this.loadAddresses()
        }
        await this.ensureDraftOrder()
        this.$nextTick(() => this.scheduleReferralCodeLiveBind())
      } catch (error) {
        this.error = error.response?.data?.message || error.response?.data?.error || '加载订单信息失败'
        console.error('Failed to load checkout data:', error)
      } finally {
        this.loading = false
      }
    },
    async ensureDraftOrder() {
      if (!this.isAuthenticated || !this.deal?.id || !this.orderItems?.length) return
      if (this.checkoutStore.orderId) return
      this.ensuringDraft = true
      this.draftSaveError = null
      try {
        const response = await apiClient.post('/orders', this.checkoutStore.getDraftCreateData())
        const orderId = response.data?.order?.id
        if (orderId) {
          this.checkoutStore.setOrderId(orderId)
        } else {
          this.draftSaveError = '无法保存订单草稿'
        }
      } catch (error) {
        this.draftSaveError = error.response?.data?.error || error.response?.data?.message || '保存订单草稿失败'
        console.error('Failed to create draft order:', error)
      } finally {
        this.ensuringDraft = false
      }
    },
    async loadAddresses() {
      this.addressesLoading = true
      try {
        const response = await apiClient.get('/addresses')
        this.addresses = response.data.addresses || []
        
        // Auto-select default address if not already selected
        if (!this.selectedAddressId) {
          const defaultAddress = this.addresses.find(addr => addr.is_default)
          if (defaultAddress) {
            this.selectedAddressId = defaultAddress.id
          } else if (this.addresses.length === 1) {
            this.selectedAddressId = this.addresses[0].id
          }
        }
      } catch (error) {
        console.error('Failed to load addresses:', error)
      } finally {
        this.addressesLoading = false
      }
    },
    openAddressModal() {
      // Load addresses if not already loaded
      if (this.addresses.length === 0 && !this.addressesLoading) {
        this.loadAddresses()
      }
      this.showAddressModal = true
    },
    closeAddressModal() {
      this.showAddressModal = false
    },
    selectAddress(addressId) {
      this.selectedAddressId = addressId
      this.closeAddressModal()
    },
    openAddAddressModal() {
      this.editingAddress = null
      this.showAddressForm = true
    },
    closeAddressForm() {
      this.showAddressForm = false
      this.editingAddress = null
    },
    async handleAddressSaved() {
      await this.loadAddresses()
      this.closeAddressForm()
      // If this was the first address, select it automatically
      if (this.addresses.length === 1) {
        this.selectedAddressId = this.addresses[0].id
      }
    },
    checkoutLineKey(item, index) {
      const vid = item.variant_id == null ? '' : item.variant_id
      const cut = item.cutting ? '1' : '0'
      return `${item.product_id}:${vid}:${cut}:${index}`
    },
    toCheckoutLineDisplay(item) {
      const product = this.deal?.products?.find((p) => p.id === item.product_id)
      return toCheckoutLineDisplay(item, product)
    },
    calculateSubtotal() {
      const subtotal = this.checkoutStore.subtotal || 0
      return formatOrderMoney2(subtotal)
    },
    syncShippingCreditPreview() {
      const credit = this.creditApplyActive ? Number(this.maxStoreCreditApplicable) || 0 : 0
      this.checkoutStore.setStoreCreditToApply(credit)
    },
    calculateTotal() {
      const raw = Number(this.checkoutStore.total) || 0
      if (this.creditApplyActive) {
        const credit = Number(this.maxStoreCreditApplicable) || 0
        return formatOrderMoney2(Math.max(0, raw - credit))
      }
      return formatOrderMoney2(raw)
    },
    formatPhoneInput() {
      this.phone = this.phone.trim()
    },
    formatDate(dateString) {
      return formatDateEST_CN(dateString)
    },
    goToAddresses() {
      this.$router.push('/addresses')
    },
    goToLogin() {
      this.$router.push('/login')
    },
    async confirmOrder() {
      if (this.submittingOrder) {
        return
      }
      if (this.deliveryMethod === 'delivery' && this.paymentMethod === 'card' && !this.hasCardOnFile) {
        this.startCardSetup()
        return
      }
      if (!this.canConfirm) {
        return
      }

      // Ensure user is authenticated
      if (!this.isAuthenticated) {
        this.error = '请先完成手机验证'
        return
      }

      // Ensure we have deal and order items
      if (!this.deal || !this.deal.id) {
        this.error = '订单信息不完整，请重新选择商品'
        return
      }

      if (!this.orderItems || this.orderItems.length === 0) {
        this.error = '请至少选择一个商品'
        return
      }

      this.submittingOrder = true
      try {
        if (!this.checkoutStore.orderId) {
          await this.ensureDraftOrder()
        }
        if (!this.checkoutStore.orderId) {
          throw new Error(this.draftSaveError || '订单草稿未就绪，请重试')
        }

        const orderData = { ...this.checkoutStore.getOrderData() }
        if (orderData.delivery_method === 'delivery') {
          orderData.delivery_consent = true
        }
        const rawRef = (this.referralCodeInput || this.$route.query.ref || '').trim()
        if (this.showReferralInviteRow && !this.currentUser?.referred_by_user_id && rawRef) {
          orderData.referral_code = rawRef
        }
        let useCredit = this.applyStoreCredit ? Number(this.maxStoreCreditApplicable) || 0 : 0
        if (Number.isNaN(useCredit) || useCredit < 0) useCredit = 0
        orderData.store_credit_to_apply = formatOrderMoney2(useCredit)

        const editingStatus = this.checkoutStore.editingOrderStatus
        const isResumeSubmitted = editingStatus && editingStatus !== 'draft'
        let response
        if (isResumeSubmitted) {
          // Modify existing submitted order: items + settings in one PATCH
          orderData.items = this.checkoutStore.getItemsPayload()
          response = await apiClient.patch(`/orders/${this.checkoutStore.orderId}`, orderData)
        } else {
          response = await apiClient.post(`/orders/${this.checkoutStore.orderId}/submit`, orderData)
        }
        const isNew = !isResumeSubmitted
        
        await this.authStore.checkAuth()
        invalidateReferralInviteCompletedCache(this.currentUser?.id)

        const orderNumber = response.data.order?.order_number || null
        
        const savedOrderId = response.data.order?.id || this.checkoutStore.orderId
        try {
          if (isResumeSubmitted) {
            this.checkoutStore.clearCheckout()
            await this.success('订单已更新')
            await this.$router.push(`/orders/${savedOrderId}`)
          } else {
            await this.$router.push({
              path: '/order-result',
              query: {
                status: 'success',
                orderNumber: orderNumber,
                isNew: isNew ? 'true' : 'false'
              }
            })
            this.checkoutStore.clearCheckout()
          }
        } catch (navError) {
          console.error('Navigation failed:', navError)
          await this.success(
            isResumeSubmitted
              ? '订单已更新'
              : ('订单提交成功！订单号: ' + (orderNumber || 'N/A') + '\n\n如果页面没有自动跳转，请手动返回首页查看订单。')
          )
          this.checkoutStore.clearCheckout()
        }
      } catch (error) {
        const errorMsg = error.response?.data?.message || error.response?.data?.error || error.message || '提交订单失败'
        const errorDetails = error.response?.data?.details || null
        
        try {
          await this.$router.push({
            path: '/order-result',
            query: {
              status: 'error',
              error: errorMsg,
              errorDetails: errorDetails
            }
          })
        } catch (navError) {
          console.error('Navigation failed:', navError)
          this.submittingOrder = false
          await this.showError('订单提交失败: ' + errorMsg + '\n\n请检查网络连接后重试。')
        }
        console.error('Failed to submit order:', error)
      } finally {
        this.submittingOrder = false
      }
    }
  }
}
</script>

<style scoped>
.checkout-page {
  min-height: 100vh;
  background: var(--md-background);
  padding-bottom: calc(80px + env(safe-area-inset-bottom)); /* Space for bottom nav */
}

.page-header {
  background: linear-gradient(135deg, #F9D561 0%, #F59B34 100%);
  padding: var(--md-spacing-lg);
  box-shadow: var(--md-elevation-2);
  position: sticky;
  top: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: calc(var(--md-spacing-lg) + var(--app-safe-top, env(safe-area-inset-top, 0px)));
  padding-left: var(--md-spacing-md);
  padding-right: var(--md-spacing-md);
}

.back-btn {
  background: rgba(255, 255, 255, 0.2);
  border: none;
  padding: var(--md-spacing-xs);
  cursor: pointer;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--md-radius-sm);
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  flex-shrink: 0;
  width: 40px;
  height: 40px;
}

.back-btn:hover {
  background: rgba(255, 255, 255, 0.3);
}

.back-btn svg {
  width: 24px;
  height: 24px;
  color: white;
}

.header-spacer {
  width: 40px;
  flex-shrink: 0;
}

.header-center {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--md-spacing-sm);
}

.header-logo {
  width: 32px;
  height: 32px;
  object-fit: contain;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.15));
}

.page-header h1 {
  font-size: var(--md-headline-size);
  color: white;
  font-weight: 500;
  text-align: center;
  letter-spacing: -0.5px;
  margin: 0;
}

.loading, .error {
  text-align: center;
  padding: var(--md-spacing-xl);
  color: var(--md-on-surface-variant);
}

.error {
  color: #C62828;
}

.checkout-content {
  padding: var(--md-spacing-md);
  transition: padding-bottom 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.order-summary-section,
.credit-referral-section,
.payment-section,
.delivery-section,
.notes-section {
  background: var(--md-surface);
  border-radius: var(--md-radius-lg);
  padding: var(--md-spacing-lg);
  margin-bottom: var(--md-spacing-lg);
  box-shadow: var(--md-elevation-1);
  animation: fadeInUp 0.5s cubic-bezier(0.4, 0, 0.2, 1);
}

@keyframes fadeInUp {
  0% {
    opacity: 0;
    transform: translateY(20px);
  }
  100% {
    opacity: 1;
    transform: translateY(0);
  }
}

.order-summary-section {
  animation-delay: 0.1s;
  animation-fill-mode: both;
}

.credit-referral-section {
  animation-delay: 0.12s;
  animation-fill-mode: both;
}

.credit-referral-stack {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-md);
}

/* Same tile language as取货方式 — non-button rows (forms inside) */
.credit-promo-row {
  align-items: flex-start;
  cursor: default;
  width: 100%;
  box-sizing: border-box;
}

.credit-promo-row:active {
  transform: none;
}

.credit-referral-section .credit-promo-row .option-content {
  min-width: 0;
}

.credit-referral-section .credit-promo-row .form-input.credit-input {
  width: 100%;
  box-sizing: border-box;
  margin: 0;
  margin-top: var(--md-spacing-xs);
  padding: var(--md-spacing-sm) var(--md-spacing-md);
  border-radius: var(--md-radius-md);
  border: 2px solid var(--md-outline-variant);
  font-size: var(--md-body-size);
  background: var(--md-surface);
  color: var(--md-on-surface);
}

.credit-referral-section .credit-promo-row .form-input.credit-input:focus {
  outline: none;
  border-color: var(--md-primary);
  box-shadow: 0 0 0 3px rgba(245, 155, 52, 0.1);
}

.credit-promo-field-label {
  display: block;
  margin: 0;
  margin-top: var(--md-spacing-sm);
  margin-bottom: var(--md-spacing-xs);
  font-size: var(--md-label-size);
  font-weight: 500;
  color: var(--md-on-surface);
}

.credit-voucher-summary {
  font-family: inherit;
  text-align: left;
}

.credit-voucher-summary.credit-voucher-toggle {
  -webkit-appearance: none;
  appearance: none;
}

.credit-voucher-summary.credit-voucher-toggle:not(.credit-voucher-toggle--disabled) {
  cursor: pointer;
}

.credit-voucher-summary.credit-voucher-toggle--disabled {
  cursor: not-allowed;
  pointer-events: none;
  opacity: 0.88;
}

.credit-voucher-summary-rows {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: var(--md-spacing-xs);
}

.credit-voucher-summary-line {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: var(--md-spacing-md);
  margin: 0;
  font-size: var(--md-label-size);
  line-height: 1.35;
}

.credit-voucher-summary-label {
  color: var(--md-on-surface-variant);
  font-weight: 500;
}

.credit-voucher-summary-value {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--md-on-surface);
}

.credit-referral-section .form-hint.subtle {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  margin-top: var(--md-spacing-xs);
  margin-bottom: var(--md-spacing-sm);
}

.referrer-bound-note {
  font-size: var(--md-label-size);
  color: var(--md-primary);
  font-weight: 500;
  margin: 0 0 var(--md-spacing-sm);
  line-height: 1.4;
}

.referral-live-msg {
  margin: var(--md-spacing-sm) 0 0;
  font-size: var(--md-label-size);
  line-height: 1.4;
}

.referral-live-msg--muted {
  color: var(--md-on-surface-variant);
}

.referral-live-msg--err {
  color: #c62828;
  font-weight: 500;
}

.delivery-section {
  animation-delay: 0.15s;
  animation-fill-mode: both;
}

.payment-section {
  animation-delay: 0.2s;
  animation-fill-mode: both;
}

.notes-section {
  animation-delay: 0.25s;
  animation-fill-mode: both;
}

.notes-input {
  width: 100%;
  padding: var(--md-spacing-md);
  border: 2px solid var(--md-outline-variant);
  border-radius: var(--md-radius-md);
  background: var(--md-surface);
  font-size: var(--md-body-size);
  font-family: inherit;
  color: var(--md-on-surface);
  resize: vertical;
  min-height: 80px;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.notes-input:focus {
  outline: none;
  border-color: var(--md-primary);
  box-shadow: 0 0 0 3px rgba(245, 155, 52, 0.1);
}

.notes-input::placeholder {
  color: var(--md-on-surface-variant);
}

.notes-hint {
  margin-top: var(--md-spacing-xs);
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  text-align: right;
}

.section-title {
  font-size: var(--md-title-size);
  color: var(--md-on-surface);
  margin-bottom: var(--md-spacing-lg);
  font-weight: 500;
}

.deal-info {
  margin-bottom: var(--md-spacing-md);
  padding-bottom: var(--md-spacing-md);
  border-bottom: 1px solid var(--md-surface-variant);
}

.deal-info h4 {
  font-size: var(--md-body-size);
  font-weight: 600;
  color: var(--md-on-surface);
  margin-bottom: var(--md-spacing-xs);
}

.deal-date {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.products-section {
  transition: margin-bottom 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.items-list {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
  margin-bottom: var(--md-spacing-md);
}

.order-item-summary {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--md-spacing-sm) 0;
  animation: slideInRight 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  animation-fill-mode: both;
}

.order-item-summary:nth-child(1) { animation-delay: 0.1s; }
.order-item-summary:nth-child(2) { animation-delay: 0.15s; }
.order-item-summary:nth-child(3) { animation-delay: 0.2s; }
.order-item-summary:nth-child(4) { animation-delay: 0.25s; }
.order-item-summary:nth-child(5) { animation-delay: 0.3s; }

@keyframes slideInRight {
  0% {
    opacity: 0;
    transform: translateX(-20px);
  }
  100% {
    opacity: 1;
    transform: translateX(0);
  }
}

.item-info {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
  flex: 1;
}

.item-name {
  font-size: var(--md-body-size);
  color: var(--md-on-surface);
}

.item-quantity {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.item-price {
  font-size: var(--md-body-size);
  font-weight: 600;
  color: var(--md-primary);
}

.item-price.price-range {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.item-price.price-range {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.order-breakdown {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
  margin-top: var(--md-spacing-md);
  padding-top: var(--md-spacing-md);
  border-top: 1px solid var(--md-surface-variant);
}

.breakdown-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--md-spacing-xs) 0;
}

.breakdown-label {
  font-size: var(--md-body-size);
  color: var(--md-on-surface-variant);
  display: flex;
  align-items: center;
  gap: 4px;
}


.breakdown-amount {
  font-size: var(--md-body-size);
  font-weight: 500;
  color: var(--md-on-surface);
}

.breakdown-amount--credit {
  color: #2e7d32;
  font-weight: 600;
}

.breakdown-row.total-row {
  padding-top: var(--md-spacing-sm);
  border-top: 2px solid var(--md-primary);
  margin-top: var(--md-spacing-xs);
}

.pricing-disclaimer {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  font-size: 11px;
  color: #757575;
  padding: 8px 0 0 0;
  margin-top: 4px;
  line-height: 1.4;
}

.pricing-disclaimer svg {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
  margin-top: 1px;
  opacity: 0.7;
}

.order-total {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: var(--md-spacing-md);
  border-top: 2px solid var(--md-primary);
  margin-top: var(--md-spacing-md);
}

.total-label {
  font-size: var(--md-body-size);
  font-weight: 500;
  color: var(--md-on-surface);
}

.total-amount {
  font-size: var(--md-headline-size);
  font-weight: 600;
  color: var(--md-primary);
}

.payment-options {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-md);
}

.payment-option {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-md);
  padding: var(--md-spacing-md);
  border: 2px solid var(--md-outline-variant);
  border-radius: var(--md-radius-md);
  background: var(--md-surface);
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  text-align: left;
  position: relative;
  overflow: hidden;
}

.payment-radio {
  position: absolute;
  opacity: 0;
  pointer-events: none;
}

.payment-option::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(245, 155, 52, 0.1), transparent);
  transition: left 0.5s cubic-bezier(0.4, 0, 0.2, 1);
}

.payment-option:hover::before {
  left: 100%;
}

.payment-option:hover {
  border-color: var(--md-primary);
  background: var(--md-surface-variant);
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
}

.payment-option.active {
  border-color: var(--md-primary);
  background: rgba(245, 155, 52, 0.05);
  box-shadow: 0 4px 12px rgba(245, 155, 52, 0.2);
  animation: optionSelect 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.payment-option.disabled {
  opacity: 0.5;
  cursor: not-allowed;
  pointer-events: none;
}

.payment-option input:disabled {
  cursor: not-allowed;
}

.payment-note {
  margin-top: var(--md-spacing-md);
  padding-top: var(--md-spacing-md);
  border-top: 1px solid var(--md-surface-variant);
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  text-align: center;
  font-style: italic;
}

.delivery-payment {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.delivery-payment .selection-subtitle {
  margin: 4px 0 0;
}

.card-bind-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-top: 12px;
}

.card-on-file {
  padding: 12px 14px;
  border-radius: 12px;
  background: rgba(245, 155, 52, 0.08);
  border: 1px solid rgba(245, 155, 52, 0.25);
  font-size: 0.9375rem;
}

.card-on-file--empty {
  background: var(--md-surface-variant);
  border-color: transparent;
  color: var(--md-on-surface-variant);
}

.card-on-file-label {
  font-weight: 600;
  margin-right: 8px;
}

.card-on-file-status {
  margin-top: 6px;
  font-size: 0.8125rem;
  color: var(--md-on-surface-variant);
}

.bind-card-btn {
  padding: 12px 16px;
  border: none;
  border-radius: 12px;
  background: var(--md-primary);
  color: #fff;
  font-weight: 600;
  font-size: 0.9375rem;
}

.bind-card-btn:disabled {
  opacity: 0.6;
}

.card-privacy-note {
  margin: 8px 0 0;
  font-size: 0.75rem;
  line-height: 1.45;
  color: var(--md-on-surface-variant);
}

.card-setup-error {
  margin: 0;
  color: #c62828;
  font-size: 0.8125rem;
}

.delivery-options {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-md);
}

.delivery-option {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-md);
  padding: var(--md-spacing-md);
  border: 2px solid var(--md-outline-variant);
  border-radius: var(--md-radius-md);
  background: var(--md-surface);
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  text-align: left;
  position: relative;
  overflow: hidden;
}

.delivery-option::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(245, 155, 52, 0.1), transparent);
  transition: left 0.5s cubic-bezier(0.4, 0, 0.2, 1);
}

.delivery-option:hover::before {
  left: 100%;
}

.delivery-option:hover {
  border-color: var(--md-primary);
  background: var(--md-surface-variant);
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
}

.delivery-option.active {
  border-color: var(--md-primary);
  background: rgba(245, 155, 52, 0.05);
  box-shadow: 0 4px 12px rgba(245, 155, 52, 0.2);
  animation: optionSelect 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes optionSelect {
  0% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.02);
  }
  100% {
    transform: scale(1);
  }
}

.option-icon {
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  color: var(--md-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.delivery-option:hover .option-icon {
  transform: scale(1.1) rotate(5deg);
}

.delivery-option.active .option-icon {
  animation: iconPulse 0.6s cubic-bezier(0.4, 0, 0.2, 1);
}

.option-icon svg {
  width: 24px;
  height: 24px;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.delivery-option.active .option-icon svg {
  filter: drop-shadow(0 2px 4px rgba(245, 155, 52, 0.3));
}

@keyframes iconPulse {
  0% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.15) rotate(-5deg);
  }
  100% {
    transform: scale(1);
  }
}

.option-content {
  flex: 1;
}

.option-content h4 {
  font-size: var(--md-body-size);
  font-weight: 600;
  color: var(--md-on-surface);
  margin-bottom: var(--md-spacing-xs);
}

.option-content p {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  margin: 0;
}

.option-check {
  width: 24px;
  height: 24px;
  flex-shrink: 0;
  color: var(--md-primary);
  display: flex;
  align-items: center;
  justify-content: center;
}

.option-check svg {
  width: 20px;
  height: 20px;
  animation: checkmarkPop 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes checkmarkPop {
  0% {
    transform: scale(0) rotate(-180deg);
    opacity: 0;
  }
  50% {
    transform: scale(1.2) rotate(10deg);
  }
  100% {
    transform: scale(1) rotate(0deg);
    opacity: 1;
  }
}

/* Pickup Location Selection */
.pickup-location-selection {
  margin-top: var(--md-spacing-lg);
  padding-top: var(--md-spacing-lg);
  border-top: 1px solid var(--md-surface-variant);
}

.delivery-slot-selection {
  margin-top: var(--md-spacing-lg);
  padding-top: var(--md-spacing-lg);
  border-top: 1px solid var(--md-surface-variant);
  border-radius: var(--md-radius-md);
  transition: box-shadow 0.3s ease, background 0.3s ease;
}

.delivery-slot-selection.slot-highlight {
  animation: slotSectionPulse 2.6s ease;
  background: rgba(245, 155, 52, 0.08);
  box-shadow: 0 0 0 2px rgba(245, 155, 52, 0.45);
}

@keyframes slotSectionPulse {
  0%, 100% { box-shadow: 0 0 0 2px rgba(245, 155, 52, 0.25); }
  30%, 60% { box-shadow: 0 0 0 3px rgba(245, 155, 52, 0.55); }
}

.selection-subtitle-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: var(--md-spacing-md);
}

.selection-subtitle-row .selection-subtitle {
  margin-bottom: 0;
}

.delivery-slots {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-md);
}

.delivery-slot-card {
  width: 100%;
  text-align: left;
}

.pickup-location-card.disabled {
  opacity: 0.5;
  cursor: not-allowed;
  pointer-events: none;
}

.selection-subtitle {
  font-size: var(--md-body-size);
  font-weight: 500;
  color: var(--md-on-surface);
  margin-bottom: var(--md-spacing-md);
}

.pickup-locations {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-md);
}

.pickup-location-card {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-md);
  padding: var(--md-spacing-md);
  border: 2px solid var(--md-outline-variant);
  border-radius: var(--md-radius-md);
  background: var(--md-surface);
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
  min-height: 72px;
}

.pickup-location-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(245, 155, 52, 0.1), transparent);
  transition: left 0.5s cubic-bezier(0.4, 0, 0.2, 1);
}

.pickup-location-card:hover::before {
  left: 100%;
}

.pickup-location-card:hover {
  border-color: var(--md-primary);
  background: var(--md-surface-variant);
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
}

.pickup-location-card.active {
  border-color: var(--md-primary);
  background: rgba(245, 155, 52, 0.05);
  box-shadow: 0 4px 12px rgba(245, 155, 52, 0.2);
  animation: locationSelect 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes locationSelect {
  0% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.02);
  }
  100% {
    transform: scale(1);
  }
}

.location-icon {
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  color: var(--md-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.pickup-location-card:hover .location-icon {
  transform: scale(1.1);
}

.pickup-location-card.active .location-icon {
  animation: iconBounce 0.6s cubic-bezier(0.4, 0, 0.2, 1);
}

@keyframes iconBounce {
  0% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.2) translateY(-4px);
  }
  100% {
    transform: scale(1);
  }
}

.location-icon svg {
  width: 24px;
  height: 24px;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.pickup-location-card.active .location-icon svg {
  filter: drop-shadow(0 2px 4px rgba(245, 155, 52, 0.3));
}

.location-content {
  flex: 1;
}

.location-content h5 {
  font-size: var(--md-body-size);
  font-weight: 600;
  color: var(--md-on-surface);
  margin: 0 0 var(--md-spacing-xs) 0;
}

.location-content p {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  margin: 0;
  line-height: 1.4;
}

.location-check {
  width: 28px;
  height: 28px;
  flex-shrink: 0;
  color: var(--md-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(245, 155, 52, 0.1);
  border-radius: 50%;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.pickup-location-card.active .location-check {
  background: rgba(245, 155, 52, 0.2);
  animation: checkmarkCircle 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.location-check svg {
  width: 20px;
  height: 20px;
  animation: checkmarkPop 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.shipping-split {
  margin: 0 0 var(--md-spacing-sm);
  font-size: 12px;
  color: var(--md-on-surface-variant);
}
.zone-map-block {
  margin-top: var(--md-spacing-md);
}
.zone-toggle {
  width: 100%;
  margin-bottom: var(--md-spacing-sm);
  padding: 8px 12px;
  border: none;
  background: transparent;
  color: var(--md-primary);
  font-weight: 500;
  cursor: pointer;
}
.locate-warn {
  margin: 8px 0 0;
  font-size: 13px;
  color: #c62828;
}

/* Address Selection */
.address-selection {
  margin-top: var(--md-spacing-lg);
  padding-top: var(--md-spacing-lg);
  border-top: 1px solid var(--md-surface-variant);
}

.select-address-btn {
  width: 100%;
  background: var(--md-surface);
  border: 2px solid var(--md-outline-variant);
  border-radius: var(--md-radius-md);
  padding: var(--md-spacing-md);
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.select-address-btn:hover {
  border-color: var(--md-primary);
  background: var(--md-surface-variant);
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
}

.btn-content {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-md);
}

.btn-icon {
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  color: var(--md-primary);
  display: flex;
  align-items: center;
  justify-content: center;
}

.btn-icon svg {
  width: 24px;
  height: 24px;
}

.btn-text {
  flex: 1;
  text-align: left;
}

.selected-address-preview .preview-header {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
  margin-bottom: var(--md-spacing-xs);
}

.preview-name {
  font-size: var(--md-body-size);
  font-weight: 600;
  color: var(--md-on-surface);
}

.preview-phone {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.preview-address {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  line-height: 1.4;
}

.no-address-selected {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.no-address-selected span:first-child {
  font-size: var(--md-body-size);
  font-weight: 500;
  color: var(--md-on-surface);
}

.no-address-selected .hint {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.btn-arrow {
  width: 24px;
  height: 24px;
  flex-shrink: 0;
  color: var(--md-on-surface-variant);
  display: flex;
  align-items: center;
  justify-content: center;
}

.btn-arrow svg {
  width: 20px;
  height: 20px;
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
  align-items: flex-end;
  justify-content: center;
  z-index: 1000;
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
  border-radius: var(--md-radius-lg) var(--md-radius-lg) 0 0;
  width: 100%;
  max-width: 600px;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
  animation: slideUp 0.3s ease-out;
  box-shadow: 0 -4px 16px rgba(0, 0, 0, 0.2);
}

@keyframes slideUp {
  from {
    transform: translateY(100%);
  }
  to {
    transform: translateY(0);
  }
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--md-spacing-lg);
  border-bottom: 1px solid var(--md-outline-variant);
  flex-shrink: 0;
}

.modal-header h2 {
  font-size: var(--md-title-size);
  color: var(--md-on-surface);
  font-weight: 500;
  margin: 0;
}

.close-btn {
  background: transparent;
  border: none;
  padding: var(--md-spacing-xs);
  cursor: pointer;
  color: var(--md-on-surface-variant);
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--md-radius-sm);
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  width: 32px;
  height: 32px;
}

.close-btn:hover {
  background: var(--md-surface-variant);
  color: var(--md-on-surface);
}

.close-btn svg {
  width: 24px;
  height: 24px;
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: var(--md-spacing-lg);
}

.loading-addresses,
.no-addresses {
  text-align: center;
  padding: var(--md-spacing-xl);
  color: var(--md-on-surface-variant);
}

.no-addresses {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--md-spacing-md);
}

.empty-icon {
  width: 64px;
  height: 64px;
  color: var(--md-on-surface-variant);
  opacity: 0.5;
}

.empty-icon svg {
  width: 100%;
  height: 100%;
}

.add-first-address-btn {
  padding: var(--md-spacing-md) var(--md-spacing-lg);
  background: var(--md-primary);
  color: white;
  border: none;
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  min-height: 44px;
}

.add-first-address-btn:hover {
  background: var(--md-primary);
  box-shadow: var(--md-elevation-2);
}

.addresses-list-modal {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-md);
}

.address-card-modal {
  position: relative;
  padding: var(--md-spacing-md);
  padding-right: 48px;
  border: 2px solid var(--md-outline-variant);
  border-radius: var(--md-radius-md);
  background: var(--md-surface);
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  min-height: 80px;
}

.address-card-modal:hover {
  border-color: var(--md-primary);
  transform: translateX(4px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.address-card-modal.active {
  border-color: var(--md-primary);
  background: rgba(245, 155, 52, 0.05);
  box-shadow: 0 4px 12px rgba(245, 155, 52, 0.2);
}

.address-header {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
  margin-bottom: var(--md-spacing-xs);
  flex-wrap: wrap;
}

.recipient-name {
  font-size: var(--md-body-size);
  font-weight: 600;
  color: var(--md-on-surface);
}

.recipient-phone {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.default-badge {
  padding: 0.125rem 0.5rem;
  background: var(--md-primary);
  color: white;
  border-radius: var(--md-radius-xl);
  font-size: var(--md-label-size);
  font-weight: 500;
}

.address-details {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  line-height: 1.5;
}

.address-details p {
  margin: 0;
  margin-bottom: var(--md-spacing-xs);
}

.address-details p:last-child {
  margin-bottom: 0;
}

.address-check {
  position: absolute;
  top: var(--md-spacing-md);
  right: var(--md-spacing-md);
  width: 28px;
  height: 28px;
  color: var(--md-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(245, 155, 52, 0.1);
  border-radius: 50%;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.address-card-modal.active .address-check {
  background: rgba(245, 155, 52, 0.2);
  animation: checkmarkCircle 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.address-check svg {
  width: 20px;
  height: 20px;
  animation: checkmarkPop 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes checkmarkCircle {
  0% {
    transform: scale(0);
    opacity: 0;
  }
  50% {
    transform: scale(1.2);
  }
  100% {
    transform: scale(1);
    opacity: 1;
  }
}

.add-new-address-btn {
  width: 100%;
  padding: var(--md-spacing-md);
  background: transparent;
  color: var(--md-primary);
  border: 2px dashed var(--md-primary);
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--md-spacing-sm);
  min-height: 56px;
}

.add-new-address-btn:hover {
  background: rgba(245, 155, 52, 0.1);
  border-style: solid;
}

.add-new-address-btn svg {
  width: 20px;
  height: 20px;
}

/* Confirm Order Section */
.confirm-order-section {
  padding: 0;
  margin-top: var(--md-spacing-lg);
}

.submit-order-hint {
  display: flex;
  align-items: flex-start;
  justify-content: flex-start;
  width: 100%;
  box-sizing: border-box;
  gap: 8px;
  text-align: left;
  font-size: var(--md-label-size);
  line-height: 1.45;
  color: #9A5B00;
  background: rgba(255, 152, 0, 0.12);
  border: 1px solid rgba(255, 152, 0, 0.35);
  border-radius: var(--md-radius-md);
  padding: 10px 12px;
  margin: 0 0 var(--md-spacing-sm);
}

.submit-order-hint svg {
  width: 18px;
  height: 18px;
  flex-shrink: 0;
  margin-top: 1px;
}

.confirm-order-btn {
  width: 100%;
  padding: var(--md-spacing-lg) var(--md-spacing-md);
  background: linear-gradient(135deg, #F9D561 0%, #F59B34 100%);
  color: white;
  border: none;
  border-radius: var(--md-radius-lg);
  font-size: var(--md-body-size);
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: var(--md-elevation-2);
  position: relative;
  overflow: hidden;
  min-height: 56px;
}

.confirm-order-btn::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  width: 0;
  height: 0;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.3);
  transform: translate(-50%, -50%);
  transition: width 0.6s, height 0.6s;
}

.confirm-order-btn:not(:disabled):hover::before {
  width: 500px;
  height: 500px;
}

.confirm-order-btn:not(:disabled):hover {
  transform: translateY(-2px);
  box-shadow: var(--md-elevation-4);
}

.confirm-order-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  background: var(--md-surface-variant);
  color: var(--md-on-surface-variant);
}

.confirm-order-btn:not(:disabled):active {
  transform: translateY(0);
  box-shadow: var(--md-elevation-2);
}

.btn-text {
  font-size: var(--md-title-size);
  position: relative;
  z-index: 1;
}

.btn-amount {
  font-size: var(--md-headline-size);
  font-weight: 700;
  position: relative;
  z-index: 1;
}

.estimate-note {
  text-align: center;
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  margin-top: var(--md-spacing-sm);
  font-style: italic;
}

@media (max-width: 480px) {
  .btn-text {
    font-size: var(--md-body-size);
  }
  
  .btn-amount {
    font-size: var(--md-title-size);
  }
}

/* Auth Required Section Styles */
.auth-required-section {
  padding: var(--md-spacing-xl) var(--md-spacing-md);
  display: flex;
  justify-content: center;
  align-items: flex-start;
  min-height: calc(100vh - 200px);
}

.auth-card {
  background: var(--md-surface);
  border-radius: var(--md-radius-lg);
  padding: var(--md-spacing-xl);
  max-width: 500px;
  width: 100%;
  box-shadow: var(--md-elevation-3);
}

.auth-title {
  font-size: var(--md-headline-size);
  color: var(--md-on-surface);
  margin-bottom: var(--md-spacing-sm);
  font-weight: 500;
  text-align: center;
}

.auth-subtitle {
  font-size: var(--md-body-size);
  color: var(--md-on-surface-variant);
  margin-bottom: var(--md-spacing-xl);
  text-align: center;
  line-height: 1.5;
}

.auth-form {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-lg);
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-xs);
}

.form-label {
  font-size: var(--md-body-size);
  color: var(--md-on-surface);
  font-weight: 500;
}

.form-input {
  width: 100%;
  padding: 0.875rem;
  border: 1px solid var(--md-outline);
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  margin-bottom: var(--md-spacing-sm);
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  background: var(--md-surface);
  color: var(--md-on-surface);
  font-family: var(--md-font-family);
}

.form-input:hover {
  border-color: var(--md-outline);
}

.form-input:focus {
  outline: none;
  border-color: var(--md-primary);
  border-width: 2px;
  box-shadow: 0 0 0 4px rgba(245, 155, 52, 0.12);
}

.form-input:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  background: #F5F5F5;
}

.form-hint {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  margin-top: var(--md-spacing-xs);
}

.otp-form {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-md);
  padding-top: var(--md-spacing-md);
  border-top: 1px solid var(--md-surface-variant);
}

.auth-btn {
  width: 100%;
  padding: var(--md-spacing-md) var(--md-spacing-lg);
  border: none;
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.auth-btn.primary {
  background: linear-gradient(135deg, #F9D561 0%, #F59B34 100%);
  color: white;
  box-shadow: var(--md-elevation-2);
}

.auth-btn.primary:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: var(--md-elevation-4);
}

.auth-btn.primary:active:not(:disabled) {
  transform: translateY(0);
  box-shadow: var(--md-elevation-2);
}

.auth-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.auth-error {
  background: #FFEBEE;
  color: #C62828;
  padding: var(--md-spacing-md);
  border-radius: var(--md-radius-md);
  font-size: var(--md-label-size);
  font-weight: 500;
  margin-top: var(--md-spacing-md);
  border-left: 4px solid #C62828;
}
</style>

