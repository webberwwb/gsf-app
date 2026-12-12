<template>
  <div class="order-detail-page">
    <header class="page-header">
      <button @click="$router.back()" class="back-btn">
        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M15 19l-7-7 7-7" />
        </svg>
      </button>
      <div class="header-center">
        <h1>订单详情</h1>
      </div>
      <div class="header-spacer"></div>
    </header>

    <div v-if="loading" class="loading">加载中...</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else-if="order && deal" class="order-content">
      <!-- Order Info Section -->
      <div class="order-info-section">
        <div class="order-header-info">
          <div class="order-number">订单号: {{ order.order_number }}</div>
          <span :class="['status-badge', getStatusClass(order.status)]">
            {{ getStatusLabel(order.status) }}
          </span>
        </div>
        <div class="order-date">创建时间: {{ formatDate(order.created_at) }}</div>
        <div class="payment-status-rows">
          <div class="payment-status-row">
            <span class="payment-status-label">支付状态</span>
            <span :class="['payment-badge', paymentDisplayClass]">{{ paymentDisplay.label }}</span>
          </div>
          <div v-if="displayCardLabel" class="payment-status-row">
            <span class="payment-status-label">绑定的卡</span>
            <span class="bound-card">{{ displayCardLabel }}</span>
          </div>
        </div>
        <div v-if="showPayAgain" class="pay-again-banner">
          <p>信用卡扣款失败{{ order.stripe_last_error ? `：${order.stripe_last_error}` : '' }}</p>
          <button type="button" class="pay-again-btn" @click="goPayAgain">去付款</button>
        </div>
      </div>

      <!-- Group Deal Info Section -->
      <div class="deal-info-section">
        <div class="deal-header">
          <h2>{{ deal.title }}</h2>
          <span :class="['deal-badge', deal.status]">
            {{ getDealStatusLabel(deal.status) }}
          </span>
        </div>
        <p v-if="deal.description" class="deal-description">{{ deal.description }}</p>
        
        <div class="deal-dates">
          <div class="date-row">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" class="date-icon">
              <path stroke-linecap="round" stroke-linejoin="round" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
            <div class="date-info">
              <span class="date-label">截单时间</span>
              <span class="date-value">{{ formatDateTime(deal.order_end_date) }}</span>
            </div>
          </div>
          <div class="date-row">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" class="date-icon">
              <path stroke-linecap="round" stroke-linejoin="round" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
            </svg>
            <div class="date-info">
              <span class="date-label">取货时间</span>
              <span class="date-value">{{ formatPickupDate(deal.pickup_date) }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Products Section -->
      <div v-if="!isOrderCompleted" class="products-section">
        <h3 class="section-title">商品选择</h3>
        <div v-if="hasUnavailableItems" class="unavailable-banner">
          部分商品无货，请确认是否接受替代品
        </div>

        <div v-if="deal.products && deal.products.length === 0" class="empty-products">
          <p>暂无商品</p>
        </div>
        <div v-else class="products-list">
          <div
            v-for="product in deal.products"
            :key="product.id"
            class="product-item"
          >
            <div class="product-image" @click="openProductModal(product)">
              <ProductThumb
                v-if="getProductImage(product)"
                :key="getProductImage(product)"
                :src="getProductImage(product)"
                :alt="product.name"
              />
              <div v-else class="image-placeholder">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
                </svg>
              </div>
              <div v-if="isOutOfStock(product)" class="sold-out-badge">
                已售罄
              </div>
            </div>
            <div class="product-details">
              <div class="product-name-row">
                <h4 class="product-name" @click="openProductModal(product)">{{ product.name }}</h4>
                <span v-if="product.is_discount" class="discount-product-badge">折扣</span>
                <span v-if="product.counts_toward_free_shipping === false" class="shipping-excluded-badge">
                  不计入免运
                </span>
              </div>
              <p v-if="product.description" class="product-description-preview" @click="openProductModal(product)">
                {{ product.description.length > 80 ? product.description.substring(0, 80) + '...' : product.description }}
              </p>
              
              <!-- Price Display -->
              <div class="product-price">
                <span class="price-label">团购价:</span>
                <span v-if="product.pricing_type === 'bundled_weight'" class="price-value" :class="{ 'is-sale': isOnSale(pricedProduct(product)) }">
                  <template v-if="getOrderItemForProduct(product) && getOrderItemForProduct(product).final_weight">
                    ${{ moneyPlain(parseFloat(paidUnitRate(pricedProduct(product)) || 0) * parseFloat(getOrderItemForProduct(product).final_weight)) }}
                  </template>
                  <template v-else>
                    ${{ moneyPlain(paidUnitRate(pricedProduct(product))) }}/lb
                  </template>
                </span>
                <span v-else-if="product.pricing_type === 'weight_range' || product.pricing_type === 'unit_weight'" class="price-value price-range" :class="{ 'is-sale': isOnSale(pricedProduct(product)) }">
                  {{ formatPriceRange(pricedProduct(product)) }}
                </span>
                <span v-else class="price-value" :class="{ 'is-sale': isOnSale(pricedProduct(product)) }">${{ formatPrice(pricedProduct(product)) }}</span>
                <span v-if="compareAt(pricedProduct(product))" class="original-price">{{ compareAt(pricedProduct(product)) }}</span>
              </div>
              <p v-if="priceNoticeFor(product)" class="order-price-notice" :class="priceNoticeClass(product)">
                {{ priceNoticeFor(product) }}
                <span v-if="catalogCompareFor(product)">现价 ${{ catalogCompareFor(product) }}</span>
              </p>
              <div v-if="quantityBreakHint(product)" class="qty-break-hint">{{ quantityBreakHint(product) }}</div>

              <div v-if="showStockInfo(product)" class="stock-info" :class="{ 'out-of-stock': isOutOfStock(product), 'at-limit': isAtStockLimit(product) && !isOutOfStock(product) }">
                <span v-if="isOutOfStock(product)">缺货</span>
                <span v-else-if="isAtStockLimit(product)">已达库存上限（{{ product.deal_stock_limit }} 件）</span>
                <span v-else>库存: {{ product.deal_stock_limit }} 件</span>
              </div>
            </div>

              <!-- Product Selection Controls -->
              <div class="product-selection" :class="{ 'disabled': !canEditProducts || isOrderCompleted }">
                <ProductDetailsSection
                  v-if="(product.variants || []).length || product.substitute_enabled || product.substitute?.enabled"
                  :product="product"
                  :product-id="product.id"
                  :variants="product.variants || []"
                  :substitute="product.substitute_enabled || product.substitute?.enabled
                    ? (product.substitute || {
                        name: product.substitute_name,
                        description: product.substitute_description,
                        images: product.substitute_images,
                        pricing_type: product.pricing_type,
                        pricing_data: product.substitute?.pricing_data,
                        price: product.substitute_price
                      })
                    : null"
                  :variant-id="getSelection(product).variant_id"
                  :variant-quantities="getSelection(product).variant_quantities || {}"
                  :accept-substitute="getSelection(product).accept_substitute"
                  :quantity="getQuantity(product)"
                  :cutting-qty="getSelection(product).cutting_qty || 0"
                  :cutting-quantities="getSelection(product).cutting_quantities || {}"
                  :disabled="!canEditProducts || isOrderCompleted"
                  @update:accept-substitute="(v) => setAcceptSubstitute(product, v)"
                  @change-variant-qty="(variantId, qty) => setVariantQuantity(product, variantId, qty)"
                  @change-cutting-part="(part) => setCuttingPart(product, part)"
                />
                <div v-if="showCuttingQuantityControls(product)" class="selection-controls">
                  <div class="quantity-control">
                    <label>切分:<span v-if="cuttingFeeOf(product)" class="qty-extra">{{ cuttingFeeOf(product) }}</span></label>
                    <button @click="setCuttingPart(product, { cutting: true, qty: cuttingQtyOf(product) - 1 })" :disabled="cuttingQtyOf(product) === 0 || !canEditProducts || isOrderCompleted" class="qty-btn">-</button>
                    <input
                      type="number"
                      :value="cuttingQtyOf(product)"
                      @input="setCuttingPart(product, { cutting: true, qty: $event.target.value })"
                      min="0"
                      :disabled="!canEditProducts || isOrderCompleted"
                      class="qty-input"
                    />
                    <button @click="setCuttingPart(product, { cutting: true, qty: cuttingQtyOf(product) + 1 })" :disabled="!canEditProducts || isOutOfStock(product) || isOrderCompleted" class="qty-btn" :class="{ 'at-limit': isAtStockLimit(product) }">+</button>
                  </div>
                  <div class="quantity-control">
                    <label>不切分:</label>
                    <button @click="setCuttingPart(product, { cutting: false, qty: uncutQtyOf(product) - 1 })" :disabled="uncutQtyOf(product) === 0 || !canEditProducts || isOrderCompleted" class="qty-btn">-</button>
                    <input
                      type="number"
                      :value="uncutQtyOf(product)"
                      @input="setCuttingPart(product, { cutting: false, qty: $event.target.value })"
                      min="0"
                      :disabled="!canEditProducts || isOrderCompleted"
                      class="qty-input"
                    />
                    <button @click="setCuttingPart(product, { cutting: false, qty: uncutQtyOf(product) + 1 })" :disabled="!canEditProducts || isOutOfStock(product) || isOrderCompleted" class="qty-btn" :class="{ 'at-limit': isAtStockLimit(product) }">+</button>
                  </div>
                  <p v-if="isAtStockLimit(product)" class="stock-limit-hint">已达库存上限</p>
                </div>
                <!-- Per Item Pricing -->
                <div v-if="product.pricing_type === 'per_item'" class="selection-controls">
                  <div v-if="showMainQuantityControl(product)" class="quantity-control">
                    <button @click="decreaseQuantity(product)" :disabled="getQuantity(product) === 0 || !canEditProducts || isOrderCompleted" class="qty-btn">-</button>
                    <input
                      type="number"
                      :value="getQuantity(product)"
                      @input="setQuantity(product, $event.target.value)"
                      min="0"
                      :max="product.deal_stock_limit || 999"
                      :disabled="!canEditProducts || isOrderCompleted"
                      class="qty-input"
                    />
                    <button @click="increaseQuantity(product)" :disabled="!canEditProducts || isOutOfStock(product) || isOrderCompleted" class="qty-btn" :class="{ 'at-limit': isAtStockLimit(product) }">+</button>
                  </div>
                  <div class="item-total">
                    小计: ${{ calculateItemTotal(product) }}
                  </div>
                </div>

                <!-- Weight Range Pricing -->
                <div v-else-if="product.pricing_type === 'weight_range'" class="selection-controls">
                  <div v-if="showMainQuantityControl(product)" class="quantity-control">
                    <label>数量:</label>
                    <button @click="decreaseQuantity(product)" :disabled="getQuantity(product) === 0 || !canEditProducts || isOrderCompleted" class="qty-btn">-</button>
                    <input
                      type="number"
                      :value="getQuantity(product)"
                      @input="setQuantity(product, $event.target.value)"
                      min="0"
                      :disabled="!canEditProducts || isOrderCompleted"
                      class="qty-input"
                    />
                    <button @click="increaseQuantity(product)" :disabled="!canEditProducts || isOutOfStock(product) || isOrderCompleted" class="qty-btn" :class="{ 'at-limit': isAtStockLimit(product) }">+</button>
                  </div>
                  <div class="item-total" :class="{ estimated: isProductPriceEstimated(product) }">
                    <span>{{ isProductPriceEstimated(product) ? '预估小计' : '小计' }}: ${{ calculateItemTotal(product) }}</span>
                    <div v-if="isProductPriceEstimated(product)" class="tooltip-container" @click.stop="showPriceInfo('价格基于最低重量估算，实际价格可能因实际重量而有所不同，取货时确认最终价格')">
                      <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" class="info-icon">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                    </div>
                  </div>
                </div>

                <!-- Unit Weight Pricing -->
                <div v-else-if="product.pricing_type === 'unit_weight'" class="selection-controls">
                  <div v-if="showMainQuantityControl(product)" class="quantity-control">
                    <label>数量:</label>
                    <button @click="decreaseQuantity(product)" :disabled="getQuantity(product) === 0 || !canEditProducts || isOrderCompleted" class="qty-btn">-</button>
                    <input
                      type="number"
                      :value="getQuantity(product)"
                      @input="setQuantity(product, $event.target.value)"
                      min="0"
                      :disabled="!canEditProducts || isOrderCompleted"
                      class="qty-input"
                    />
                    <button @click="increaseQuantity(product)" :disabled="!canEditProducts || isOutOfStock(product) || isOrderCompleted" class="qty-btn" :class="{ 'at-limit': isAtStockLimit(product) }">+</button>
                  </div>
                  <div class="item-total" :class="{ estimated: isProductPriceEstimated(product) }">
                    <span>{{ isProductPriceEstimated(product) ? '预估小计' : '小计' }}: ${{ calculateItemTotal(product) }}</span>
                    <div v-if="isProductPriceEstimated(product)" class="tooltip-container" @click="showPriceInfo('价格基于最低重量估算，实际价格可能因实际重量而有所不同，取货时确认最终价格')">
                      <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" class="info-icon">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                    </div>
                  </div>
                </div>

                <!-- Bundled Weight Pricing -->
                <div v-else-if="product.pricing_type === 'bundled_weight'" class="selection-controls">
                  <div v-if="showMainQuantityControl(product)" class="quantity-control">
                    <label>份数:</label>
                    <button @click="decreaseQuantity(product)" :disabled="getQuantity(product) === 0 || !canEditProducts || isOrderCompleted" class="qty-btn">-</button>
                    <input
                      type="number"
                      :value="getQuantity(product)"
                      @input="setQuantity(product, $event.target.value)"
                      min="0"
                      step="1"
                      :disabled="!canEditProducts || isOrderCompleted"
                      class="qty-input"
                    />
                    <button @click="increaseQuantity(product)" :disabled="!canEditProducts || isOutOfStock(product) || isOrderCompleted" class="qty-btn" :class="{ 'at-limit': isAtStockLimit(product) }">+</button>
                  </div>
                  <div class="package-info-wrapper">
                    <span class="package-info">(每份 {{ product.pricing_data?.min_weight || 7 }}-{{ product.pricing_data?.max_weight || 15 }}{{ product.pricing_data?.unit === 'kg' ? 'lb' : 'lb' }})</span>
                  </div>
                  <div class="item-total" :class="{ estimated: isProductPriceEstimated(product) }">
                    <span>{{ isProductPriceEstimated(product) ? '预估小计' : '小计' }}: {{ calculateBundledItemTotal(product) }}</span>
                    <div v-if="isProductPriceEstimated(product)" class="tooltip-container" @click="showPriceInfo('价格基于最低重量估算，实际价格可能因实际重量而有所不同，取货时确认最终价格')">
                      <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" class="info-icon">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                    </div>
                  </div>
                </div>
              </div>
          </div>
        </div>
        <div v-if="!canEditProducts && canEditPaymentDelivery && !isOrderCompleted" class="deal-closed-product-note">
          <span v-if="isDealClosed && order && order.status === 'confirmed'">团购已截单且订单已确认，无法修改商品</span>
          <span v-else-if="isDealClosed">团购已截单，无法修改商品</span>
          <span v-else-if="order && order.status === 'confirmed'">订单已确认，无法修改商品</span>
        </div>
      </div>

      <!-- Confirmed Order Items Section (shows actual items with weights when order is confirmed/completed) -->
      <div
        v-if="order && order.items && order.items.length > 0 && showOrderItemsSummary"
        class="confirmed-items-section"
      >
        <h3 class="section-title">订单商品明细</h3>
        <div class="confirmed-items-list">
          <OrderLineDisplay
            v-for="item in order.items"
            :key="item.id"
            :item="toOrderLineDisplay(item)"
            class="confirmed-item-row"
          />
        </div>
      </div>

      <!-- Delivery Method Selection -->
      <div class="delivery-section">
        <h3 class="section-title">配送方式</h3>
        <div class="delivery-options">
          <button 
            @click="setDeliveryMethod('pickup')"
            :class="['delivery-option', { active: deliveryMethod === 'pickup' }]"
            :disabled="!canEditPaymentDelivery"
          >
            <div class="option-icon">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                <path stroke-linecap="round" stroke-linejoin="round" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
            </div>
            <div class="option-content">
              <h4>自取</h4>
            </div>
            <div class="option-check">
              <svg v-if="deliveryMethod === 'pickup'" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            </div>
          </button>

          <div
            role="button"
            :tabindex="canEditPaymentDelivery ? 0 : -1"
            :aria-disabled="!canEditPaymentDelivery"
            :class="['delivery-option', { active: deliveryMethod === 'delivery', disabled: !canEditPaymentDelivery }]"
            @click="canEditPaymentDelivery && setDeliveryMethod('delivery')"
            @keydown.enter.prevent="canEditPaymentDelivery && setDeliveryMethod('delivery')"
            @keydown.space.prevent="canEditPaymentDelivery && setDeliveryMethod('delivery')"
          >
            <div class="option-icon">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M3 3h2l.4 2M7 13h10l4-8H5.4M7 13L5.4 5M7 13l-2.293 2.293c-.63.63-.184 1.707.707 1.707H17m0 0a2 2 0 100 4 2 2 0 000-4zm-8 2a2 2 0 11-4 0 2 2 0 014 0z" />
              </svg>
            </div>
            <div class="option-content">
              <h4>配送</h4>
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
              @click="setPickupLocation('markham')"
              :class="['pickup-location-card', { active: selectedPickupLocation === 'markham' }, { disabled: !canEditPaymentDelivery }]"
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
          <button @click="openAddressModal" class="select-address-btn" :disabled="!canEditPaymentDelivery">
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
                @click="canEditPaymentDelivery && !slot.disabled && (deliveryTimeSlot = slot.id)"
                :disabled="!canEditPaymentDelivery || slot.disabled"
                :class="['pickup-location-card', 'delivery-slot-card', { active: deliveryTimeSlot === slot.id && !slot.disabled, disabled: !canEditPaymentDelivery || slot.disabled }]"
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
        <div v-if="order.delivery_photo_url" class="delivery-photo-block">
          <button type="button" class="delivery-photo-btn" @click="viewingPhoto = order.delivery_photo_url">
            <img :src="order.delivery_photo_url" alt="送达照片" />
            <span>送达照片 · 点击查看</span>
          </button>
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
              :disabled="!canEditPaymentDelivery"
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
              :disabled="!canEditPaymentDelivery"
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
              :disabled="!canEditPaymentDelivery"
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
          <div v-if="orderCardLabel || hasCardOnFile" class="card-on-file">
            <span class="card-on-file-label">{{ paymentDisplay.label }}</span>
            <span class="card-on-file-detail">{{ orderCardLabel || savedCardLabel }}</span>
          </div>
          <div v-else class="card-on-file card-on-file--empty">
            {{ paymentDisplay.label }} · 在线支付需绑定银行卡
          </div>
          <button
            v-if="canEditPaymentDelivery"
            type="button"
            class="bind-card-btn"
            :disabled="bindingCard"
            @click="startCardSetup"
          >
            {{ hasCardOnFile ? '更换银行卡' : '绑定银行卡' }}
          </button>
          <button
            v-if="showPayAgain"
            type="button"
            class="pay-again-btn"
            @click="goPayAgain"
          >
            去付款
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
          :disabled="!canEditPaymentDelivery"
        ></textarea>
        <p class="notes-hint">{{ notes.length }}/1000</p>
      </div>

      <!-- Credit / referral (same flow as checkout; PATCH must send store_credit_to_apply) -->
      <div
        v-if="order && deal && canUpdateOrder && !isOrderCompleted && currentUser"
        class="credit-referral-section"
      >
        <h3 class="section-title">优惠与推荐</h3>
        <p v-if="currentUser?.referrer_display_name" class="referrer-bound-note">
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
              </p>
            </div>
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

      <!-- Order Summary -->
      <div v-if="order" class="order-summary-section">
        <h3 class="section-title">订单摘要</h3>
        <div class="order-breakdown">
          <div class="breakdown-row">
            <span class="breakdown-label">商品小计:</span>
            <span class="breakdown-amount">${{ formatOrderSummaryMoney(displayedSubtotal) }}</span>
          </div>
          <div
            v-if="displayedStoreCreditApplied > 0"
            class="breakdown-row breakdown-row--store-credit"
          >
            <span class="breakdown-label">代金券:</span>
            <span class="breakdown-amount breakdown-amount--credit">-${{ formatOrderSummaryMoney(displayedStoreCreditApplied) }}</span>
          </div>
          <div
            v-if="orderAdjustmentNumber(order) !== 0"
            class="breakdown-row"
          >
            <span class="breakdown-label">价格调整:</span>
            <span
              :class="[
                'breakdown-amount',
                orderAdjustmentNumber(order) >= 0 ? 'breakdown-amount--adjust-pos' : 'breakdown-amount--adjust-neg'
              ]"
            >
              {{ orderAdjustmentNumber(order) >= 0 ? '+' : '-' }}${{ formatOrderSummaryMoney(Math.abs(orderAdjustmentNumber(order))) }}
            </span>
          </div>
          <div
            v-if="previewDeliveryMethod === 'delivery'"
            class="breakdown-row"
          >
            <span class="breakdown-label">配送费:</span>
            <span class="breakdown-amount">{{ orderDetailShippingDisplay }}</span>
          </div>
          <div class="breakdown-row breakdown-row--due">
            <span class="breakdown-label">应付金额:</span>
            <span class="breakdown-amount breakdown-amount--due">${{ formatOrderSummaryMoney(displayedAmountDue) }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Update Order Button -->
    <div v-if="order && deal && canUpdateOrder" class="update-order-section">
      <div class="order-actions">
        <button @click="updateOrder" class="update-order-btn" :disabled="saving || (!hasSelectedItems() && canEditProducts)">
          {{ saving ? '保存中...' : (order.status === 'draft' ? '继续下单' : '更新订单') }}
        </button>
        <button v-if="canCancelOrder" @click="confirmCancelOrder" class="cancel-order-btn" :disabled="saving || cancelling">
          {{ cancelling ? '取消中...' : '取消订单' }}
        </button>
      </div>
    </div>

    <!-- Reactivate Order Button (for cancelled orders) -->
    <div v-if="order && deal && order.status === 'cancelled'" class="update-order-section">
      <div class="order-actions">
        <button 
          @click="reactivateOrder" 
          class="reactivate-order-btn" 
          :disabled="reactivating || isDealClosed"
        >
          {{ reactivating ? '重新激活中...' : '重新下单' }}
        </button>
        <div v-if="isDealClosed" class="deal-closed-note">
          团购已截单，无法提交订单
        </div>
      </div>
    </div>

    <!-- Product Detail Modal -->
    <ProductDetailModal
      :show="showProductModal"
      :product="selectedProduct"
      @close="closeProductModal"
    />

    <!-- Price Info Modal -->
    <Modal
      :show="showPriceInfoModal"
      type="info"
      title="价格说明"
      :message="priceInfoMessage"
      :showCancel="false"
      :icon="true"
      confirmText="知道了"
      @confirm="closePriceInfoModal"
      @close="closePriceInfoModal"
    />

    <!-- Cancel Order Confirmation Modal -->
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
          <div v-if="order" class="cancel-warning">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            <div class="warning-content">
              <h3>确认取消订单？</h3>
              <p>订单号: {{ order.order_number }}</p>
              <p class="warning-text">团购截止之前仍可恢复订单。</p>
            </div>
          </div>

          <div v-if="cancelError" class="error-message">{{ cancelError }}</div>
        </div>

        <div class="modal-footer">
          <button @click="closeCancelModal" class="cancel-btn-secondary">返回</button>
          <button @click="cancelOrder" class="confirm-cancel-btn" :disabled="cancelling">
            {{ cancelling ? '取消中...' : '确认取消' }}
          </button>
        </div>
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
            <p>暂无地址</p>
            <button @click="goToAddresses" class="add-address-btn">添加地址</button>
          </div>
          <div v-else class="addresses-list">
            <div
              v-for="address in addresses"
              :key="address.id"
              @click="selectAddress(address)"
              :class="['address-card', { active: selectedAddressId === address.id }]"
            >
              <div class="address-header">
                <span class="address-name">{{ address.recipient_name }}</span>
                <span class="address-phone">{{ address.phone }}</span>
              </div>
              <div class="address-body">
                <div class="address-line">{{ address.address_line1 }}</div>
                <div v-if="address.address_line2" class="address-line">{{ address.address_line2 }}</div>
                <div class="address-line">{{ address.city }}, {{ address.postal_code }}</div>
                <div v-if="address.delivery_instructions" class="address-instructions">
                  配送说明: {{ address.delivery_instructions }}
                </div>
              </div>
              <div class="address-check">
                <svg v-if="selectedAddressId === address.id" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
                </svg>
              </div>
            </div>
            <button @click="goToAddresses" class="add-address-btn-secondary">添加新地址</button>
          </div>
        </div>
      </div>
    </div>
    <ImageLightbox :src="viewingPhoto" @close="viewingPhoto = ''" />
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
import { useAuthStore } from '../stores/auth'
import { formatDateEST_CN, formatDateTimeEST_CN, formatPickupDateTime_CN } from '../utils/date'
import { useModal } from '../composables/useModal'
import { REFERRAL_BIND_DEBOUNCE_MS } from '../utils/referralLiveBind'
import {
  getUserHasCompletedOrderCached,
  invalidateReferralInviteCompletedCache
} from '../utils/referralInviteUi'
import {
  orderSubtotalNumber,
  orderAdjustmentNumber,
  orderShippingFeeNumber,
  orderStoreCreditAppliedNumber,
  orderAmountDueNumber,
  formatOrderMoney2,
  previewOrderTotals
} from '../utils/orderPricing'
import { fetchShippingConfig } from '../utils/shipping'
import { cardLabel, hasSavedCard, CARD_PRIVACY_NOTE, customerPaymentDisplay } from '../utils/stripeCard'
import ProductDetailModal from '../components/ProductDetailModal.vue'
import ImageLightbox from '../components/ImageLightbox.vue'
import Modal from '../components/Modal.vue'
import ProductDetailsSection from '../components/ProductDetailsSection.vue'
import { allVariantsSoldOut, variantDealStockLimit, variantStockMessage } from '../utils/variantStock'
import OrderLineDisplay from '../components/OrderLineDisplay.vue'
import CardSetupModal from '../components/CardSetupModal.vue'
import DeliveryConsentModal from '../components/DeliveryConsentModal.vue'
import DeliveryAgreementLink from '../components/DeliveryAgreementLink.vue'
import AfternoonDeliveryBadge from '../components/AfternoonDeliveryBadge.vue'
import ProductThumb from '../components/ProductThumb.vue'
import deliveryConsentGate from '../mixins/deliveryConsentGate'
import {
  estimateSelectionTotal,
  isSelectionComplete,
  getSelectionIncompleteMessage,
  toOrderLineDisplay,
  buildPreviewLinesFromSelection,
  getSelectionQuantity,
  getVariantQuantity,
  setVariantQuantity as applyVariantQuantity,
  setCuttingPartQuantity,
  clampCuttingQuantities,
  getCuttingQuantity,
  getUncutQuantity,
  formatCuttingFeeLabel,
  splitSelectionIntoOrderLines,
  emptyProductSelection,
  productRequiresSubstituteChoice,
  selectionsFromOrderItems,
  isOrderLinePriceEstimated,
  orderItemSelectionChanged,
  applySnapshotToProduct,
  linePriceNotice
} from '../utils/orderItemPricing'
import { canUserEditProducts, canUserEditSettings } from '@shared/status-enums.js'
import {
  availableDeliveryTimeSlots,
  DEFAULT_DELIVERY_TIME_SLOT,
  DELIVERY_TIME_SLOT
} from '@shared/order-pricing/deliveryTimeSlots.js'
import { shouldUseTwoStepEdit, twoStepEditPath } from '../utils/resumeOrderCheckout'
import {
  formatMoney,
  formatMoneyDisplay,
  formatProductListPrice,
  formatProductPriceRange,
  formatQuantityBreakHint,
  formatProductCompareAt,
  isProductOnSale,
  getProductPaidAmount
} from '../utils/productPriceDisplay'

export default {
  name: 'OrderDetail',
  components: {
    ProductDetailModal,
    ProductThumb,
    ImageLightbox,
    Modal,
    ProductDetailsSection,
    OrderLineDisplay,
    CardSetupModal,
    DeliveryConsentModal,
    DeliveryAgreementLink,
    AfternoonDeliveryBadge
  },
  mixins: [deliveryConsentGate],
  data() {
    return {
      loading: true,
      error: null,
      order: null,
      deal: null,
      selectedItems: {}, // { productId: { quantity } }
      paymentMethod: 'cash',
      deliveryMethod: 'pickup',
      selectedPickupLocation: 'markham',
      selectedAddressId: null,
      selectedAddress: null,
      deliveryTimeSlot: DEFAULT_DELIVERY_TIME_SLOT,
      notes: '',
      showProductModal: false,
      selectedProduct: null,
      showPriceInfoModal: false,
      priceInfoMessage: '',
      viewingPhoto: '',
      showAddressModal: false,
      addresses: [],
      addressesLoading: false,
      saving: false,
      showCancelModal: false,
      cancelling: false,
      cancelError: null,
      reactivating: false,
      referralCodeInput: '',
      referralFeedback: null,
      referralBindTimer: null,
      applyStoreCredit: true,
      referralUiHadCompletedOrder: null,
      storeCreditForPreview: 0,
      shippingConfig: null,
      shippingConfigReady: false,
      cardOnFile: null,
      bindingCard: false,
      cardSetupError: null,
      showCardSetup: false,
      cardPrivacyNote: CARD_PRIVACY_NOTE,
      slotSectionHighlight: false,
      slotHighlightTimer: null
    }
  },
  setup() {
    const authStore = useAuthStore()
    const { warning, error: showError, success } = useModal()
    return { authStore, warning, showError, success }
  },
  computed: {
    hasUnavailableItems() {
      return (this.order?.items || []).some(i => i.is_unavailable)
    },
    currentUser() {
      return this.authStore.currentUser
    },
    isAuthenticated() {
      return this.authStore.isAuthenticated
    },
    isOrderCompleted() {
      // Order is completed
      return this.order && this.order.status === 'completed'
    },
    canEditProducts() {
      if (!this.order) return false
      if (this.order.can_edit_products != null) return this.order.can_edit_products
      return canUserEditProducts(this.order.status, this.deal)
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
    canEditPaymentDelivery() {
      if (!this.order) return false
      if (this.order.can_edit_settings != null) return this.order.can_edit_settings
      return canUserEditSettings(this.order.status)
    },
    hasCardOnFile() {
      return hasSavedCard(this.cardOnFile) || hasSavedCard(this.currentUser)
    },
    savedCardLabel() {
      const src = this.cardOnFile || this.currentUser || {}
      return cardLabel(src.brand || src.stripe_card_brand, src.last4 || src.stripe_card_last4)
    },
    orderCardLabel() {
      return cardLabel(this.order?.stripe_card_brand, this.order?.stripe_card_last4)
    },
    displayCardLabel() {
      return this.orderCardLabel || (this.order?.payment_method === 'card' ? this.savedCardLabel : '')
    },
    paymentDisplay() {
      return customerPaymentDisplay(this.order)
    },
    paymentDisplayClass() {
      const key = this.paymentDisplay.key
      if (key === 'ready') return 'card-on-file'
      if (key === 'no_card') return 'pending'
      return key
    },
    showPayAgain() {
      return this.order
        && this.order.payment_status !== 'paid'
        && this.order.stripe_charge_status === 'failed'
        && Boolean(this.order.stripe_payment_link_url)
    },
    canCancelOrder() {
      // Can cancel draft or submitted orders
      if (!this.order) return false
      return this.order.status === 'submitted' || this.order.status === 'draft'
    },
    availableTimeSlots() {
      return availableDeliveryTimeSlots(this.selectedAddress?.postal_code)
    },
    canUpdateOrder() {
      return this.canEditPaymentDelivery
    },
    showOrderItemsSummary() {
      if (!this.order?.items?.length) return false
      const summaryStatuses = [
        'confirmed',
        'preparing',
        'ready_for_pickup',
        'out_for_delivery',
        'delivered',
        'completed'
      ]
      if (summaryStatuses.includes(this.order.status)) return true
      // Submitted but product picker locked — show read-only line summary
      return this.order.status === 'submitted' && !this.canEditProducts
    },
    isDealClosed() {
      // Check if group deal is closed
      if (!this.deal) return false
      const now = new Date()
      const orderEndDate = this.deal.order_end_date ? new Date(this.deal.order_end_date) : null
      return this.deal.status === 'closed' || (orderEndDate && orderEndDate < now)
    },
    orderDetailShippingDisplay() {
      if (this.previewDeliveryMethod !== 'delivery') return '免运费'
      const n = this.displayedShipping
      if (!Number.isFinite(n) || n <= 0) return '免运费'
      return `$${formatOrderMoney2(n)}`
    },
    previewDeliveryMethod() {
      return this.deliveryMethod || this.order?.delivery_method || 'pickup'
    },
    previewItems() {
      if (!this.order) return []
      if (this.canEditProducts && this.deal?.products?.length) {
        const products = this.deal.products.map((product) => this.pricedProduct(product))
        return buildPreviewLinesFromSelection(products, this.selectedItems)
      }
      return this.order.items || []
    },
    previewTotals() {
      if (!this.order || !this.canUpdateOrder || this.isOrderCompleted) return null
      return previewOrderTotals({
        items: this.previewItems,
        deliveryMethod: this.previewDeliveryMethod,
        adjustment: orderAdjustmentNumber(this.order),
        storeCredit: this.storeCreditForPreview,
        shippingConfig: this.shippingConfigReady ? this.shippingConfig : undefined,
        shippingFee: orderShippingFeeNumber(this.order),
        address: this.order?.address
      })
    },
    displayedSubtotal() {
      if (this.previewTotals) return this.previewTotals.subtotal
      return orderSubtotalNumber(this.order)
    },
    displayedShipping() {
      if (this.previewTotals) return this.previewTotals.shipping
      return orderShippingFeeNumber(this.order)
    },
    profileCompleteForReferral() {
      const u = this.currentUser
      return !!(u?.phone && u.wechat && u.nickname)
    },
    maxStoreCreditApplicable() {
      if (!this.order || !this.currentUser) return 0
      const bal = Number(this.currentUser.store_credit_balance) || 0
      const already = orderStoreCreditAppliedNumber(this.order)
      let cap
      if (this.previewTotals) {
        const adj = Math.max(0, orderAdjustmentNumber(this.order))
        cap = this.previewTotals.subtotal + this.previewTotals.shipping + adj
      } else {
        cap =
          orderSubtotalNumber(this.order) +
          orderShippingFeeNumber(this.order) +
          Math.max(0, orderAdjustmentNumber(this.order))
      }
      return Math.min(bal + already, cap)
    },
    storeCreditBalanceDisplay() {
      return formatOrderMoney2(this.currentUser?.store_credit_balance || 0)
    },
    storeCreditAppliedDisplay() {
      if (!this.applyStoreCredit) return '0.00'
      return formatOrderMoney2(this.maxStoreCreditApplicable || 0)
    },
    referralRowActive() {
      const s =
        this.referralCodeInput != null ? String(this.referralCodeInput).trim() : ''
      return s.length > 0
    },
    showReferralInviteRow() {
      const u = this.currentUser
      if (!u || u.referred_by_user_id) return false
      return this.referralUiHadCompletedOrder === false
    },
    creditApplyActive() {
      return this.applyStoreCredit && Number(this.maxStoreCreditApplicable) > 0
    },
    /** Credit line in summary: live preview while order is editable, else server value */
    displayedStoreCreditApplied() {
      if (!this.order) return 0
      if (!this.canUpdateOrder || this.isOrderCompleted) {
        return orderStoreCreditAppliedNumber(this.order)
      }
      if (!this.applyStoreCredit) return 0
      return Number(this.maxStoreCreditApplicable) || 0
    },
    displayedAmountDue() {
      if (!this.order) return 0
      if (this.previewTotals) return this.previewTotals.amountDue
      return orderAmountDueNumber(this.order)
    }
  },
  watch: {
    referralCodeInput() {
      this.scheduleReferralCodeLiveBind()
    },
    creditApplyActive() {
      this.syncStoreCreditPreview()
    },
    maxStoreCreditApplicable() {
      this.syncStoreCreditPreview()
    },
    selectedAddress: {
      handler(_address, prevAddress) {
        this.clampDeliveryTimeSlotToAddress({ notify: !!prevAddress })
      }
    },
    'currentUser.referred_by_user_id'(id) {
      if (id) {
        this.referralFeedback = null
        this.referralCodeInput = ''
      }
    },
    'currentUser.id'(uid) {
      if (uid) this.refreshReferralInviteUiGate()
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
  async mounted() {
    if (!this.authStore.token) {
      this.authStore.loadFromStorage()
    }
    
    if (!this.isAuthenticated) {
      this.error = '请先登录'
      this.loading = false
      return
    }
    
    await this.loadOrder()
  },
  methods: {
    async ensureShippingConfig() {
      if (this.shippingConfigReady) return
      try {
        this.shippingConfig = await fetchShippingConfig()
        this.shippingConfigReady = true
      } catch (e) {
        console.error('Failed to load shipping config', e)
      }
    },
    async loadOrder() {
      this.loading = true
      this.error = null
      try {
        const orderId = this.$route.params.id
        const response = await apiClient.get(`/orders/${orderId}`)
        this.order = response.data.order

        // Product-editable drafts / submitted orders use create-order two-step UX
        if (shouldUseTwoStepEdit(this.order)) {
          const path = twoStepEditPath(this.order)
          if (path) {
            await this.$router.replace(path)
            return
          }
        }
        
        // Load group deal
        if (this.order.group_deal && this.order.group_deal.id) {
          await this.loadGroupDeal(this.order.group_deal.id)
        } else {
          this.error = '订单关联的团购不存在'
          return
        }
        
        // Load order items into selectedItems
        if (this.order.items && this.order.items.length > 0) {
          this.applyOrderItemsToSelection(this.order.items)
        }
        
        // Load order settings
        this.paymentMethod = this.order.payment_method || 'cash'
        this.deliveryMethod = this.order.delivery_method || 'pickup'
        this.seedConsentIfExistingDelivery()
        if (this.deliveryMethod === 'pickup' && this.paymentMethod === 'card') {
          this.paymentMethod = 'cash'
        }
        this.selectedPickupLocation = this.order.pickup_location || 'markham'
        this.selectedAddressId = this.order.address_id || null
        this.deliveryTimeSlot = this.order.delivery_time_slot || DEFAULT_DELIVERY_TIME_SLOT
        this.notes = this.order.notes || ''
        
        // Load address if delivery
        if (this.deliveryMethod === 'delivery' && this.selectedAddressId) {
          await this.loadAddresses()
          const addr = this.addresses.find(a => a.id === this.selectedAddressId)
          if (addr) {
            this.selectedAddress = addr
          }
        }

        if (!this.error) {
          await this.authStore.checkAuth()
          await this.syncCardSetupReturn()
          await this.loadCardOnFile()
          await this.ensureShippingConfig()
          await this.refreshReferralInviteUiGate()
          this.syncPromoUiFromLoadedOrder()
        }
      } catch (error) {
        this.error = error.response?.data?.message || error.response?.data?.error || '加载订单失败'
        console.error('Failed to load order:', error)
      } finally {
        this.loading = false
      }
    },
    syncPromoUiFromLoadedOrder() {
      this.referralCodeInput = ''
      this.referralFeedback = null
      if (!this.order) return
      const max = this.maxStoreCreditApplicable
      const applied = orderStoreCreditAppliedNumber(this.order)
      this.applyStoreCredit = applied > 0 || max > 0
      this.syncStoreCreditPreview()
    },
    async refreshReferralInviteUiGate() {
      const u = this.currentUser
      if (!u?.id) {
        this.referralUiHadCompletedOrder = null
        return
      }
      this.referralUiHadCompletedOrder = await getUserHasCompletedOrderCached(u.id)
    },
    toggleApplyStoreCredit() {
      if (this.maxStoreCreditApplicable <= 0) return
      this.applyStoreCredit = !this.applyStoreCredit
    },
    syncStoreCreditPreview() {
      const credit = this.creditApplyActive ? Number(this.maxStoreCreditApplicable) || 0 : 0
      this.storeCreditForPreview = credit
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
      if (!this.profileCompleteForReferral) {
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
      if (!this.profileCompleteForReferral) return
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
    async loadGroupDeal(dealId) {
      try {
        const response = await apiClient.get(`/group-deals/${dealId}`)
        this.deal = response.data.deal
        
        // Initialize selected items for products not in order
        if (this.deal.products) {
          this.deal.products.forEach(product => {
            if (this.selectedItems[product.id] === undefined) {
              this.selectedItems[product.id] = emptyProductSelection()
            }
          })
        }
      } catch (error) {
        console.error('Failed to load group deal:', error)
        this.error = '加载团购信息失败'
      }
    },
    async loadAddresses() {
      this.addressesLoading = true
      try {
        const response = await apiClient.get('/addresses')
        this.addresses = response.data.addresses || []
      } catch (error) {
        console.error('Failed to load addresses:', error)
      } finally {
        this.addressesLoading = false
      }
    },
    formatDate(dateString) {
      return formatDateEST_CN(dateString)
    },
    formatDateTime(dateString) {
      return formatDateTimeEST_CN(dateString)
    },
    formatPickupDate(dateString) {
      return formatPickupDateTime_CN(dateString)
    },
    getStatusLabel(status) {
      const labels = {
        'draft': '未提交订单',
        'submitted': '已提交订单',
        'confirmed': '已确认订单',
        'preparing': '正在配货',
        'ready_for_pickup': '可以取货',
        'out_for_delivery': '正在配送',
        'delivered': '已送达',
        'completed': '订单完成',
        'cancelled': '已取消'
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
        'delivered': 'processing',
        'completed': 'completed',
        'cancelled': 'cancelled'
      }
      return classes[status] || 'pending'
    },
    getDealStatusLabel(status) {
      const labels = {
        'upcoming': '即将开始',
        'active': '进行中',
        'closed': '已截单',
        'completed': '已完成'
      }
      return labels[status] || status
    },
    formatPrice(product) {
      return formatProductListPrice(product)
    },
    isOnSale(product) {
      return isProductOnSale(product)
    },
    compareAt(product) {
      return formatProductCompareAt(product)
    },
    paidUnitRate(product) {
      return getProductPaidAmount(product) || 0
    },
    formatPriceRange(product) {
      return formatProductPriceRange(product)
    },
    moneyPlain(value) {
      return formatMoney(value)
    },
    getQuantity(product) {
      return getSelectionQuantity(this.getSelection(product))
    },
    applyOrderItemsToSelection(items) {
      this.selectedItems = selectionsFromOrderItems(items, this.selectedItems)
    },
    dealStockLimit(product) {
      const n = product && product.deal_stock_limit
      return n === undefined || n === null ? null : Number(n)
    },
    showStockInfo(product) {
      const max = this.dealStockLimit(product)
      return max != null && (max < 10 || this.isAtStockLimit(product))
    },
    isAtStockLimit(product) {
      const max = this.dealStockLimit(product)
      return max != null && max > 0 && this.getQuantity(product) >= max
    },
    warnStockLimit(product) {
      const max = this.dealStockLimit(product)
      if (max == null) return
      this.warning(max <= 0 ? '该商品已售罄' : `库存不足，最多可选 ${max} 件`)
    },
    setQuantity(product, value) {
      const qty = parseInt(value) || 0
      const currentQty = this.getQuantity(product)
      
      // Allow decreasing quantity even if out of stock
      // Only block increasing quantity when out of stock
      if (this.isOutOfStock(product) && qty > currentQty) {
        this.warnStockLimit(product)
        return
      }
      
      const maxQty = this.dealStockLimit(product)
      if (maxQty != null && qty > maxQty) {
        this.warnStockLimit(product)
      }
      const finalQty = Math.max(0, Math.min(qty, maxQty == null ? 999 : maxQty))

      if (finalQty > 0) {
        const selection = this.getSelection(product)
        if (!isSelectionComplete(product, { ...selection, quantity: finalQty })) {
          this.warning(getSelectionIncompleteMessage(product, { ...selection, quantity: finalQty }))
          return
        }
      }
      
      if (!this.selectedItems[product.id]) {
        this.selectedItems[product.id] = { quantity: 0 }
      }
      this.selectedItems[product.id].quantity = finalQty
      if (finalQty !== currentQty) {
        delete this.selectedItems[product.id].weight
      }
      this.selectedItems[product.id] = clampCuttingQuantities(this.selectedItems[product.id])
    },
    showMainQuantityControl(product) {
      return !(product.variants || []).length && !product.cutting_enabled
    },
    showCuttingQuantityControls(product) {
      return !!(product.cutting_enabled && !(product.variants || []).length)
    },
    cuttingQtyOf(product) {
      return getCuttingQuantity(this.getSelection(product))
    },
    uncutQtyOf(product) {
      return getUncutQuantity(this.getSelection(product))
    },
    cuttingFeeOf(product) {
      return formatCuttingFeeLabel(product.cutting_fee)
    },
    staffWeight(product) {
      const item = this.getOrderItemForProduct(product)
      if (item && this.getQuantity(product) === (item.quantity || 0) && !isOrderLinePriceEstimated(item)) {
        return parseFloat(item.final_weight)
      }
      return null
    },
    isProductPriceEstimated(product) {
      if (!['weight_range', 'unit_weight', 'bundled_weight'].includes(product.pricing_type)) return false
      return this.staffWeight(product) == null
    },
    increaseQuantity(product) {
      if (this.isOutOfStock(product) || this.isAtStockLimit(product)) {
        this.warnStockLimit(product)
        return
      }
      this.setQuantity(product, this.getQuantity(product) + 1)
    },
    decreaseQuantity(product) {
      // Always allow decreasing quantity, even if out of stock
      // This allows users to remove items they already have
      const current = this.getQuantity(product)
      this.setQuantity(product, Math.max(current - 1, 0))
    },
    isOutOfStock(product) {
      if (!product) return false
      
      // Check deal_stock_limit (deal-specific inventory)
      // null or undefined means unlimited stock, only 0 means out of stock
      if (product.deal_stock_limit !== undefined && product.deal_stock_limit !== null && product.deal_stock_limit === 0) {
        return true
      }
      if (allVariantsSoldOut(product)) return true
      
      return false // No stock limit means unlimited stock
    },
    pricedProduct(product) {
      const line = (this.order?.items || []).find(
        (item) => item.product_id === product?.id && item.pricing_snapshot
      )
      if (!line) return product
      return applySnapshotToProduct(product, line)
    },
    priceNoticeFor(product) {
      const lines = (this.order?.items || []).filter((item) => item.product_id === product?.id)
      for (const line of lines) {
        const notice = linePriceNotice(line)
        if (notice) return notice
      }
      return ''
    },
    priceNoticeClass(product) {
      const line = (this.order?.items || []).find((item) => item.product_id === product?.id)
      return line?.price_choice === 'applied_new' ? 'is-new' : 'is-locked'
    },
    catalogCompareFor(product) {
      const lines = (this.order?.items || []).filter(
        (item) => item.product_id === product?.id && item.price_choice === 'locked_old'
      )
      if (!lines.length) return ''
      const catalog = lines.reduce((total, item) => total + (parseFloat(item.catalog_total_price) || 0), 0)
      const charged = lines.reduce((total, item) => total + (parseFloat(item.total_price) || 0), 0)
      if (Math.round(catalog * 100) === Math.round(charged * 100)) return ''
      return catalog > 0 ? catalog.toFixed(2) : ''
    },
    calculateItemTotal(product) {
      const priced = this.pricedProduct(product)
      const sel = this.getSelection(product)
      const pooled = getSelectionQuantity(sel)
      if (pooled === 0) return '0.00'
      let total = 0
      for (const part of splitSelectionIntoOrderLines(priced, sel)) {
        total += estimateSelectionTotal(priced, part.quantity, {
          variant_id: part.variant_id,
          final_weight: this.staffWeight(product),
          product_qty: pooled,
          cutting: part.cutting
        })
      }
      return formatMoney(total)
    },
    calculateBundledItemTotal(product) {
      const priced = this.pricedProduct(product)
      const sel = this.getSelection(product)
      const pooled = getSelectionQuantity(sel)
      if (pooled === 0) return '$0.00'
      let total = 0
      for (const part of splitSelectionIntoOrderLines(priced, sel)) {
        total += estimateSelectionTotal(priced, part.quantity, {
          variant_id: part.variant_id,
          final_weight: this.staffWeight(product),
          product_qty: pooled,
          cutting: part.cutting
        })
      }
      return formatMoneyDisplay(total)
    },
    orderSubtotalNumber,
    orderAdjustmentNumber,
    orderStoreCreditAppliedNumber,
    orderAmountDueNumber,
    formatOrderSummaryMoney(value) {
      return formatOrderMoney2(value)
    },
    hasSelectedItems() {
      return Object.values(this.selectedItems).some(item => getSelectionQuantity(item) > 0)
    },
    getSelection(product) {
      if (!this.selectedItems[product.id]) {
        this.selectedItems[product.id] = emptyProductSelection()
      }
      if (!this.selectedItems[product.id].variant_quantities) {
        this.selectedItems[product.id].variant_quantities = {}
      }
      return this.selectedItems[product.id]
    },
    setVariantQuantity(product, variantId, qty) {
      if (this.isOutOfStock(product) && (parseInt(qty, 10) || 0) > getVariantQuantity(this.getSelection(product), variantId)) {
        this.warnStockLimit(product)
        return
      }
      const sel = this.getSelection(product)
      const nextQty = Math.max(0, parseInt(qty, 10) || 0)
      if (nextQty > 0 && productRequiresSubstituteChoice(product) && sel.accept_substitute == null) {
        this.warning(getSelectionIncompleteMessage(product, { ...sel, quantity: 1, variant_id: variantId }))
        return
      }
      const proposed = applyVariantQuantity(sel, variantId, nextQty)
      const variantMax = variantDealStockLimit(product, variantId)
      if (variantMax != null && getVariantQuantity(proposed, variantId) > variantMax) {
        this.warning(variantStockMessage(variantMax))
        this.selectedItems[product.id] = { ...sel }
        return
      }
      const maxQty = this.dealStockLimit(product)
      if (maxQty != null && getSelectionQuantity(proposed) > maxQty) {
        this.warnStockLimit(product)
        this.selectedItems[product.id] = { ...sel }
        return
      }
      const itemIds = sel.item_ids
      const weight = getSelectionQuantity(proposed) === getSelectionQuantity(sel) ? sel.weight : undefined
      this.selectedItems[product.id] = { ...sel, ...proposed, item_ids: itemIds, weight }
    },
    quantityBreakHint(product) {
      return formatQuantityBreakHint(product)
    },
    setAcceptSubstitute(product, value) {
      this.getSelection(product).accept_substitute = value
    },
    setCuttingPart(product, { cutting, qty, variantId = null } = {}) {
      const sel = this.getSelection(product)
      const nextQty = Math.max(0, parseInt(qty, 10) || 0)
      if (nextQty > 0 && productRequiresSubstituteChoice(product) && sel.accept_substitute == null) {
        this.warning(getSelectionIncompleteMessage(product, { ...sel, quantity: 1, variant_id: variantId }))
        return
      }
      const proposed = setCuttingPartQuantity(sel, { cutting, qty: nextQty, variantId })
      if (this.isOutOfStock(product) && getSelectionQuantity(proposed) > getSelectionQuantity(sel)) {
        this.warnStockLimit(product)
        this.selectedItems[product.id] = { ...sel }
        return
      }
      const variantMax = variantId != null ? variantDealStockLimit(product, variantId) : null
      if (variantMax != null && getVariantQuantity(proposed, variantId) > variantMax) {
        this.warning(variantStockMessage(variantMax))
        this.selectedItems[product.id] = { ...sel }
        return
      }
      const maxQty = this.dealStockLimit(product)
      if (maxQty != null && getSelectionQuantity(proposed) > maxQty) {
        this.warnStockLimit(product)
        this.selectedItems[product.id] = { ...sel }
        return
      }
      const itemIds = sel.item_ids
      const weight = getSelectionQuantity(proposed) === getSelectionQuantity(sel) ? sel.weight : undefined
      this.selectedItems[product.id] = { ...proposed, item_ids: itemIds, weight }
    },
    async updateOrder() {
      if (!this.canUpdateOrder) {
        await this.warning('订单无法修改')
        return
      }
      
      let orderItems = []
      if (this.canEditProducts) {
        for (const product of this.deal.products) {
          const selection = this.selectedItems[product.id]
          const pooled = getSelectionQuantity(selection || {})
          if (!selection || pooled <= 0) continue

          if (!isSelectionComplete(product, selection)) {
            await this.warning(getSelectionIncompleteMessage(product, selection))
            return
          }

          for (const part of splitSelectionIntoOrderLines(product, selection)) {
            orderItems.push({
              product_id: product.id,
              quantity: part.quantity,
              pricing_type: product.pricing_type,
              variant_id: part.variant_id || undefined,
              accept_substitute: selection.accept_substitute,
              cutting: part.cutting
            })
          }
        }
        
        if (orderItems.length === 0) {
          await this.warning('请至少选择一个商品')
          return
        }
      }
      
      // Validate delivery address if needed
      if (this.deliveryMethod === 'delivery' && !this.selectedAddressId) {
        await this.warning('请选择配送地址')
        return
      }
      
      if (this.deliveryMethod === 'delivery' && !this.hasDeliveryConsent) {
        this.requestDelivery()
        await this.warning('请先阅读并同意《配送须知》')
        return
      }
      if (this.deliveryMethod === 'delivery' && this.paymentMethod === 'card' && !this.hasCardOnFile) {
        this.startCardSetup()
        await this.warning('请先绑定银行卡后再使用在线支付')
        return
      }

      this.saving = true
      try {
        const orderData = {
          payment_method: this.paymentMethod,
          delivery_method: this.deliveryMethod,
          address_id: this.deliveryMethod === 'delivery' ? this.selectedAddressId : null,
          pickup_location: this.deliveryMethod === 'pickup' ? this.selectedPickupLocation : null,
          notes: this.notes.trim() || null
        }
        if (this.deliveryMethod === 'delivery') {
          orderData.delivery_time_slot = this.deliveryTimeSlot || DEFAULT_DELIVERY_TIME_SLOT
        }
        if (this.canEditProducts && orderItemSelectionChanged(this.order.items, orderItems)) {
          orderData.items = orderItems
        }
        if (this.deliveryMethod === 'delivery') {
          orderData.delivery_consent = true
        }
        const rawRef = (this.referralCodeInput || '').trim()
        if (this.showReferralInviteRow && !this.currentUser?.referred_by_user_id && rawRef) {
          orderData.referral_code = rawRef
        }
        const useCredit = this.applyStoreCredit ? Number(this.maxStoreCreditApplicable) || 0 : 0
        orderData.store_credit_to_apply = formatOrderMoney2(useCredit)

        const isDraft = this.order.status === 'draft'
        let response
        if (isDraft) {
          // Persist item edits first, then promote draft → submitted
          if (orderData.items) {
            await apiClient.patch(`/orders/${this.order.id}`, { items: orderData.items })
            delete orderData.items
          }
          response = await apiClient.post(`/orders/${this.order.id}/submit`, orderData)
        } else {
          response = await apiClient.patch(`/orders/${this.order.id}`, orderData)
        }
        
        // Update local order data with response
        const updatedOrder = response.data.order
        this.order = updatedOrder
        
        // Get set of product IDs that are in the updated order
        const orderProductIds = new Set()
        if (updatedOrder.items && updatedOrder.items.length > 0) {
          updatedOrder.items.forEach(item => {
            orderProductIds.add(item.product_id)
          })
          this.applyOrderItemsToSelection(updatedOrder.items)
        }
        
        // Clear quantity for products that are no longer in the order
        // But only if we're editing products (not when deal is closed)
        if (this.canEditProducts && this.deal && this.deal.products) {
          this.deal.products.forEach(product => {
            if (!orderProductIds.has(product.id)) {
              if (this.selectedItems[product.id]) {
                this.selectedItems[product.id].quantity = 0
                this.selectedItems[product.id].variant_quantities = {}
                delete this.selectedItems[product.id].weight
              }
            }
          })
        }
        
        // Update order settings from response
        this.paymentMethod = updatedOrder.payment_method || 'cash'
        this.deliveryMethod = updatedOrder.delivery_method || 'pickup'
        this.selectedPickupLocation = updatedOrder.pickup_location || 'markham'
        this.selectedAddressId = updatedOrder.address_id || null
        this.deliveryTimeSlot = updatedOrder.delivery_time_slot || DEFAULT_DELIVERY_TIME_SLOT
        this.notes = updatedOrder.notes || ''
        
        // Update address if delivery method is delivery
        if (this.deliveryMethod === 'delivery' && this.selectedAddressId) {
          // Only load addresses if we don't have the selected address
          if (!this.selectedAddress || this.selectedAddress.id !== this.selectedAddressId) {
            await this.loadAddresses()
            const addr = this.addresses.find(a => a.id === this.selectedAddressId)
            if (addr) {
              this.selectedAddress = addr
            }
          }
        } else {
          this.selectedAddress = null
        }

        await this.authStore.checkAuth()
        invalidateReferralInviteCompletedCache(this.currentUser?.id)
        await this.refreshReferralInviteUiGate()
        this.syncPromoUiFromLoadedOrder()
        
        await this.success(isDraft ? '订单已提交' : '订单已更新')
      } catch (error) {
        const errorMsg = error.response?.data?.message || error.response?.data?.error || '更新订单失败'
        await this.showError(errorMsg)
        console.error('Failed to update order:', error)
      } finally {
        this.saving = false
      }
    },
    openProductModal(product) {
      this.selectedProduct = product
      this.showProductModal = true
    },
    closeProductModal() {
      this.showProductModal = false
      this.selectedProduct = null
    },
    showPriceInfo(message) {
      this.priceInfoMessage = message
      this.showPriceInfoModal = true
    },
    closePriceInfoModal() {
      this.showPriceInfoModal = false
      this.priceInfoMessage = ''
    },
    getProductImage(product) {
      if (!product) return null
      return product.image_thumb || (product.images && product.images[0]) || product.image || null
    },
    openAddressModal() {
      if (!this.canEditPaymentDelivery) return
      this.loadAddresses()
      this.showAddressModal = true
    },
    closeAddressModal() {
      this.showAddressModal = false
    },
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
    selectAddress(address) {
      if (!this.canEditPaymentDelivery) return
      this.selectedAddressId = address.id
      this.selectedAddress = address
      this.closeAddressModal()
    },
    setDeliveryMethod(method) {
      if (!this.canEditPaymentDelivery) return
      if (method === 'pickup') {
        this.stayPickupAfterGate()
        return
      }
      this.requestDelivery()
    },
    applyDeliveryAfterGate() {
      this.deliveryMethod = 'delivery'
      this.loadCardOnFile()
      if (this.addresses.length === 0) {
        this.loadAddresses()
      }
    },
    stayPickupAfterGate() {
      this.deliveryMethod = 'pickup'
      if (this.paymentMethod === 'card') {
        this.paymentMethod = 'cash'
      }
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
      if (this.$route.query.paid === '1') {
        // Pay-again Checkout return — reload to pick up webhook mark-paid
      }
      if (setup || setupIntentId || this.$route.query.session_id || this.$route.query.paid != null) {
        const query = { ...this.$route.query }
        delete query.card_setup
        delete query.session_id
        delete query.paid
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
    goPayAgain() {
      if (this.order?.stripe_payment_link_url) {
        window.location.href = this.order.stripe_payment_link_url
      }
    },
    setPickupLocation(location) {
      if (!this.canEditPaymentDelivery) return
      this.selectedPickupLocation = location
    },
    goToAddresses() {
      this.$router.push('/addresses')
    },
    confirmCancelOrder() {
      if (!this.order) return
      if (!this.canCancelOrder) {
        const statusLabel = this.getStatusLabel(this.order.status)
        this.warning(`订单状态为"${statusLabel}"，无法取消`)
        return
      }
      this.showCancelModal = true
      this.cancelError = null
    },
    closeCancelModal() {
      this.showCancelModal = false
      this.cancelError = null
    },
    async cancelOrder() {
      if (!this.order) return
      
      this.cancelling = true
      this.cancelError = null
      
      try {
        const response = await apiClient.post(`/orders/${this.order.id}/cancel`)
        
        // Update local order data
        this.order = response.data.order
        
        // Close modal and show success
        this.closeCancelModal()
        
        await this.success('订单已取消')
        
        // Navigate back to orders list after a short delay
        setTimeout(() => {
          this.$router.push('/orders')
        }, 1500)
      } catch (error) {
        this.cancelError = error.response?.data?.message || error.response?.data?.error || '取消订单失败'
        console.error('Failed to cancel order:', error)
      } finally {
        this.cancelling = false
      }
    },
    getOrderItemForProduct(product) {
      // Find the order item for this product if order exists
      if (!this.order || !this.order.items) return null
      return this.order.items.find(item => item.product_id === product.id) || null
    },
    toOrderLineDisplay(item) {
      const line = toOrderLineDisplay(item)
      if (this.isOrderCompleted && line) line.price_is_final = true
      return line
    },
    async reactivateOrder() {
      if (!this.order || !this.deal) return
      
      // Check if deal is closed
      if (this.isDealClosed) {
        await this.warning('团购已截单，无法提交订单')
        return
      }
      
      this.reactivating = true
      
      try {
        const response = await apiClient.post(`/orders/${this.order.id}/reactivate`)
        
        // Update local order data
        this.order = response.data.order
        
        await this.success('订单已重新激活')
        
        // Reload order to get latest data
        await this.loadOrder()
      } catch (error) {
        const errorMsg = error.response?.data?.message || error.response?.data?.error || '重新激活订单失败'
        await this.showError(errorMsg)
        console.error('Failed to reactivate order:', error)
      } finally {
        this.reactivating = false
      }
    }
  }
}
</script>

<style scoped>
.order-detail-page {
  min-height: 100vh;
  background: var(--md-background);
  padding-bottom: calc(80px + env(safe-area-inset-bottom)); /* Space for bottom nav */
}

.page-header {
  background: linear-gradient(135deg, #F9D561 0%, #F59B34 100%);
  padding: var(--md-spacing-lg);
  padding-top: calc(var(--md-spacing-lg) + var(--app-safe-top, env(safe-area-inset-top, 0px)));
  box-shadow: var(--md-elevation-2);
  position: sticky;
  top: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  gap: var(--md-spacing-md);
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

.order-content {
  padding: var(--md-spacing-md);
}

.order-info-section {
  background: var(--md-surface);
  border-radius: var(--md-radius-lg);
  padding: var(--md-spacing-lg);
  margin-bottom: var(--md-spacing-lg);
  box-shadow: var(--md-elevation-1);
}

.order-header-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--md-spacing-sm);
}

.order-number {
  font-size: var(--md-body-size);
  font-weight: 600;
  color: var(--md-on-surface);
}

.status-badge {
  padding: 0.25rem 0.75rem;
  border-radius: var(--md-radius-xl);
  font-size: var(--md-label-size);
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

.order-date {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.payment-status-rows {
  margin-top: var(--md-spacing-md);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.payment-status-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.payment-status-label {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.bound-card {
  font-size: var(--md-body-size);
  font-weight: 500;
  color: var(--md-on-surface);
}

.payment-badge {
  padding: 0.2rem 0.7rem;
  border-radius: var(--md-radius-xl);
  font-size: var(--md-label-size);
  font-weight: 500;
}

.payment-badge.pending,
.payment-badge.unpaid {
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

.deal-info-section {
  background: var(--md-surface);
  border-radius: var(--md-radius-lg);
  padding: var(--md-spacing-lg);
  margin-bottom: var(--md-spacing-lg);
  box-shadow: var(--md-elevation-1);
}

.deal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--md-spacing-md);
  gap: var(--md-spacing-sm);
  flex-wrap: wrap;
}

.deal-header h2 {
  font-size: var(--md-headline-size);
  color: var(--md-on-surface);
  font-weight: 500;
  flex: 1;
}

.deal-badge {
  padding: 0.375rem 0.875rem;
  border-radius: var(--md-radius-xl);
  font-size: var(--md-label-size);
  font-weight: 500;
  letter-spacing: 0.5px;
  text-transform: uppercase;
  white-space: nowrap;
}

.deal-badge.active {
  background: #FF4444;
  color: white;
}

.deal-badge.closed {
  background: #FFF3E0;
  color: #F57C00;
}

.deal-description {
  color: var(--md-on-surface-variant);
  font-size: var(--md-body-size);
  margin-bottom: var(--md-spacing-lg);
  line-height: 1.5;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  tab-size: 2;
}

.deal-dates {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
}

.date-row {
  display: flex;
  align-items: flex-start;
  gap: var(--md-spacing-md);
}

.date-icon {
  width: 14px;
  height: 14px;
  color: var(--md-primary);
  flex-shrink: 0;
}

.date-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-xs);
}

.date-label {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.date-value {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  font-weight: 500;
}

.delivery-photo-block {
  margin-top: var(--md-spacing-md);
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
  font-size: var(--md-label-size);
  font-weight: 600;
  color: var(--md-primary);
}

.products-section,
.delivery-section,
.payment-section,
.notes-section,
.credit-referral-section,
.order-summary-section {
  background: var(--md-surface);
  border-radius: var(--md-radius-lg);
  padding: var(--md-spacing-lg);
  margin-bottom: var(--md-spacing-lg);
  box-shadow: var(--md-elevation-1);
}

.section-title {
  font-size: var(--md-title-size);
  color: var(--md-on-surface);
  margin-bottom: var(--md-spacing-lg);
  font-weight: 500;
}

.credit-referral-stack {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-md);
}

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

.empty-products {
  text-align: center;
  padding: var(--md-spacing-xl);
  color: var(--md-on-surface-variant);
}

.products-list {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-lg);
}

.product-item {
  display: flex;
  gap: var(--md-spacing-md);
  padding-bottom: var(--md-spacing-lg);
  border-bottom: 1px solid var(--md-surface-variant);
  flex-wrap: wrap;
}

.product-item:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.product-image {
  position: relative;
  width: 100px;
  height: 100px;
  flex-shrink: 0;
  border-radius: var(--md-radius-md);
  overflow: hidden;
  background: var(--md-surface-variant);
  cursor: pointer;
}

.image-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0.3;
  color: var(--md-on-surface-variant);
}

.image-placeholder svg {
  width: 32px;
  height: 32px;
}

.sold-out-badge {
  position: absolute;
  top: 8px;
  right: 8px;
  background: linear-gradient(135deg, #D32F2F 0%, #B71C1C 100%);
  color: white;
  padding: 6px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.5px;
  box-shadow: 0 2px 8px rgba(211, 47, 47, 0.4);
  z-index: 10;
  text-transform: uppercase;
}

.product-details {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
}

.product-name-row {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-xs);
  flex-wrap: wrap;
}

.product-name {
  font-size: var(--md-body-size);
  font-weight: 500;
  color: var(--md-on-surface);
  cursor: pointer;
  margin: 0;
}

.shipping-excluded-badge {
  display: inline-block;
  padding: 0.2rem 0.5rem;
  border-radius: 12px;
  font-size: 11px;
  font-weight: 500;
  background: #FFF3E0;
  color: #D27529;
  flex-shrink: 0;
}

.discount-product-badge {
  display: inline-block;
  padding: 0.2rem 0.5rem;
  border-radius: 12px;
  font-size: 11px;
  font-weight: 600;
  background: #FEF3C7;
  color: #B45309;
  flex-shrink: 0;
}

.qty-break-hint {
  font-size: 12px;
  color: #B45309;
  margin-top: 0.2rem;
}

.product-description-preview {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  line-height: 1.4;
  cursor: pointer;
  white-space: pre-line;
}

.product-price {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
}

.price-label {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.price-value.is-sale {
  color: #FF4444;
}

.original-price {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  text-decoration: line-through;
}

.price-value {
  font-size: var(--md-body-size);
  font-weight: 600;
  color: var(--md-primary);
}

.stock-info {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  margin-bottom: var(--md-spacing-xs);
}

.stock-info.out-of-stock {
  color: #D32F2F;
  font-weight: 600;
}

.stock-info.at-limit {
  color: #D27529;
  font-weight: 600;
}

.unavailable-banner {
  background: #fff8e1;
  border: 1px solid #ffe082;
  color: #5d4037;
  padding: 0.75rem 1rem;
  border-radius: var(--md-radius-md);
  margin-bottom: 1rem;
  font-size: 0.875rem;
}

.product-selection.disabled {
  opacity: 0.6;
  pointer-events: none;
}

.product-selection {
  flex: 1 1 100%;
  width: 100%;
  margin-top: var(--md-spacing-xs);
}

.selection-controls {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
  width: 100%;
}

.quantity-control {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: var(--md-spacing-sm);
  width: 100%;
}

.quantity-control label {
  margin-right: auto;
  min-width: 0;
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.quantity-control > .qty-btn,
.quantity-control > .qty-input {
  flex-shrink: 0;
}

.qty-extra {
  margin-left: 0.25rem;
  color: var(--md-primary);
  font-weight: 500;
}

.stock-limit-hint {
  margin: 0;
  font-size: 0.75rem;
  font-weight: 600;
  color: #D27529;
}

.qty-btn {
  width: 32px;
  height: 32px;
  border: 1px solid var(--md-outline);
  background: var(--md-surface);
  border-radius: var(--md-radius-sm);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--md-on-surface);
  font-size: 18px;
  font-weight: 500;
}

.qty-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.qty-btn.at-limit:not(:disabled) {
  border-color: rgba(230, 81, 0, 0.45);
  color: #D27529;
  background: rgba(245, 155, 52, 0.1);
}

.qty-input {
  width: 60px;
  height: 32px;
  border: 1px solid var(--md-outline);
  border-radius: var(--md-radius-sm);
  text-align: center;
  font-size: var(--md-body-size);
  padding: 0;
  line-height: 32px;
  -moz-appearance: textfield;
  appearance: textfield;
}

.qty-input::-webkit-outer-spin-button,
.qty-input::-webkit-inner-spin-button {
  -webkit-appearance: none;
  margin: 0;
}

.package-info-wrapper {
  width: 100%;
  margin-top: var(--md-spacing-xs);
}

.package-info {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.item-total {
  font-size: var(--md-body-size);
  font-weight: 600;
  color: var(--md-primary);
  margin-top: var(--md-spacing-xs);
  display: flex;
  align-items: center;
  gap: var(--md-spacing-xs);
}

.item-total.estimated {
  color: var(--md-on-surface-variant);
}

.tooltip-container {
  position: relative;
  display: inline-flex;
  align-items: center;
  cursor: pointer;
  padding: 4px;
  margin-left: 4px;
  border-radius: 50%;
  transition: background-color 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.tooltip-container:hover {
  background-color: var(--md-surface-variant);
}

.info-icon {
  width: 16px;
  height: 16px;
  color: var(--md-on-surface-variant);
  opacity: 0.7;
}

.delivery-options,
.payment-options {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-sm);
}

.delivery-option,
.payment-option {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-md);
  padding: var(--md-spacing-md);
  border: 2px solid var(--md-outline-variant);
  border-radius: var(--md-radius-md);
  background: var(--md-surface);
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  text-align: left;
}

.delivery-option:disabled,
.delivery-option.disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.delivery-option.active,
.payment-option.active {
  border-color: var(--md-primary);
  background: rgba(255, 165, 0, 0.1);
}

.payment-option.disabled {
  opacity: 0.5;
  cursor: not-allowed;
  pointer-events: none;
}

.payment-option input:disabled {
  cursor: not-allowed;
}

.option-icon {
  width: 24px;
  height: 24px;
  color: var(--md-primary);
  flex-shrink: 0;
}

.option-content {
  flex: 1;
  min-width: 0;
  text-align: left;
}

.option-content h4 {
  font-size: var(--md-body-size);
  font-weight: 500;
  color: var(--md-on-surface);
  margin: 0;
}

.option-content p {
  margin: 4px 0 0;
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.option-check {
  width: 24px;
  height: 24px;
  color: var(--md-primary);
  flex-shrink: 0;
}

.payment-radio {
  display: none;
}

.payment-note {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  margin-top: var(--md-spacing-sm);
}

.pay-again-banner {
  margin-top: 12px;
  padding: 12px 14px;
  border-radius: 12px;
  background: #FFEBEE;
  color: #B71C1C;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.pay-again-btn,
.bind-card-btn {
  padding: 10px 14px;
  border: none;
  border-radius: 10px;
  background: var(--md-primary);
  color: #fff;
  font-weight: 600;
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
}

.card-on-file--empty {
  background: var(--md-surface-variant);
  color: var(--md-on-surface-variant);
}

.card-on-file-label {
  font-weight: 600;
  margin-right: 8px;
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

.pickup-location-selection {
  margin-top: var(--md-spacing-lg);
}

.delivery-slot-selection {
  margin-top: var(--md-spacing-lg);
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
  gap: var(--md-spacing-sm);
}

.delivery-slot-card {
  width: 100%;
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
  gap: var(--md-spacing-sm);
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
  transition: all 0.2s;
  text-align: left;
}

.pickup-location-card.active {
  border-color: var(--md-primary);
  background: rgba(255, 165, 0, 0.1);
}

.pickup-location-card.disabled {
  opacity: 0.5;
  cursor: not-allowed;
  pointer-events: none;
}

.location-icon {
  width: 24px;
  height: 24px;
  color: var(--md-primary);
  flex-shrink: 0;
}

.location-content {
  flex: 1;
  min-width: 0;
  text-align: left;
}

.location-content h5 {
  font-size: var(--md-body-size);
  font-weight: 500;
  color: var(--md-on-surface);
  margin: 0 0 4px 0;
}

.location-content p {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  margin: 0;
}

.location-check {
  width: 24px;
  height: 24px;
  color: var(--md-primary);
  flex-shrink: 0;
}

.address-selection {
  margin-top: var(--md-spacing-lg);
}

.select-address-btn {
  width: 100%;
  padding: var(--md-spacing-md);
  border: 2px solid var(--md-outline-variant);
  border-radius: var(--md-radius-md);
  background: var(--md-surface);
  cursor: pointer;
  transition: all 0.2s;
}

.select-address-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.select-address-btn:not(:disabled):hover {
  border-color: var(--md-primary);
}

.btn-content {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-md);
}

.btn-icon {
  width: 24px;
  height: 24px;
  color: var(--md-primary);
  flex-shrink: 0;
}

.btn-text {
  flex: 1;
  text-align: left;
}

.selected-address-preview {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.preview-header {
  display: flex;
  gap: var(--md-spacing-sm);
  align-items: center;
}

.preview-name {
  font-size: var(--md-body-size);
  font-weight: 500;
  color: var(--md-on-surface);
}

.preview-phone {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.preview-address {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.no-address-selected {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.no-address-selected span {
  font-size: var(--md-body-size);
  color: var(--md-on-surface);
}

.hint {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.btn-arrow {
  width: 24px;
  height: 24px;
  color: var(--md-on-surface-variant);
  flex-shrink: 0;
}

.notes-input {
  width: 100%;
  padding: var(--md-spacing-md);
  border: 1px solid var(--md-outline);
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  font-family: inherit;
  resize: vertical;
}

.notes-input:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.notes-hint {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  text-align: right;
  margin-top: var(--md-spacing-xs);
}

.update-order-section {
  padding: var(--md-spacing-xl) var(--md-spacing-md);
  margin-top: var(--md-spacing-lg);
  padding-bottom: calc(var(--md-spacing-xl) + 80px + env(safe-area-inset-bottom)); /* Space for bottom nav */
}

.order-actions {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-md);
}

.update-order-btn,
.cancel-order-btn {
  width: 100%;
  height: 56px;
  padding: 0 var(--md-spacing-md);
  border-radius: var(--md-radius-lg);
  font-size: var(--md-body-size);
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--md-elevation-2);
  border: none;
}

.update-order-btn {
  background: linear-gradient(135deg, #F9D561 0%, #F59B34 100%);
  color: white;
}

.update-order-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  background: var(--md-surface-variant);
  color: var(--md-on-surface-variant);
}

.update-order-btn:not(:disabled):hover {
  transform: translateY(-2px);
  box-shadow: var(--md-elevation-4);
}

.update-order-btn:not(:disabled):active {
  transform: translateY(0);
  box-shadow: var(--md-elevation-2);
}

.cancel-order-btn {
  background: #C62828;
  color: white;
  border: none;
}

.cancel-order-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  background: var(--md-surface-variant);
  color: var(--md-on-surface-variant);
}

.cancel-order-btn:not(:disabled):hover {
  background: #B71C1C;
  transform: translateY(-2px);
  box-shadow: var(--md-elevation-4);
}

.cancel-order-btn:not(:disabled):active {
  transform: translateY(0);
  box-shadow: var(--md-elevation-2);
}

.reactivate-order-btn {
  width: 100%;
  height: 56px;
  padding: 0 var(--md-spacing-md);
  border-radius: var(--md-radius-lg);
  font-size: var(--md-body-size);
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--md-elevation-2);
  border: none;
  background: linear-gradient(135deg, #F9D561 0%, #F59B34 100%);
  color: white;
}

.reactivate-order-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  background: var(--md-surface-variant);
  color: var(--md-on-surface-variant);
}

.reactivate-order-btn:not(:disabled):hover {
  transform: translateY(-2px);
  box-shadow: var(--md-elevation-4);
}

.reactivate-order-btn:not(:disabled):active {
  transform: translateY(0);
  box-shadow: var(--md-elevation-2);
}

.deal-closed-note {
  text-align: center;
  font-size: var(--md-label-size);
  color: #D27529;
  margin-top: var(--md-spacing-sm);
  padding: var(--md-spacing-sm);
  background: #FFF3E0;
  border-radius: var(--md-radius-md);
}

.deal-closed-product-note {
  flex: 1 1 100%;
  width: 100%;
  font-size: var(--md-label-size);
  color: #D27529;
  margin-top: var(--md-spacing-xs);
  padding: var(--md-spacing-xs) var(--md-spacing-sm);
  background: #FFF3E0;
  border-radius: var(--md-radius-sm);
  text-align: center;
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
}

.close-btn svg {
  width: 20px;
  height: 20px;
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

.empty-icon {
  width: 64px;
  height: 64px;
  margin: 0 auto var(--md-spacing-md);
  color: var(--md-on-surface-variant);
  opacity: 0.5;
}

.addresses-list {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-md);
}

.address-card {
  display: flex;
  align-items: flex-start;
  gap: var(--md-spacing-md);
  padding: var(--md-spacing-md);
  border: 2px solid var(--md-outline-variant);
  border-radius: var(--md-radius-md);
  background: var(--md-surface);
  cursor: pointer;
  transition: all 0.2s;
  position: relative;
}

.address-card.active {
  border-color: var(--md-primary);
  background: rgba(255, 165, 0, 0.1);
}

.address-header {
  display: flex;
  gap: var(--md-spacing-sm);
  margin-bottom: var(--md-spacing-xs);
}

.address-name {
  font-size: var(--md-body-size);
  font-weight: 500;
  color: var(--md-on-surface);
}

.address-phone {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.address-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.address-line {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.address-instructions {
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
  font-style: italic;
  margin-top: 4px;
}

.address-check {
  width: 24px;
  height: 24px;
  color: var(--md-primary);
  flex-shrink: 0;
}

.add-address-btn,
.add-address-btn-secondary {
  width: 100%;
  padding: var(--md-spacing-md);
  border: 2px dashed var(--md-outline);
  border-radius: var(--md-radius-md);
  background: transparent;
  color: var(--md-primary);
  font-size: var(--md-body-size);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  margin-top: var(--md-spacing-md);
}

.add-address-btn:hover,
.add-address-btn-secondary:hover {
  border-color: var(--md-primary);
  background: rgba(255, 165, 0, 0.1);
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
}

.breakdown-label {
  font-size: var(--md-body-size);
  color: var(--md-on-surface-variant);
}

.breakdown-amount {
  font-size: var(--md-body-size);
  font-weight: 600;
  color: var(--md-on-surface);
}

.breakdown-amount--credit {
  color: #2e7d32;
}

.breakdown-amount--adjust-pos {
  color: #1565c0;
}

.breakdown-amount--adjust-neg {
  color: #c62828;
}

.breakdown-row--due {
  margin-top: var(--md-spacing-xs);
  padding-top: var(--md-spacing-sm);
  border-top: 1px solid var(--md-outline-variant);
}

.breakdown-row--due .breakdown-label {
  font-size: var(--md-title-size);
  font-weight: 600;
  color: var(--md-on-surface);
}

.breakdown-amount--due {
  font-size: var(--md-title-size);
  font-weight: 700;
  color: var(--md-primary);
}

.confirmed-items-list {
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-md);
}

.confirmed-item-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: var(--md-spacing-md);
  background: var(--md-surface-variant);
  border-radius: var(--md-radius-md);
  border: 1px solid var(--md-outline-variant);
}

.confirmed-item-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--md-spacing-xs);
}

.confirmed-item-name {
  font-size: var(--md-body-size);
  font-weight: 500;
  color: var(--md-on-surface);
}

.confirmed-item-meta {
  display: flex;
  flex-wrap: wrap;
  gap: var(--md-spacing-md);
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.confirmed-item-quantity {
  font-weight: 500;
}

.confirmed-item-weight {
  color: var(--md-primary);
  font-weight: 500;
}

.confirmed-item-weight.pending {
  color: var(--md-on-surface-variant);
  font-style: italic;
}

.confirmed-item-price {
  font-size: var(--md-body-size);
  font-weight: 600;
  color: var(--md-primary);
  margin-left: var(--md-spacing-md);
  flex-shrink: 0;
}

@media (max-width: 480px) {
  .product-image {
    width: 80px;
    height: 80px;
  }
  
  .update-order-btn,
  .cancel-order-btn,
  .reactivate-order-btn {
    padding: var(--md-spacing-sm) var(--md-spacing-md);
    font-size: var(--md-label-size);
  }

  .confirmed-item-row {
    flex-direction: column;
    gap: var(--md-spacing-sm);
  }

  .confirmed-item-price {
    margin-left: 0;
    align-self: flex-end;
  }
}

.order-price-notice {
  margin: 0.4rem 0 0;
  padding: 0.4rem 0.55rem;
  font-size: 0.75rem;
  line-height: 1.4;
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem 0.6rem;
  border-radius: var(--md-radius-sm);
  max-width: 100%;
}

.order-price-notice.is-new {
  color: #2e7d32;
  background: #e8f5e9;
}

.order-price-notice.is-locked {
  color: #e65100;
  background: #fff3e0;
}
</style>

