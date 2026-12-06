<template>
  <div v-if="show" class="modal-overlay" @click.self="close">
    <div class="modal-container large">
      <div class="modal-chrome">
        <div class="modal-header">
          <div class="modal-header-text">
            <h2>{{ editingDeal ? '编辑团购' : '创建团购' }}</h2>
            <p v-if="copyFrom && !editingDeal" class="modal-subtitle">
              已复制自 {{ copyFrom.title }} · {{ copyFrom.products?.length || 0 }} 个商品
            </p>
          </div>
          <button type="button" @click="close" class="close-btn" aria-label="关闭">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div class="deal-tabs" role="tablist" aria-label="团购编辑">
          <button
            type="button"
            role="tab"
            class="deal-tab"
            :class="{ active: activeTab === 'info', attention: submitAttempted && infoIncomplete }"
            :aria-selected="activeTab === 'info'"
            @click="setTab('info')"
          >
            信息
            <span v-if="submitAttempted && infoIncomplete" class="tab-dot" aria-hidden="true"></span>
          </button>
          <button
            type="button"
            role="tab"
            class="deal-tab"
            :class="{ active: activeTab === 'products' }"
            :aria-selected="activeTab === 'products'"
            @click="setTab('products')"
          >
            选品
            <span v-if="selectedCount" class="tab-count">{{ selectedCount }}</span>
          </button>
          <button
            type="button"
            role="tab"
            class="deal-tab"
            :class="{ active: activeTab === 'stock' }"
            :aria-selected="activeTab === 'stock'"
            @click="setTab('stock')"
          >
            库存
            <span v-if="selectedCount" class="tab-count">{{ selectedCount }}</span>
          </button>
        </div>
      </div>

      <form @submit.prevent="submitForm" novalidate class="group-deal-form">
        <div ref="formScroll" class="form-scroll">
          <div v-show="activeTab === 'info'" class="panel info-stack">
            <section class="sheet">
              <label class="sheet-row" :class="{ 'field-missing': isFieldMissing('title') }">
                <span class="sheet-label">标题<span class="req">*</span></span>
                <input
                  id="title"
                  v-model="formData.title"
                  type="text"
                  placeholder="请输入团购标题"
                  class="sheet-input"
                  autocomplete="off"
                />
              </label>
              <label class="sheet-row sheet-row-top">
                <span class="sheet-label">描述</span>
                <textarea
                  id="description"
                  v-model="formData.description"
                  rows="6"
                  placeholder="请输入团购描述，回车换行，Tab 缩进"
                  class="sheet-input sheet-textarea"
                  @keydown.tab="onDescriptionTab"
                ></textarea>
              </label>
            </section>

            <div class="info-side">
              <section class="sheet">
                <label class="sheet-row" :class="{ 'field-missing': isFieldMissing('order_start_date') }">
                  <span class="sheet-label">开团时间<span class="req">*</span></span>
                  <input
                    id="order_start_date"
                    v-model="formData.order_start_date"
                    type="datetime-local"
                    class="sheet-input"
                  />
                </label>
                <label class="sheet-row" :class="{ 'field-missing': isFieldMissing('order_end_date') }">
                  <span class="sheet-label">截单时间<span class="req">*</span></span>
                  <input
                    id="order_end_date"
                    v-model="formData.order_end_date"
                    type="datetime-local"
                    class="sheet-input"
                  />
                </label>
                <label class="sheet-row" :class="{ 'field-missing': isFieldMissing('pickup_date') }">
                  <span class="sheet-label">取货日期<span class="req">*</span></span>
                  <input
                    id="pickup_date"
                    v-model="formData.pickup_date"
                    type="date"
                    class="sheet-input"
                  />
                </label>
                <label class="sheet-row">
                  <span class="sheet-label">状态</span>
                  <select id="status" v-model="formData.status" class="sheet-input">
                    <option value="draft">草稿</option>
                    <option value="upcoming">即将开始</option>
                    <option value="active">进行中</option>
                    <option value="closed">已截单</option>
                    <option value="preparing">正在配货</option>
                    <option value="ready_for_pickup">可以取货</option>
                    <option value="completed">已完成</option>
                  </select>
                </label>
                <div class="sheet-row">
                  <span class="sheet-label">支付</span>
                  <button
                    type="button"
                    class="pay-toggle"
                    :class="{ on: formData.online_payment_enabled }"
                    role="switch"
                    :aria-checked="String(formData.online_payment_enabled)"
                    @click="formData.online_payment_enabled = !formData.online_payment_enabled"
                  >
                    <span class="pay-toggle-track" aria-hidden="true"><span class="pay-toggle-knob"></span></span>
                    <span class="pay-toggle-text">{{ formData.online_payment_enabled ? '银行卡' : '现金 / 转账' }}</span>
                  </button>
                </div>
              </section>
              <p class="sheet-note">关闭时只能现金或电子转账。打开后支持 Visa / Mastercard，不支持 Interac。</p>
            </div>
          </div>

          <div v-show="activeTab === 'products'" class="panel panel-products">
            <div class="picker-toolbar">
              <div class="search-row">
                <div class="search-box">
                  <svg class="search-icon" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" aria-hidden="true">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                  </svg>
                  <input
                    v-model="productQuery"
                    type="search"
                    placeholder="搜索商品或分类"
                    aria-label="搜索商品"
                    enterkeyhint="search"
                    @keydown.enter.prevent
                  />
                  <button
                    v-if="productQuery"
                    type="button"
                    class="clear-search"
                    aria-label="清除搜索"
                    @click="productQuery = ''"
                  >×</button>
                </div>
                <button
                  type="button"
                  class="selected-toggle"
                  :class="{ on: showSelectedOnly }"
                  :aria-pressed="showSelectedOnly"
                  @click="showSelectedOnly = !showSelectedOnly"
                >
                  已选 {{ selectedCount }}
                </button>
              </div>
              <div v-if="productCategories.length" class="chip-scroller">
                <div class="chip-row">
                  <button
                    type="button"
                    class="chip"
                    :class="{ on: categoryFilter === 'all' }"
                    @click="setCategory('all')"
                  >全部</button>
                  <button
                    v-for="category in productCategories"
                    :key="category.id"
                    type="button"
                    class="chip"
                    :class="{ on: String(categoryFilter) === String(category.id) }"
                    @click="setCategory(category.id)"
                  >{{ category.name }}</button>
                  <button
                    v-if="hasUncategorizedProducts"
                    type="button"
                    class="chip"
                    :class="{ on: categoryFilter === 'none' }"
                    @click="setCategory('none')"
                  >未分类</button>
                </div>
              </div>
              <p v-if="productFiltersActive && availableProducts.length" class="filter-count">{{ filteredProducts.length }} 个结果</p>
            </div>

            <div v-if="productsLoading && availableProducts.length === 0" class="empty-block">商品加载中...</div>
            <div v-else-if="productsFailed && availableProducts.length === 0" class="empty-block">商品加载失败，请关闭后重试</div>
            <div v-else-if="availableProducts.length === 0" class="empty-block">暂无可用商品，请先创建商品</div>
            <div v-else-if="filteredProducts.length === 0" class="empty-block">
              <p>没有匹配的商品</p>
              <button type="button" class="text-action" @click="clearProductFilters">清除筛选</button>
            </div>
            <div v-else class="pick-list" role="list">
              <div
                v-for="product in filteredProducts"
                :key="product.id"
                class="pick-row"
                :class="{ selected: isProductSelected(product.id), 'is-inactive': product.is_active === false }"
                role="checkbox"
                :aria-checked="isProductSelected(product.id)"
                tabindex="0"
                @click="toggleProduct(product)"
                @keydown.enter.prevent="toggleProduct(product)"
                @keydown.space.prevent="toggleProduct(product)"
              >
                <span class="pick-box" aria-hidden="true">
                  <svg v-if="isProductSelected(product.id)" viewBox="0 0 16 16" fill="none">
                    <path d="M3.5 8.2 6.4 11l6.1-6.2" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
                  </svg>
                </span>
                <span class="pick-name">
                  <span class="pick-title">{{ product.name }}</span>
                  <span v-if="product.category && product.category.name" class="pick-cat">{{ product.category.name }}</span>
                  <span v-if="activeVariantCount(product)" class="pick-cat">{{ activeVariantCount(product) }}规格</span>
                  <span v-if="product.is_active === false" class="pick-flag">下架</span>
                </span>
                <span class="pick-price">${{ formatDealProductPrice(product) }}</span>
              </div>
            </div>
          </div>

          <div v-show="activeTab === 'stock'" class="panel panel-stock">
            <div class="stock-head">
              <div v-if="selectedProducts.length" class="picker-toolbar">
                <div class="search-row">
                  <div class="search-box">
                    <svg class="search-icon" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" aria-hidden="true">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                    </svg>
                    <input
                      v-model="stockQuery"
                      type="search"
                      placeholder="搜索商品或分类"
                      aria-label="搜索库存商品"
                      enterkeyhint="search"
                      @keydown.enter.prevent
                    />
                    <button
                      v-if="stockQuery"
                      type="button"
                      class="clear-search"
                      aria-label="清除搜索"
                      @click="stockQuery = ''"
                    >×</button>
                  </div>
                </div>
                <div v-if="selectedCategoryOptions.list.length || selectedCategoryOptions.uncategorized" class="chip-scroller">
                  <div class="chip-row">
                    <button
                      type="button"
                      class="chip"
                      :class="{ on: stockCategoryFilter === 'all' }"
                      @click="setStockCategory('all')"
                    >全部</button>
                    <button
                      v-for="category in selectedCategoryOptions.list"
                      :key="category.id"
                      type="button"
                      class="chip"
                      :class="{ on: String(stockCategoryFilter) === String(category.id) }"
                      @click="setStockCategory(category.id)"
                    >{{ category.name }}</button>
                    <button
                      v-if="selectedCategoryOptions.uncategorized"
                      type="button"
                      class="chip"
                      :class="{ on: stockCategoryFilter === 'none' }"
                      @click="setStockCategory('none')"
                    >未分类</button>
                  </div>
                </div>
                <p v-if="stockFiltersActive" class="filter-count">{{ filteredSelectedProducts.length }} 个结果</p>
              </div>
              <p class="stock-legend">留空不限，0 售罄。「折」只对本团生效，保存后未截单且未付款的订单按促销价重算，其他团仍按原价。</p>
            </div>

            <div v-if="selectedProducts.length === 0" class="empty-block">
              <p>还没有商品</p>
              <button type="button" class="text-action" @click="setTab('products')">去选择商品</button>
            </div>
            <div v-else-if="filteredSelectedProducts.length === 0" class="empty-block">
              <p>没有匹配的商品</p>
              <button type="button" class="text-action" @click="clearStockFilters">清除筛选</button>
            </div>
            <div v-else class="stock-list">
              <div
                v-for="entry in filteredSelectedProducts"
                :key="entry.product.id"
                class="stock-item"
              >
                <div class="stock-row">
                  <span class="stock-name">
                    <span class="stock-title">{{ entry.product.name }}</span>
                    <span v-if="variantsFor(entry.product).length" class="stock-tag">合计</span>
                  </span>
                  <input
                    :value="entry.product.deal_stock_limit === null || entry.product.deal_stock_limit === undefined ? '' : entry.product.deal_stock_limit"
                    @input="handleStockLimitInput(entry.index, $event)"
                    type="number"
                    min="0"
                    inputmode="numeric"
                    placeholder="不限"
                    class="stock-input"
                    :aria-label="(variantsFor(entry.product).length ? '合计库存 ' : '库存 ') + entry.product.name"
                  />
                  <button
                    type="button"
                    class="discount-pill"
                    :class="{
                      on: entry.product.is_discount,
                      warn: entry.product.is_discount && !productHasCatalogSale(entry.product.id)
                    }"
                    :aria-pressed="entry.product.is_discount"
                    aria-label="本团折扣"
                    title="本团折扣"
                    @click="entry.product.is_discount = !entry.product.is_discount"
                  >折</button>
                  <button
                    type="button"
                    class="remove-btn"
                    aria-label="移出本团"
                    @click="removeProduct(entry.index)"
                  >×</button>
                </div>
                <p
                  v-if="entry.product.is_discount && !productHasCatalogSale(entry.product.id)"
                  class="stock-warn"
                >商品资料里还没有促销价，顾客仍按原价结算</p>
                <div
                  v-for="variant in variantsFor(entry.product)"
                  :key="variant.id"
                  class="stock-row is-variant"
                >
                  <span class="stock-name">
                    <span class="stock-title">{{ variant.name }}</span>
                  </span>
                  <input
                    :value="variantStockValue(entry.product, variant.id)"
                    @input="handleVariantStockInput(entry.index, variant.id, $event)"
                    type="number"
                    min="0"
                    inputmode="numeric"
                    placeholder="不限"
                    class="stock-input"
                    :aria-label="variant.name + ' 库存'"
                  />
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="form-footer">
          <div v-if="error" class="error-message">{{ error }}</div>
          <div class="form-actions">
            <button type="button" @click="close" class="cancel-btn">取消</button>
            <button type="submit" :disabled="submitting" class="submit-btn">
              <span v-if="submitting">保存中...</span>
              <span v-else>保存</span>
            </button>
          </div>
        </div>
      </form>
    </div>
  </div>
</template>

<script>
import apiClient from '../api/client'
import { formatProductListPrice } from '../utils/productPriceDisplay'

export default {
  name: 'GroupDealForm',
  props: {
    show: {
      type: Boolean,
      default: false
    },
    deal: {
      type: Object,
      default: null
    },
    copyFrom: {
      type: Object,
      default: null
    }
  },
  emits: ['close', 'saved'],
  data() {
    return {
      formData: {
        title: '',
        description: '',
        order_start_date: '',
        order_end_date: '',
        pickup_date: '',
        status: 'draft',
        online_payment_enabled: false
      },
      availableProducts: [],
      selectedProducts: [],
      submitting: false,
      error: null,
      activeTab: 'info',
      productQuery: '',
      categoryFilter: 'all',
      showSelectedOnly: false,
      stockQuery: '',
      stockCategoryFilter: 'all',
      submitAttempted: false,
      productsLoading: false,
      productsFailed: false
    }
  },
  computed: {
    editingDeal() {
      return this.deal !== null
    },
    selectedCount() {
      return this.selectedProducts.length
    },
    infoIncomplete() {
      return ['title', 'order_start_date', 'order_end_date', 'pickup_date']
        .some((field) => this.isFieldMissing(field))
    },
    productCategories() {
      const map = new Map()
      this.availableProducts.forEach((product) => {
        const category = product.category
        if (category && category.id && category.name) {
          map.set(category.id, category.name)
        }
      })
      return Array.from(map, ([id, name]) => ({ id, name }))
        .sort((a, b) => a.name.localeCompare(b.name, 'zh'))
    },
    hasUncategorizedProducts() {
      return this.availableProducts.some((product) => {
        const categoryId = (product.category && product.category.id) || product.category_id
        return !categoryId
      })
    },
    productFiltersActive() {
      return this.productQuery.trim() !== '' || this.categoryFilter !== 'all' || this.showSelectedOnly
    },
    filteredProducts() {
      const query = this.productQuery.trim().toLowerCase()
      return this.availableProducts.filter((product) => {
        if (this.showSelectedOnly && !this.isProductSelected(product.id)) return false
        if (!this.matchesCategory(product, this.categoryFilter)) return false
        if (!query) return true
        const name = (product.name || '').toLowerCase()
        const categoryName = ((product.category && product.category.name) || '').toLowerCase()
        return name.includes(query) || categoryName.includes(query)
      })
    },
    stockFiltersActive() {
      return this.stockQuery.trim() !== '' || this.stockCategoryFilter !== 'all'
    },
    selectedCategoryOptions() {
      const map = new Map()
      let uncategorized = false
      this.selectedProducts.forEach((selected) => {
        const record = this.catalogRecord(selected)
        const category = record.category
        const categoryId = (category && category.id) || record.category_id
        if (category && category.id && category.name) {
          map.set(String(category.id), category.name)
        } else if (!categoryId) {
          uncategorized = true
        }
      })
      return {
        list: Array.from(map, ([id, name]) => ({ id, name }))
          .sort((a, b) => a.name.localeCompare(b.name, 'zh')),
        uncategorized
      }
    },
    filteredSelectedProducts() {
      const query = this.stockQuery.trim().toLowerCase()
      const catalogOrder = new Map(
        this.availableProducts.map((product, index) => [String(product.id), index])
      )
      return this.selectedProducts
        .map((product, index) => ({ product, index }))
        .filter(({ product }) => this.selectedProductMatches(product, query))
        .sort((a, b) => {
          const aOrder = catalogOrder.has(String(a.product.id))
            ? catalogOrder.get(String(a.product.id))
            : Number.MAX_SAFE_INTEGER
          const bOrder = catalogOrder.has(String(b.product.id))
            ? catalogOrder.get(String(b.product.id))
            : Number.MAX_SAFE_INTEGER
          if (aOrder !== bOrder) return aOrder - bOrder
          return a.index - b.index
        })
    }
  },
  watch: {
    show(newVal) {
      if (newVal) {
        this.resetForm()
        this.fetchProducts()
        if (this.deal) {
          this.loadDealData()
        } else if (this.copyFrom) {
          this.loadCopyData()
        }
        this.$nextTick(() => {
          if (this.$refs.formScroll) this.$refs.formScroll.scrollTop = 0
        })
      }
    }
  },
  methods: {
    isFieldMissing(field) {
      const value = this.formData[field]
      return value === '' || value === null || value === undefined
    },
    formatDealProductPrice(product) {
      return formatProductListPrice(product)
    },
    setTab(tab) {
      if (this.activeTab === tab) return
      this.activeTab = tab
      this.$nextTick(() => {
        if (this.$refs.formScroll) this.$refs.formScroll.scrollTop = 0
      })
    },
    setCategory(id) {
      this.categoryFilter = id
    },
    setStockCategory(id) {
      this.stockCategoryFilter = id
    },
    clearProductFilters() {
      this.productQuery = ''
      this.categoryFilter = 'all'
      this.showSelectedOnly = false
    },
    clearStockFilters() {
      this.stockQuery = ''
      this.stockCategoryFilter = 'all'
    },
    sameId(a, b) {
      return String(a) === String(b)
    },
    catalogRecord(selected) {
      return this.availableProducts.find((product) => this.sameId(product.id, selected.id)) || selected
    },
    selectedProductMatches(selected, query) {
      const record = this.catalogRecord(selected)
      if (!this.matchesCategory(record, this.stockCategoryFilter)) return false
      if (!query) return true
      const name = (selected.name || record.name || '').toLowerCase()
      const categoryName = ((record.category && record.category.name) || '').toLowerCase()
      return name.includes(query) || categoryName.includes(query)
    },
    revealSelectedInStock(product) {
      const query = this.stockQuery.trim().toLowerCase()
      if (!this.selectedProductMatches(product, query)) {
        this.stockQuery = ''
        this.stockCategoryFilter = 'all'
      }
    },
    matchesCategory(product, filter) {
      if (filter === 'all') return true
      const categoryId = (product.category && product.category.id) || product.category_id
      if (filter === 'none') return !categoryId
      return String(categoryId) === String(filter)
    },
    activeVariantCount(product) {
      return (product.variants || []).filter((variant) => variant.is_active !== false).length
    },
    resetForm() {
      this.formData = {
        title: '',
        description: '',
        order_start_date: '',
        order_end_date: '',
        pickup_date: '',
        status: 'draft',
        online_payment_enabled: false
      }
      this.selectedProducts = []
      this.error = null
      this.activeTab = 'info'
      this.productQuery = ''
      this.categoryFilter = 'all'
      this.showSelectedOnly = false
      this.stockQuery = ''
      this.stockCategoryFilter = 'all'
      this.submitAttempted = false
    },
    async fetchProducts() {
      this.productsLoading = true
      this.productsFailed = false
      try {
        const response = await apiClient.get('/products')
        this.availableProducts = response.data.products || []
      } catch (error) {
        console.error('Failed to fetch products:', error)
        this.productsFailed = true
      } finally {
        this.productsLoading = false
      }
    },
    loadDealData() {
      if (this.deal) {
        this.formData = {
          title: this.deal.title || '',
          description: this.deal.description || '',
          order_start_date: this.formatDateTimeLocal(this.deal.order_start_date),
          order_end_date: this.formatDateTimeLocal(this.deal.order_end_date),
          pickup_date: this.formatDateOnly(this.deal.pickup_date),
          status: this.deal.status || 'draft',
          online_payment_enabled: !!this.deal.online_payment_enabled
        }

        if (this.deal.products && this.deal.products.length > 0) {
          this.selectedProducts = this.deal.products.map(product => this.dealProductSelection(product))
        }
      }
    },
    loadCopyData() {
      if (!this.copyFrom) return

      this.formData.description = this.copyFrom.description || ''
      this.formData.online_payment_enabled = !!this.copyFrom.online_payment_enabled

      if (this.copyFrom.products && this.copyFrom.products.length > 0) {
        this.selectedProducts = this.copyFrom.products.map(product => this.dealProductSelection(product))
      }
    },
    formatDateTimeLocal(dateString) {
      if (!dateString) return ''
      const date = new Date(dateString)
      const year = date.getFullYear()
      const month = String(date.getMonth() + 1).padStart(2, '0')
      const day = String(date.getDate()).padStart(2, '0')
      const hours = String(date.getHours()).padStart(2, '0')
      const minutes = String(date.getMinutes()).padStart(2, '0')
      return `${year}-${month}-${day}T${hours}:${minutes}`
    },
    formatDateOnly(dateString) {
      if (!dateString) return ''
      const date = new Date(dateString)
      const year = date.getFullYear()
      const month = String(date.getMonth() + 1).padStart(2, '0')
      const day = String(date.getDate()).padStart(2, '0')
      return `${year}-${month}-${day}`
    },
    toggleProduct(product) {
      const index = this.selectedProducts.findIndex(p => this.sameId(p.id, product.id))
      if (index >= 0) {
        this.selectedProducts.splice(index, 1)
        this.ensureStockFilterVisible()
      } else {
        const selected = {
          id: product.id,
          name: product.name,
          price: product.price,
          category_id: product.category_id || (product.category && product.category.id) || null,
          category: product.category || null,
          variants: product.variants || [],
          deal_stock_limit: null,
          variant_stock_limits: {},
          is_discount: false
        }
        this.selectedProducts.push(selected)
        this.revealSelectedInStock(selected)
      }
    },
    isProductSelected(productId) {
      return this.selectedProducts.some(p => this.sameId(p.id, productId))
    },
    ensureStockFilterVisible() {
      if (this.stockCategoryFilter === 'all') return
      const options = this.selectedCategoryOptions
      if (this.stockCategoryFilter === 'none') {
        if (!options.uncategorized) this.stockCategoryFilter = 'all'
        return
      }
      const stillThere = options.list.some((category) => this.sameId(category.id, this.stockCategoryFilter))
      if (!stillThere) this.stockCategoryFilter = 'all'
    },
    removeProduct(index) {
      this.selectedProducts.splice(index, 1)
    },
    productHasCatalogSale(productId) {
      const product = this.availableProducts.find(p => this.sameId(p.id, productId))
      if (!product) return this.productsLoading
      const pd = product.pricing_data || {}
      if (product.pricing_type === 'per_item') {
        if (product.variants_share_price === false) {
          return (product.variants || []).some(v => v.sale_price != null && v.sale_price !== '')
        }
        return pd.sale_price != null && pd.sale_price !== ''
      }
      if (product.pricing_type === 'unit_weight' || product.pricing_type === 'bundled_weight') {
        return pd.sale_price_per_unit != null && pd.sale_price_per_unit !== ''
      }
      if (product.pricing_type === 'weight_range') {
        const off = pd.sale_amount_off
        return off != null && off !== '' && Number(off) > 0
      }
      return false
    },
    dealProductSelection(product) {
      const limits = {}
      const raw = product.variant_stock_limits || {}
      Object.keys(raw).forEach((key) => {
        if (typeof raw[key] === 'number') limits[key] = raw[key]
      })
      return {
        id: product.id,
        name: product.name,
        price: product.price,
        category_id: product.category_id || (product.category && product.category.id) || null,
        category: product.category || null,
        variants: product.variants || [],
        deal_stock_limit: typeof product.deal_stock_limit === 'number' ? product.deal_stock_limit : null,
        variant_stock_limits: limits,
        is_discount: !!product.is_discount
      }
    },
    variantsFor(selected) {
      const catalog = this.availableProducts.find(product => this.sameId(product.id, selected.id))
      const source = catalog?.variants?.length ? catalog.variants : (selected.variants || [])
      return source.filter(variant => variant.is_active !== false)
    },
    variantStockValue(selected, variantId) {
      const limits = selected.variant_stock_limits || {}
      const value = limits[variantId] ?? limits[String(variantId)]
      return value === null || value === undefined ? '' : value
    },
    handleVariantStockInput(index, variantId, event) {
      const value = event.target.value
      const limits = { ...(this.selectedProducts[index].variant_stock_limits || {}) }
      delete limits[variantId]
      delete limits[String(variantId)]
      if (value !== '' && value !== null && value !== undefined) {
        const numValue = parseInt(value, 10)
        limits[variantId] = !isNaN(numValue) && numValue >= 0 ? numValue : 0
      }
      this.selectedProducts[index].variant_stock_limits = limits
    },
    handleStockLimitInput(index, event) {
      const value = event.target.value
      if (value === '' || value === null || value === undefined) {
        this.selectedProducts[index].deal_stock_limit = null
      } else {
        const numValue = parseInt(value, 10)
        if (!isNaN(numValue) && numValue >= 0) {
          this.selectedProducts[index].deal_stock_limit = numValue
        } else if (numValue < 0) {
          this.selectedProducts[index].deal_stock_limit = 0
        }
      }
    },
    onDescriptionTab(event) {
      event.preventDefault()
      const el = event.target
      const value = this.formData.description || ''
      const start = el.selectionStart
      const end = el.selectionEnd
      const indent = '  '
      const lineStart = value.lastIndexOf('\n', start - 1) + 1
      const nextBreak = value.indexOf('\n', end)
      const lineEnd = nextBreak === -1 ? value.length : nextBreak
      const lines = value.slice(lineStart, lineEnd).split('\n')
      const nextLines = event.shiftKey
        ? lines.map((line) => (line.startsWith(indent) ? line.slice(indent.length) : line.replace(/^ /, '')))
        : lines.map((line) => indent + line)
      const nextBlock = nextLines.join('\n')
      this.formData.description = value.slice(0, lineStart) + nextBlock + value.slice(lineEnd)
      const cursor = start === end && !event.shiftKey
        ? start + indent.length
        : lineStart + nextBlock.length
      const selectionStart = start === end && !event.shiftKey ? cursor : lineStart
      this.$nextTick(() => {
        el.selectionStart = selectionStart
        el.selectionEnd = cursor
      })
    },
    async submitForm() {
      if (this.infoIncomplete) {
        this.submitAttempted = true
        this.error = '请先补全标题、开团时间、截单时间和取货日期'
        this.activeTab = 'info'
        this.$nextTick(() => {
          const order = ['title', 'order_start_date', 'order_end_date', 'pickup_date']
          const field = order.find((name) => this.isFieldMissing(name))
          const el = field ? this.$el.querySelector('#' + field) : null
          if (el && el.focus) el.focus()
          if (this.$refs.formScroll) this.$refs.formScroll.scrollTop = 0
        })
        return
      }

      this.submitting = true
      this.error = null

      try {
        const data = {
          title: this.formData.title,
          description: this.formData.description,
          order_start_date: this.formData.order_start_date ? this.formData.order_start_date + ':00' : null,
          order_end_date: this.formData.order_end_date ? this.formData.order_end_date + ':00' : null,
          pickup_date: this.formData.pickup_date || null,
          status: this.formData.status,
          online_payment_enabled: !!this.formData.online_payment_enabled,
          products: this.selectedProducts.map(p => {
            const stockLimit = p.deal_stock_limit
            const finalStockLimit = (stockLimit === '' || stockLimit === null || stockLimit === undefined || isNaN(stockLimit))
              ? null
              : stockLimit
            const variantStockLimits = {}
            Object.entries(p.variant_stock_limits || {}).forEach(([id, value]) => {
              if (value === '' || value === null || value === undefined || Number.isNaN(Number(value))) return
              variantStockLimits[String(id)] = Number(value)
            })
            return {
              product_id: p.id,
              deal_stock_limit: finalStockLimit,
              variant_stock_limits: Object.keys(variantStockLimits).length ? variantStockLimits : null,
              is_discount: !!p.is_discount
            }
          })
        }

        if (this.editingDeal) {
          await apiClient.put(`/admin/group-deals/${this.deal.id}`, data)
        } else {
          await apiClient.post('/admin/group-deals', data)
        }

        this.$emit('saved')
        this.close()
      } catch (error) {
        this.error = error.response?.data?.message || error.response?.data?.error || '保存失败'
        console.error('Save group deal error:', error)
      } finally {
        this.submitting = false
      }
    },
    close() {
      this.$emit('close')
    }
  }
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: var(--md-spacing-md);
  overflow: hidden;
  overscroll-behavior: none;
}

.modal-container {
  background: var(--surface-page);
  border-radius: var(--md-radius-lg);
  width: 100%;
  max-width: 600px;
  height: min(860px, calc(100vh - 32px));
  max-height: calc(100vh - 32px);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  box-shadow: var(--md-elevation-4);
}

.modal-container.large {
  max-width: 900px;
}

.modal-chrome {
  flex-shrink: 0;
  background: var(--surface-card);
  border-bottom: 1px solid var(--border-default);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--md-spacing-md);
  padding: var(--md-spacing-md) var(--md-spacing-lg) 10px;
  padding-top: calc(var(--md-spacing-md) + var(--app-safe-top, env(safe-area-inset-top, 0px)));
  position: relative;
}

.modal-header::before {
  content: '';
  position: absolute;
  top: calc(-1 * env(safe-area-inset-top));
  left: 0;
  right: 0;
  height: env(safe-area-inset-top);
  background: var(--surface-card);
}

.modal-header-text {
  min-width: 0;
  flex: 1;
}

.modal-header h2 {
  font-size: var(--md-title-size);
  color: var(--text-primary);
  font-weight: 600;
  margin: 0;
  line-height: 1.3;
}

.modal-subtitle {
  margin: 0.2rem 0 0;
  font-size: var(--md-label-size);
  color: var(--text-secondary);
  line-height: 1.35;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.close-btn {
  background: none;
  border: none;
  cursor: pointer;
  width: 40px;
  height: 40px;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--md-radius-sm);
  flex-shrink: 0;
}

.close-btn svg {
  width: 22px;
  height: 22px;
}

.close-btn:hover {
  background: var(--surface-subtle);
  color: var(--text-primary);
}

.deal-tabs {
  display: flex;
  gap: 4px;
  margin: 0 16px 12px;
  padding: 4px;
  background: var(--surface-subtle);
  border-radius: 12px;
}

.deal-tab {
  flex: 1;
  max-width: 160px;
  min-height: 40px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  border: 0;
  border-radius: 9px;
  background: transparent;
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.deal-tab.active {
  background: var(--surface-card);
  color: var(--brand-ink);
  box-shadow: 0 1px 2px rgba(48, 44, 41, 0.08);
}

.deal-tab.attention:not(.active) {
  color: var(--warning-text);
}

.deal-tab:focus-visible {
  outline: 2px solid var(--brand-ink);
  outline-offset: 1px;
}

.tab-count {
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 999px;
  background: var(--brand-tint-strong);
  color: var(--brand-ink);
  font-size: 11px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  line-height: 18px;
}

.tab-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--warning-text);
}

.group-deal-form {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.form-scroll {
  flex: 1;
  min-height: 0;
  min-width: 0;
  overflow-x: hidden;
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
  overscroll-behavior: contain;
  touch-action: pan-y;
  background: var(--surface-page);
}

.info-stack {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 12px 16px 20px;
}

.sheet {
  background: var(--surface-card);
  border: 1px solid var(--border-default);
  border-radius: 14px;
  overflow: hidden;
}

.sheet-row {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 52px;
  padding: 6px 12px;
}

.sheet-row + .sheet-row {
  border-top: 1px solid var(--border-default);
}

.sheet-row-top {
  align-items: flex-start;
  padding-top: 10px;
  padding-bottom: 10px;
}

.sheet-label {
  flex: 0 0 5rem;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-secondary);
  white-space: nowrap;
}

.sheet-row-top .sheet-label {
  padding-top: 10px;
}

.req {
  color: var(--warning-text);
  margin-left: 1px;
}

.sheet-row.field-missing .sheet-label {
  color: var(--warning-text);
}

.sheet-input {
  flex: 1;
  min-width: 0;
  width: 100%;
  min-height: 40px;
  padding: 8px 10px;
  border: 1px solid transparent;
  border-radius: 10px;
  background: var(--surface-page);
  color: var(--text-primary);
  font-family: inherit;
  font-size: 16px;
  box-sizing: border-box;
}

.sheet-textarea {
  resize: vertical;
  min-height: 140px;
  line-height: 1.5;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  tab-size: 2;
}

.sheet-input:focus {
  outline: none;
  border-color: var(--brand-ink);
  background: var(--surface-card);
  box-shadow: 0 0 0 3px var(--brand-focus);
}

.sheet-row.field-missing .sheet-input {
  border-color: var(--md-primary);
  background: rgba(240, 168, 0, 0.08);
}

.pay-toggle {
  flex: 1;
  min-width: 0;
  min-height: 40px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 10px;
  border: 1px solid var(--border-default);
  border-radius: 10px;
  background: var(--surface-page);
  color: var(--text-primary);
  font-family: inherit;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  text-align: left;
}

.pay-toggle.on {
  background: var(--brand-tint);
  border-color: var(--md-primary);
}

.pay-toggle-track {
  width: 36px;
  height: 22px;
  border-radius: 999px;
  background: #d5ccc2;
  position: relative;
  flex-shrink: 0;
}

.pay-toggle.on .pay-toggle-track {
  background: var(--md-primary);
}

.pay-toggle-knob {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: white;
  transition: transform 0.15s ease;
}

.pay-toggle.on .pay-toggle-knob {
  transform: translateX(14px);
}

.pay-toggle-text {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sheet-note {
  margin: 8px 4px 0;
  font-size: 12px;
  line-height: 1.45;
  color: var(--text-secondary);
}

.picker-toolbar,
.stock-head {
  position: sticky;
  top: 0;
  z-index: 2;
  background: var(--surface-page);
}

.picker-toolbar {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
  max-width: 100%;
  padding: 10px 12px 8px;
  border-bottom: 1px solid var(--border-default);
}

.search-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.search-box {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 6px;
  height: 40px;
  padding: 0 10px;
  background: var(--surface-card);
  border: 1px solid var(--border-default);
  border-radius: 10px;
}

.search-box:focus-within {
  border-color: var(--brand-ink);
  box-shadow: 0 0 0 3px var(--brand-focus);
}

.search-icon {
  width: 16px;
  height: 16px;
  color: var(--text-secondary);
  flex-shrink: 0;
}

.search-box input {
  flex: 1;
  min-width: 0;
  border: 0;
  background: transparent;
  font-family: inherit;
  font-size: 16px;
  color: var(--text-primary);
  outline: none;
}

.search-box input::-webkit-search-cancel-button {
  -webkit-appearance: none;
}

.clear-search {
  border: 0;
  background: transparent;
  color: var(--text-secondary);
  font-size: 18px;
  line-height: 1;
  width: 24px;
  height: 24px;
  cursor: pointer;
}

.selected-toggle {
  flex-shrink: 0;
  height: 40px;
  padding: 0 10px;
  border-radius: 10px;
  border: 1px solid var(--border-default);
  background: var(--surface-card);
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 13px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.selected-toggle.on {
  background: var(--brand-ink);
  border-color: var(--brand-ink);
  color: white;
}

.chip-scroller {
  min-width: 0;
  max-width: 100%;
  margin: 0 -12px;
  overflow-x: auto;
  overscroll-behavior-x: contain;
  -webkit-overflow-scrolling: touch;
  touch-action: pan-x;
  scrollbar-width: none;
}

.chip-scroller::-webkit-scrollbar {
  display: none;
}

.chip-row {
  display: flex;
  gap: 6px;
  width: max-content;
  padding: 0 12px 2px;
}

.chip {
  border: 1px solid var(--border-default);
  background: var(--surface-card);
  color: var(--text-secondary);
  border-radius: 999px;
  padding: 6px 12px;
  font-family: inherit;
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.chip.on {
  background: var(--brand-ink);
  border-color: var(--brand-ink);
  color: white;
}

.filter-count {
  margin: 0;
  font-size: 12px;
  color: var(--text-secondary);
}

.pick-list {
  background: var(--surface-card);
}

.pick-row {
  display: grid;
  grid-template-columns: 22px minmax(0, 1fr) auto;
  gap: 10px;
  align-items: center;
  min-height: 48px;
  padding: 6px 12px;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.pick-row + .pick-row {
  border-top: 1px solid var(--border-default);
}

.pick-row.selected {
  background: var(--brand-tint);
}

.pick-row:focus-visible {
  outline: 2px solid var(--brand-ink);
  outline-offset: -2px;
}

.pick-box {
  width: 20px;
  height: 20px;
  border-radius: 6px;
  border: 1.5px solid var(--md-outline);
  display: grid;
  place-items: center;
  color: var(--text-on-brand);
  background: var(--surface-card);
}

.pick-row.selected .pick-box {
  background: var(--md-primary);
  border-color: var(--md-primary);
}

.pick-box svg {
  width: 14px;
  height: 14px;
}

.pick-name {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

.pick-title {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

.pick-row.is-inactive .pick-title {
  color: var(--text-secondary);
}

.pick-cat {
  flex-shrink: 0;
  max-width: 4.5rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 11px;
  font-weight: 600;
  color: var(--text-secondary);
}

.pick-flag {
  flex-shrink: 0;
  font-size: 10px;
  font-weight: 700;
  color: var(--warning-text);
  background: var(--warning-bg);
  border-radius: 4px;
  padding: 1px 4px;
}

.pick-price {
  font-size: 13px;
  font-variant-numeric: tabular-nums;
  color: var(--text-secondary);
  white-space: nowrap;
}

.stock-head {
  border-bottom: 1px solid var(--border-default);
}

.stock-head .picker-toolbar {
  position: static;
  border-bottom: 0;
  background: transparent;
}

.stock-legend {
  margin: 0;
  padding: 0 16px 10px;
  font-size: 12px;
  line-height: 1.45;
  color: var(--text-secondary);
}

.stock-head .picker-toolbar + .stock-legend {
  padding-top: 0;
}

.stock-head > .stock-legend {
  padding-top: 10px;
}

.stock-list {
  background: var(--surface-card);
}

.stock-item + .stock-item {
  border-top: 1px solid var(--border-default);
}

.stock-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 4.25rem 2.25rem 2rem;
  column-gap: 6px;
  align-items: center;
  min-height: 48px;
  padding: 4px 8px 4px 12px;
}

.stock-row.is-variant {
  min-height: 40px;
  background: var(--surface-page);
}

.stock-name {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

.stock-row.is-variant .stock-name {
  margin-left: 8px;
  padding-left: 8px;
  border-left: 2px solid var(--border-default);
}

.stock-title {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

.stock-row.is-variant .stock-title {
  font-weight: 500;
  color: var(--text-secondary);
}

.stock-tag {
  flex-shrink: 0;
  font-size: 10px;
  font-weight: 700;
  color: var(--text-secondary);
  background: var(--surface-subtle);
  border-radius: 4px;
  padding: 1px 4px;
}

.stock-input {
  width: 100%;
  height: 40px;
  padding: 0 4px;
  border: 1px solid var(--border-default);
  border-radius: 8px;
  background: var(--surface-page);
  color: var(--text-primary);
  text-align: center;
  font-family: inherit;
  font-size: 16px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  box-sizing: border-box;
}

.stock-row.is-variant .stock-input {
  background: var(--surface-card);
}

.stock-input:focus {
  outline: none;
  border-color: var(--brand-ink);
  box-shadow: 0 0 0 3px var(--brand-focus);
}

.stock-input::placeholder {
  font-weight: 500;
  font-size: 13px;
  color: #b7aea4;
}

.stock-input::-webkit-outer-spin-button,
.stock-input::-webkit-inner-spin-button {
  -webkit-appearance: none;
  margin: 0;
}

.stock-input {
  -moz-appearance: textfield;
  appearance: textfield;
}

.discount-pill,
.remove-btn {
  width: 2.25rem;
  height: 40px;
  border-radius: 8px;
  font-family: inherit;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.discount-pill {
  border: 1px solid var(--border-default);
  background: var(--surface-card);
  color: var(--text-secondary);
  font-size: 14px;
  font-weight: 700;
}

.discount-pill.on {
  background: var(--md-primary);
  border-color: transparent;
  color: var(--text-on-brand);
}

.discount-pill.warn {
  background: #ffebee;
  border-color: #c62828;
  color: #c62828;
}

.remove-btn {
  width: 2rem;
  border: 0;
  background: transparent;
  color: var(--text-secondary);
  font-size: 20px;
  line-height: 1;
}

.remove-btn:hover {
  color: #c62828;
  background: #ffebee;
}

.stock-warn {
  margin: 0;
  padding: 0 12px 8px;
  font-size: 12px;
  line-height: 1.4;
  color: #c62828;
}

.empty-block {
  padding: 36px 20px;
  text-align: center;
  color: var(--text-secondary);
  font-size: 14px;
}

.empty-block p {
  margin: 0;
}

.text-action {
  margin-top: 12px;
  border: 0;
  background: var(--brand-ink);
  color: white;
  font-family: inherit;
  font-size: 14px;
  font-weight: 600;
  border-radius: 999px;
  padding: 8px 14px;
  cursor: pointer;
}

.form-footer {
  flex-shrink: 0;
  background: var(--surface-card);
  border-top: 1px solid var(--border-default);
  box-shadow: 0 -6px 16px rgba(48, 44, 41, 0.05);
  padding-bottom: env(safe-area-inset-bottom, 0px);
}

.error-message {
  margin: 10px 16px 0;
  background: #ffebee;
  color: #c62828;
  padding: 10px 12px;
  border-radius: var(--md-radius-md);
  font-size: 13px;
  font-weight: 600;
  border-left: 4px solid #c62828;
}

.form-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  padding: 10px 16px 12px;
}

.cancel-btn,
.submit-btn {
  min-height: 44px;
  padding: 0 18px;
  border: none;
  border-radius: 12px;
  font-family: inherit;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
}

.cancel-btn {
  background: var(--surface-subtle);
  color: var(--text-primary);
}

.cancel-btn:hover {
  background: var(--border-default);
}

.submit-btn {
  min-width: 140px;
  background: var(--md-primary);
  color: var(--text-on-brand);
}

.submit-btn:hover:not(:disabled) {
  background: var(--brand-hover);
}

.submit-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

@media (min-width: 840px) {
  .info-stack {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
    align-items: start;
    padding: 16px 20px 24px;
  }

  .panel-products {
    padding-bottom: 16px;
  }

  .picker-toolbar {
    margin: 0 16px;
    padding-left: 0;
    padding-right: 0;
  }

  .chip-scroller {
    margin: 0;
  }

  .chip-row {
    padding-left: 0;
    padding-right: 0;
  }

  .pick-list {
    display: grid;
    grid-template-columns: 1fr 1fr;
    margin: 0 16px;
    border: 1px solid var(--border-default);
    border-radius: 14px;
    overflow: hidden;
  }

  .pick-list .pick-row:nth-child(2) {
    border-top: 0;
  }

  .pick-list .pick-row:nth-child(odd) {
    border-right: 1px solid var(--border-default);
  }

  .stock-list {
    margin: 0 16px 16px;
    border: 1px solid var(--border-default);
    border-radius: 14px;
    overflow: hidden;
  }
}

@media (max-width: 768px) {
  .modal-overlay {
    padding: 0;
    align-items: stretch;
  }

  .modal-container,
  .modal-container.large {
    max-width: 100%;
    height: 100vh;
    max-height: 100vh;
    border-radius: 0;
  }

  .deal-tab {
    max-width: none;
    font-weight: 600;
  }

  .form-actions {
    justify-content: stretch;
  }

  .cancel-btn {
    flex: 0 0 auto;
    min-width: 88px;
  }

  .submit-btn {
    flex: 1;
    min-width: 0;
  }
}

@supports (height: 100dvh) {
  @media (max-width: 768px) {
    .modal-container,
    .modal-container.large {
      height: 100dvh;
      max-height: 100dvh;
    }
  }
}
</style>
