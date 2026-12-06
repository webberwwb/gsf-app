<template>
  <div v-if="show" class="modal-overlay" @click.self="close">
    <div class="modal-container">
      <div class="modal-header">
        <h2>{{ editingProduct ? '编辑商品' : '添加商品' }}</h2>
        <button @click="close" class="close-btn">
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <form @submit.prevent="submitForm" class="product-form">
        <!-- Images Upload -->
        <div class="form-group">
          <label>商品图片 (可上传多张)</label>
          <div class="image-upload-section">
            <div v-if="imagePreviews.length > 0" class="images-preview-grid">
              <div v-for="(preview, index) in imagePreviews" :key="index" class="image-preview-item">
                <img :src="preview" alt="Preview" />
                <button type="button" @click="removeImage(index)" class="remove-image-btn">×</button>
              </div>
            </div>
            <div class="image-upload-placeholder">
              <input
                ref="fileInput"
                type="file"
                accept="image/*"
                multiple
                @change="handleImageSelect"
                class="file-input"
                id="image-upload"
              />
              <label for="image-upload" class="upload-label">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
                <span>点击上传图片 (可多选)</span>
              </label>
            </div>
            <div v-if="uploading" class="upload-progress">
              <span>上传中... {{ uploadProgress }}%</span>
            </div>
          </div>
        </div>

        <!-- Product Name -->
        <div class="form-group">
          <label for="name">商品名称 *</label>
          <input
            id="name"
            v-model="formData.name"
            type="text"
            required
            placeholder="请输入商品名称"
            class="form-input"
          />
        </div>

        <!-- Description -->
        <div class="form-group">
          <label for="description">商品描述</label>
          <textarea
            id="description"
            v-model="formData.description"
            rows="4"
            placeholder="请输入商品描述"
            class="form-textarea"
          ></textarea>
        </div>

        <!-- Pricing Type -->
        <div class="form-group">
          <label for="pricing_type">定价方式 *</label>
          <select
            id="pricing_type"
            v-model="formData.pricing_type"
            @change="onPricingTypeChange"
            class="form-input"
            required
          >
            <option value="per_item">按件计价</option>
            <option value="weight_range">按重量区间计价</option>
            <option value="unit_weight">按单位重量计价</option>
            <option value="bundled_weight">按份计价（可变重量）</option>
          </select>
        </div>

        <!-- Per Item Pricing -->
        <div v-if="formData.pricing_type === 'per_item'">
          <div class="form-group">
            <label for="price">{{ perItemPriceLabel }}</label>
            <input
              id="price"
              v-model.number="formData.pricing_data.price"
              type="number"
              step="0.01"
              min="0"
              required
              placeholder="0.00"
              class="form-input"
            />
            <small class="form-hint">{{ formData.variants_share_price ? '商品的标准价格（团购折扣时作为划线原价）' : '列表展示价；各规格使用自己的价格' }}</small>
          </div>
          <div v-if="formData.variants_share_price" class="form-group">
            <label for="sale_price">促销价 ($)</label>
            <input
              id="sale_price"
              v-model.number="formData.pricing_data.sale_price"
              type="number"
              step="0.01"
              min="0"
              placeholder="0.00"
              class="form-input"
            />
            <small class="form-hint">仅在团购中勾选「本团折扣」时对顾客生效</small>
          </div>
          <div class="form-group">
            <label>数量优惠（满件单价，可选）</label>
            <div v-for="(brk, index) in formData.pricing_data.quantity_breaks" :key="'brk-' + index" class="variant-row">
              <input v-model.number="brk.min_qty" type="number" min="2" step="1" placeholder="满件数" class="form-input variant-name" />
              <input v-model.number="brk.price" type="number" step="0.01" min="0" placeholder="每件价格" class="form-input variant-delta" />
              <button type="button" @click="removeQuantityBreak(index)" class="remove-range-btn">×</button>
            </div>
            <button type="button" @click="addQuantityBreak" class="add-range-btn">+ 添加满件价</button>
            <small class="form-hint">例如：单件 $10，满 3 件 $8。规格混买按同一商品总件数计算。</small>
          </div>
        </div>

        <!-- Weight Range Pricing -->
        <div v-if="formData.pricing_type === 'weight_range'" class="form-group">
          <label>重量区间价格 (磅)</label>
          <div v-for="(range, index) in formData.pricing_data.ranges" :key="index" class="weight-range-item">
            <div class="range-inputs">
              <input
                v-model.number="range.min"
                type="number"
                step="0.1"
                min="0"
                placeholder="最小重量"
                class="form-input"
              />
              <span>至</span>
              <input
                v-model.number="range.max"
                type="number"
                step="0.1"
                min="0"
                placeholder="最大重量 (留空表示以上)"
                class="form-input"
              />
              <span>磅:</span>
              <input
                v-model.number="range.price"
                type="number"
                step="0.01"
                min="0"
                placeholder="价格"
                class="form-input"
                required
              />
              <span>$</span>
              <button
                v-if="formData.pricing_data.ranges.length > 1"
                type="button"
                @click="removeWeightRange(index)"
                class="remove-range-btn"
              >
                删除
              </button>
            </div>
          </div>
          <button
            type="button"
            @click="addWeightRange"
            class="add-range-btn"
          >
            + 添加区间
          </button>
          <div class="form-group" style="margin-top: 12px;">
            <label for="sale_amount_off">每档减免 ($)</label>
            <input
              id="sale_amount_off"
              v-model.number="formData.pricing_data.sale_amount_off"
              type="number"
              step="0.01"
              min="0"
              placeholder="0.00"
              class="form-input"
            />
            <small class="form-hint">仅在团购勾选「本团折扣」时生效，每个重量区间减同样的金额</small>
          </div>
        </div>

        <!-- Unit Weight Pricing -->
        <div v-if="formData.pricing_type === 'unit_weight'" class="form-row">
          <div class="form-group">
            <label for="price_per_unit">单价 ($) *</label>
            <input
              id="price_per_unit"
              v-model.number="formData.pricing_data.price_per_unit"
              type="number"
              step="0.01"
              min="0"
              required
              placeholder="0.00"
              class="form-input"
            />
          </div>
          <div class="form-group">
            <label for="sale_price_per_unit">促销单价 ($)</label>
            <input
              id="sale_price_per_unit"
              v-model.number="formData.pricing_data.sale_price_per_unit"
              type="number"
              step="0.01"
              min="0"
              placeholder="0.00"
              class="form-input"
            />
            <small class="form-hint">仅在团购中勾选「本团折扣」时对顾客生效</small>
          </div>
          <div class="form-group">
            <label for="unit">单位 *</label>
            <select
              id="unit"
              v-model="formData.pricing_data.unit"
              class="form-input"
              required
            >
              <option value="lb">磅 (lb)</option>
              <option value="kg">千克 (kg)</option>
            </select>
          </div>
        </div>

        <!-- Bundled Weight Pricing -->
        <div v-if="formData.pricing_type === 'bundled_weight'" class="form-group">
          <div class="form-row">
            <div class="form-group">
              <label for="bundled_price_per_unit">单价 ($) *</label>
              <input
                id="bundled_price_per_unit"
                v-model.number="formData.pricing_data.price_per_unit"
                type="number"
                step="0.01"
                min="0"
                required
                placeholder="0.00"
                class="form-input"
              />
              <small class="form-hint">每磅价格</small>
            </div>
            <div class="form-group">
              <label for="bundled_sale_price_per_unit">促销单价 ($)</label>
              <input
                id="bundled_sale_price_per_unit"
                v-model.number="formData.pricing_data.sale_price_per_unit"
                type="number"
                step="0.01"
                min="0"
                placeholder="0.00"
                class="form-input"
              />
              <small class="form-hint">仅在团购中勾选「本团折扣」时对顾客生效</small>
            </div>
            <div class="form-group">
              <label for="bundled_unit">单位 *</label>
              <select
                id="bundled_unit"
                v-model="formData.pricing_data.unit"
                class="form-input"
                required
              >
                <option value="lb">磅 (lb)</option>
                <option value="kg">千克 (kg)</option>
              </select>
            </div>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label for="min_weight">最小重量 *</label>
              <input
                id="min_weight"
                v-model.number="formData.pricing_data.min_weight"
                type="number"
                step="0.1"
                min="0"
                required
                placeholder="7"
                class="form-input"
              />
              <small class="form-hint">每份最小重量</small>
            </div>
            <div class="form-group">
              <label for="max_weight">最大重量 *</label>
              <input
                id="max_weight"
                v-model.number="formData.pricing_data.max_weight"
                type="number"
                step="0.1"
                min="0"
                required
                placeholder="15"
                class="form-input"
              />
              <small class="form-hint">每份最大重量</small>
            </div>
          </div>
          <div class="form-hint" style="margin-top: 8px;">
            用户只能按份购买，每份重量在最小和最大重量之间。下单时按最低重量估算价格，取货时根据最终称重结算。
          </div>
        </div>

        <!-- Variants -->
        <div class="form-section">
          <h3 class="section-title">规格选项</h3>
          <p class="form-hint section-hint">用户可混买多种规格（每种规格单独计数量）</p>
          <label v-if="formData.pricing_type === 'per_item'" class="checkbox-label" style="margin-bottom: 0.75rem;">
            <input type="checkbox" v-model="formData.variants_share_price" class="checkbox-input" />
            <span>规格同价（取消勾选后为每个规格单独定价）</span>
          </label>
          <div v-for="(variant, index) in formData.variants" :key="index" class="variant-block">
            <div class="variant-row">
              <input v-model="variant.name" type="text" placeholder="规格名称" class="form-input variant-name" />
              <input
                v-if="formData.pricing_type === 'per_item' && !formData.variants_share_price"
                v-model.number="variant.price"
                type="number"
                step="0.01"
                min="0"
                placeholder="规格价格"
                class="form-input variant-delta"
              />
              <input
                v-if="formData.pricing_type === 'per_item' && !formData.variants_share_price"
                v-model.number="variant.sale_price"
                type="number"
                step="0.01"
                min="0"
                placeholder="促销价"
                class="form-input variant-delta"
              />
              <input
                v-if="formData.pricing_type !== 'per_item' || formData.variants_share_price"
                v-model.number="variant.price_delta"
                type="number"
                step="0.01"
                placeholder="价格增减"
                class="form-input variant-delta"
              />
              <button type="button" @click="removeVariant(index)" class="remove-range-btn">×</button>
            </div>
            <label class="form-group">
              <span class="form-label">规格说明（可选）</span>
              <textarea
                v-model="variant.description"
                rows="2"
                placeholder="名称保持简短，详细内容填在这里；填写后用户可点击信息图标查看"
                class="form-input"
              ></textarea>
            </label>
            <div
              v-if="formData.pricing_type === 'per_item' && !formData.variants_share_price && (formData.pricing_data.quantity_breaks || []).length"
              class="variant-breaks"
            >
              <span class="form-hint">该规格满件价</span>
              <div v-for="(brk, bidx) in variant.quantity_breaks" :key="'vb-' + index + '-' + bidx" class="variant-row">
                <input v-model.number="brk.min_qty" type="number" min="2" step="1" placeholder="满件数" class="form-input variant-name" />
                <input v-model.number="brk.price" type="number" step="0.01" min="0" placeholder="每件价格" class="form-input variant-delta" />
              </div>
            </div>
          </div>
          <button type="button" @click="addVariant" class="add-range-btn">+ 添加规格</button>
        </div>

        <!-- Substitute -->
        <div class="form-section">
          <h3 class="section-title">替代品</h3>
          <label class="checkbox-label">
            <input type="checkbox" v-model="formData.substitute_enabled" class="checkbox-input" />
            <span>启用替代品（缺货时可替换）</span>
          </label>
          <template v-if="formData.substitute_enabled">
            <div class="form-group">
              <label>替代品名称 *</label>
              <input v-model="formData.substitute_name" type="text" class="form-input" />
            </div>
            <div class="form-group">
              <label>替代品描述</label>
              <textarea v-model="formData.substitute_description" rows="2" class="form-textarea" />
            </div>
            <p class="form-hint">替代品定价方式与主商品相同（{{ pricingTypeLabel }}）</p>
            <div v-if="formData.pricing_type === 'per_item'" class="form-group">
              <label>替代品价格 ($) *</label>
              <input v-model.number="formData.substitute_pricing_data.price" type="number" step="0.01" min="0" class="form-input" />
            </div>
            <div v-else-if="formData.pricing_type === 'weight_range'" class="form-group">
              <label>替代品重量区间价格 (磅)</label>
              <div v-for="(range, sidx) in formData.substitute_pricing_data.ranges" :key="'sub-' + sidx" class="weight-range-item">
                <div class="range-inputs">
                  <input v-model.number="range.min" type="number" step="0.1" min="0" class="form-input" />
                  <span>至</span>
                  <input v-model.number="range.max" type="number" step="0.1" min="0" class="form-input" />
                  <span>磅:</span>
                  <input v-model.number="range.price" type="number" step="0.01" min="0" class="form-input" />
                  <span>$</span>
                  <button v-if="formData.substitute_pricing_data.ranges.length > 1" type="button" @click="removeSubstituteWeightRange(sidx)" class="remove-range-btn">删除</button>
                </div>
              </div>
              <button type="button" @click="addSubstituteWeightRange" class="add-range-btn">+ 添加区间</button>
            </div>
            <div v-else-if="formData.pricing_type === 'unit_weight'" class="form-row">
              <div class="form-group">
                <label>替代品单价 ($) *</label>
                <input v-model.number="formData.substitute_pricing_data.price_per_unit" type="number" step="0.01" min="0" class="form-input" />
              </div>
              <div class="form-group">
                <label>单位</label>
                <select v-model="formData.substitute_pricing_data.unit" class="form-input">
                  <option value="lb">磅 (lb)</option>
                  <option value="kg">千克 (kg)</option>
                </select>
              </div>
            </div>
            <div v-else-if="formData.pricing_type === 'bundled_weight'">
              <div class="form-row">
                <div class="form-group">
                  <label>替代品单价 ($/lb) *</label>
                  <input v-model.number="formData.substitute_pricing_data.price_per_unit" type="number" step="0.01" min="0" class="form-input" />
                </div>
                <div class="form-group">
                  <label>单位</label>
                  <select v-model="formData.substitute_pricing_data.unit" class="form-input">
                    <option value="lb">磅 (lb)</option>
                    <option value="kg">千克 (kg)</option>
                  </select>
                </div>
              </div>
              <div class="form-row">
                <div class="form-group">
                  <label>最小重量 *</label>
                  <input v-model.number="formData.substitute_pricing_data.min_weight" type="number" step="0.1" min="0" class="form-input" />
                </div>
                <div class="form-group">
                  <label>最大重量 *</label>
                  <input v-model.number="formData.substitute_pricing_data.max_weight" type="number" step="0.1" min="0" class="form-input" />
                </div>
              </div>
            </div>
            <div class="form-group">
              <label>替代品图片</label>
              <div v-if="substituteImagePreviews.length" class="images-preview-grid">
                <div v-for="(preview, sidx) in substituteImagePreviews" :key="'sub-' + sidx" class="image-preview-item">
                  <img :src="preview" alt="" />
                  <button type="button" @click="removeSubstituteImage(sidx)" class="remove-image-btn">×</button>
                </div>
              </div>
              <input type="file" accept="image/*" multiple @change="handleSubstituteImageSelect" class="file-input" />
            </div>
          </template>
        </div>

        <!-- Cutting service -->
        <div class="form-section">
          <h3 class="section-title">切分服务</h3>
          <label class="checkbox-label">
            <input type="checkbox" v-model="formData.cutting_enabled" class="checkbox-input" />
            <span>提供切分</span>
          </label>
          <template v-if="formData.cutting_enabled">
            <div class="form-group">
              <label>切分费用 ($/件)</label>
              <input v-model.number="formData.cutting_fee" type="number" step="0.01" min="0" class="form-input" />
              <small class="form-hint">按件收取。不计入免运费门槛，不产生积分。填 0 表示免费切分。</small>
            </div>
          </template>
        </div>

        <!-- Supplier -->
        <div class="form-group">
          <label for="supplier_id">供应商</label>
          <select
            id="supplier_id"
            v-model.number="formData.supplier_id"
            class="form-input"
          >
            <option :value="null">-- 无供应商 --</option>
            <option
              v-for="supplier in suppliers"
              :key="supplier.id"
              :value="supplier.id"
            >
              {{ supplier.name }}
            </option>
          </select>
          <small class="form-hint">选择产品的供应商（可选）</small>
        </div>

        <!-- Category -->
        <div class="form-group">
          <label for="category_id">商品分类</label>
          <select
            id="category_id"
            v-model.number="formData.category_id"
            class="form-input"
          >
            <option :value="null">-- 无分类 --</option>
            <option
              v-for="category in categories"
              :key="category.id"
              :value="category.id"
            >
              {{ category.name }}
            </option>
          </select>
          <small class="form-hint">选择商品分类（可选）</small>
        </div>

        <!-- Active Status -->
        <div class="form-group">
          <label class="checkbox-label">
            <input
              type="checkbox"
              v-model="formData.is_active"
              class="checkbox-input"
            />
            <span>商品上架</span>
          </label>
        </div>

        <!-- Counts Toward Free Shipping -->
        <div class="form-group">
          <label class="checkbox-label">
            <input
              type="checkbox"
              v-model="formData.counts_toward_free_shipping"
              class="checkbox-input"
            />
            <span>计入免运费门槛</span>
          </label>
          <small class="form-hint">取消勾选后，此商品价格不会计入免运费门槛计算</small>
        </div>

        <!-- Error Message -->
        <div v-if="error" class="error-message">
          {{ error }}
        </div>

        <!-- Form Actions -->
        <div class="form-actions">
          <button type="button" @click="close" class="cancel-btn">取消</button>
          <button type="submit" :disabled="submitting || uploading" class="submit-btn">
            <span v-if="submitting">保存中...</span>
            <span v-else>保存</span>
          </button>
        </div>
      </form>
    </div>

    <div v-if="showPriceChoiceModal" class="price-choice-overlay" @click.self="cancelPriceChoice">
      <div class="price-choice-modal" role="dialog" aria-labelledby="price-choice-title">
        <div class="modal-header">
          <h2 id="price-choice-title">未截单订单的价格</h2>
          <button type="button" @click="cancelPriceChoice" class="close-btn" aria-label="关闭">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        <p class="price-choice-lead">这些订单还没截单，商品标价有变动。请逐单选择沿用原价，或改用新标价。未选择前不能保存。促销金额在团购的「本团折扣」里生效。</p>
        <div class="price-choice-list">
          <div v-for="row in priceChoiceOrders" :key="row.order_id" class="price-choice-row">
            <div class="price-choice-main">
              <strong>{{ row.order_number }}</strong>
              <span>{{ row.customer_name || '客户' }}</span>
              <span class="price-choice-deal">{{ row.group_deal_title }}</span>
            </div>
            <div class="price-choice-money">
              <span>原价 ${{ formatChoiceMoney(row.old_total) }}</span>
              <span>新价 ${{ formatChoiceMoney(row.new_total) }}</span>
            </div>
            <div class="price-choice-actions" role="group" :aria-label="row.order_number">
              <button
                type="button"
                class="choice-btn"
                :class="{ selected: priceChoices[row.order_id] === 'old' }"
                @click="setPriceChoice(row.order_id, 'old')"
              >沿用原价</button>
              <button
                type="button"
                class="choice-btn choice-btn-new"
                :class="{ selected: priceChoices[row.order_id] === 'new' }"
                @click="setPriceChoice(row.order_id, 'new')"
              >使用新价</button>
            </div>
          </div>
        </div>
        <div class="form-actions">
          <button type="button" class="cancel-btn" @click="cancelPriceChoice">返回</button>
          <button type="button" class="submit-btn" :disabled="!priceChoicesComplete || submitting" @click="confirmPriceChoices">
            {{ submitting ? '保存中...' : '确认并保存' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import apiClient from '../api/client'

export default {
  name: 'ProductForm',
  props: {
    show: {
      type: Boolean,
      default: false
    },
    product: {
      type: Object,
      default: null
    }
  },
  emits: ['close', 'saved'],
  data() {
    return {
      formData: {
        name: '',
        images: [],
        description: '',
        pricing_type: 'per_item',
        pricing_data: {
          price: null,
          sale_price: null,
          ranges: [{ min: 0, max: null, price: null }],
          sale_amount_off: null,
          price_per_unit: null,
          sale_price_per_unit: null,
          unit: 'lb',
          min_weight: null,
          max_weight: null,
          quantity_breaks: []
        },
        supplier_id: null,
        category_id: null,
        is_active: true,
        counts_toward_free_shipping: true,
        variants_share_price: true,
        variants: [],
        substitute_enabled: false,
        substitute_name: '',
        substitute_description: '',
        substitute_images: [],
        substitute_pricing_data: {
          price: null,
          ranges: [{ min: 0, max: null, price: null }],
          price_per_unit: null,
          unit: 'lb',
          min_weight: null,
          max_weight: null
        },
        cutting_enabled: false,
        cutting_fee: 0
      },
      suppliers: [],
      categories: [],
      imagePreviews: [],
      substituteImagePreviews: [],
      uploading: false,
      uploadProgress: 0,
      submitting: false,
      showPriceChoiceModal: false,
      priceChoiceOrders: [],
      priceChoices: {},
      pendingProductData: null,
      error: null
    }
  },
  computed: {
    editingProduct() {
      return this.product !== null
    },
    priceChoicesComplete() {
      if (!this.priceChoiceOrders.length) return false
      return this.priceChoiceOrders.every((row) => this.priceChoices[row.order_id] === 'old' || this.priceChoices[row.order_id] === 'new')
    },
    pricingTypeLabel() {
      const labels = {
        per_item: '按件计价',
        weight_range: '按重量区间计价',
        unit_weight: '按单位重量计价',
        bundled_weight: '按份计价（可变重量）'
      }
      return labels[this.formData.pricing_type] || this.formData.pricing_type
    },
    perItemPriceLabel() {
      return this.formData.variants_share_price ? '价格 ($) *' : '展示价 / 基准价 ($) *'
    }
  },
  watch: {
    show(newVal) {
      if (newVal) {
        this.resetForm()
        this.fetchSuppliers()
        this.fetchCategories()
        if (this.product) {
          this.loadProductData()
        }
      }
    },
    'formData.variants_share_price'(share) {
      if (!share) this.syncVariantBreakThresholds()
    }
  },
  mounted() {
    this.fetchSuppliers()
    this.fetchCategories()
  },
  methods: {
    defaultSubstitutePricingData(pricingType) {
      if (pricingType === 'per_item') {
        return { price: null }
      }
      if (pricingType === 'weight_range') {
        return { ranges: [{ min: 0, max: null, price: null }] }
      }
      if (pricingType === 'unit_weight') {
        return { price_per_unit: null, unit: 'lb' }
      }
      if (pricingType === 'bundled_weight') {
        return { price_per_unit: null, unit: 'lb', min_weight: null, max_weight: null }
      }
      return { price: null }
    },
    resetForm() {
      this.formData = {
        name: '',
        images: [],
        description: '',
        pricing_type: 'per_item',
        pricing_data: {
          price: null,
          sale_price: null,
          ranges: [{ min: 0, max: null, price: null }],
          sale_amount_off: null,
          price_per_unit: null,
          sale_price_per_unit: null,
          unit: 'lb',
          min_weight: null,
          max_weight: null,
          quantity_breaks: []
        },
        supplier_id: null,
        is_active: true,
        counts_toward_free_shipping: true,
        variants_share_price: true,
        variants: [],
        substitute_enabled: false,
        substitute_name: '',
        substitute_description: '',
        substitute_images: [],
        substitute_pricing_data: this.defaultSubstitutePricingData('per_item'),
        cutting_enabled: false,
        cutting_fee: 0
      }
      this.imagePreviews = []
      this.substituteImagePreviews = []
      this.error = null
      this.uploading = false
      this.uploadProgress = 0
    },
    async fetchSuppliers() {
      try {
        const response = await apiClient.get('/admin/suppliers', {
          params: { per_page: 1000 } // Get all suppliers
        })
        this.suppliers = (response.data.suppliers || []).filter(s => s.is_active)
      } catch (error) {
        console.error('Failed to fetch suppliers:', error)
        this.suppliers = []
      }
    },
    async fetchCategories() {
      try {
        const response = await apiClient.get('/admin/product-categories')
        this.categories = (response.data.categories || []).filter(c => c.is_active)
      } catch (error) {
        console.error('Failed to fetch categories:', error)
        this.categories = []
      }
    },
    loadProductData() {
      if (this.product) {
        const pricingType = this.product.pricing_type || 'per_item'
        let pricingData = this.product.pricing_data || {}
        
        // Handle images: prefer images array, fallback to single image
        let images = []
        if (this.product.images && Array.isArray(this.product.images)) {
          images = this.product.images.filter(img => img) // Filter out null/empty
        } else if (this.product.image) {
          images = [this.product.image]
        }
        
        this.formData = {
          name: this.product.name || '',
          images: images,
          description: this.product.description || '',
          pricing_type: pricingType,
          pricing_data: {
            price: pricingData.price || null,
            sale_price: pricingData.sale_price != null ? pricingData.sale_price : null,
            ranges: pricingData.ranges || [{ min: 0, max: null, price: null }],
            sale_amount_off: pricingData.sale_amount_off != null ? pricingData.sale_amount_off : null,
            price_per_unit: pricingData.price_per_unit || null,
            sale_price_per_unit: pricingData.sale_price_per_unit != null ? pricingData.sale_price_per_unit : null,
            unit: pricingData.unit || 'lb',
            min_weight: pricingData.min_weight || null,
            max_weight: pricingData.max_weight || null,
            quantity_breaks: (pricingData.quantity_breaks || []).map(b => ({
              min_qty: b.min_qty,
              price: b.price
            }))
          },
          supplier_id: this.product.supplier_id || null,
          category_id: this.product.category_id || null,
          is_active: this.product.is_active !== undefined ? this.product.is_active : true,
          counts_toward_free_shipping: this.product.counts_toward_free_shipping !== undefined ? this.product.counts_toward_free_shipping : true,
          variants_share_price: this.product.variants_share_price !== false,
          variants: (this.product.variants || []).map(v => ({
            id: v.id,
            name: v.name,
            description: v.description || '',
            price_delta: v.price_delta || 0,
            price: v.price != null ? v.price : null,
            sale_price: v.sale_price != null ? v.sale_price : null,
            quantity_breaks: (v.quantity_breaks || []).map(b => ({ min_qty: b.min_qty, price: b.price })),
            sort_order: v.sort_order || 0,
            is_active: v.is_active !== false
          })),
          substitute_enabled: !!this.product.substitute_enabled,
          substitute_name: this.product.substitute?.name || this.product.substitute_name || '',
          substitute_description: this.product.substitute?.description || this.product.substitute_description || '',
          substitute_images: this.product.substitute?.images || this.product.substitute_images || [],
          substitute_pricing_data: this.normalizeSubstitutePricingData(pricingType, this.product),
          cutting_enabled: !!this.product.cutting_enabled,
          cutting_fee: this.product.cutting_fee != null ? Number(this.product.cutting_fee) : 0
        }
        this.imagePreviews = [...images]
        this.substituteImagePreviews = [...(this.formData.substitute_images || [])]
      }
    },
    normalizeSubstitutePricingData(pricingType, product) {
      const sub = product.substitute || {}
      let subPd = sub.pricing_data
      if (!subPd) {
        const legacyPrice = sub.price ?? product.substitute_price
        if (legacyPrice != null) {
          subPd = { price: legacyPrice }
        }
      }
      subPd = subPd || {}
      if (pricingType === 'per_item') {
        return { price: subPd.price ?? null }
      }
      if (pricingType === 'weight_range') {
        return {
          ranges: subPd.ranges?.length
            ? subPd.ranges.map(r => ({ ...r }))
            : [{ min: 0, max: null, price: null }]
        }
      }
      if (pricingType === 'unit_weight') {
        return {
          price_per_unit: subPd.price_per_unit ?? null,
          unit: subPd.unit || 'lb'
        }
      }
      if (pricingType === 'bundled_weight') {
        return {
          price_per_unit: subPd.price_per_unit ?? null,
          unit: subPd.unit || 'lb',
          min_weight: subPd.min_weight ?? null,
          max_weight: subPd.max_weight ?? null
        }
      }
      return this.defaultSubstitutePricingData(pricingType)
    },
    onPricingTypeChange() {
      const pricingType = this.formData.pricing_type
      if (pricingType === 'per_item') {
        this.formData.pricing_data = { price: null, sale_price: null, quantity_breaks: [] }
      } else if (pricingType === 'weight_range') {
        this.formData.pricing_data = { ranges: [{ min: 0, max: null, price: null }], sale_amount_off: null }
      } else if (pricingType === 'unit_weight') {
        this.formData.pricing_data = { price_per_unit: null, sale_price_per_unit: null, unit: 'lb' }
      } else if (pricingType === 'bundled_weight') {
        this.formData.pricing_data = {
          price_per_unit: null,
          sale_price_per_unit: null,
          unit: 'lb',
          min_weight: null,
          max_weight: null
        }
      }
      this.formData.substitute_pricing_data = this.defaultSubstitutePricingData(pricingType)
    },
    addWeightRange() {
      if (!this.formData.pricing_data.ranges) {
        this.formData.pricing_data.ranges = []
      }
      const lastRange = this.formData.pricing_data.ranges[this.formData.pricing_data.ranges.length - 1]
      const newMin = lastRange && lastRange.max ? lastRange.max : 0
      this.formData.pricing_data.ranges.push({
        min: newMin,
        max: null,
        price: null
      })
    },
    removeWeightRange(index) {
      this.formData.pricing_data.ranges.splice(index, 1)
    },
    addSubstituteWeightRange() {
      if (!this.formData.substitute_pricing_data.ranges) {
        this.formData.substitute_pricing_data.ranges = []
      }
      const ranges = this.formData.substitute_pricing_data.ranges
      const lastRange = ranges[ranges.length - 1]
      const newMin = lastRange && lastRange.max ? lastRange.max : 0
      ranges.push({ min: newMin, max: null, price: null })
    },
    removeSubstituteWeightRange(index) {
      this.formData.substitute_pricing_data.ranges.splice(index, 1)
    },
    async handleImageSelect(event) {
      const files = Array.from(event.target.files || [])
      if (files.length === 0) return

      // Validate all files
      for (const file of files) {
        if (!file.type.startsWith('image/')) {
          this.error = '请选择图片文件'
          return
        }

        // Validate file size (max 5MB)
        if (file.size > 5 * 1024 * 1024) {
          this.error = '图片大小不能超过 5MB'
          return
        }
      }

      // Upload all files
      for (const file of files) {
        await this.uploadImage(file)
      }

      // Reset file input
      if (this.$refs.fileInput) {
        this.$refs.fileInput.value = ''
      }
    },
    async uploadImage(file) {
      this.uploading = true
      this.uploadProgress = 0
      this.error = null

      try {
        const formData = new FormData()
        formData.append('image', file)

        const response = await apiClient.post('/admin/upload-image', formData, {
          headers: {
            'Content-Type': 'multipart/form-data'
          },
          onUploadProgress: (progressEvent) => {
            if (progressEvent.total) {
              this.uploadProgress = Math.round((progressEvent.loaded * 100) / progressEvent.total)
            }
          }
        })

        const imageUrl = response.data.url
        this.formData.images.push(imageUrl)
        this.imagePreviews.push(imageUrl)
        console.log('Image uploaded:', imageUrl)
      } catch (error) {
        this.error = error.response?.data?.message || error.response?.data?.error || '图片上传失败'
        console.error('Image upload error:', error)
      } finally {
        this.uploading = false
        this.uploadProgress = 0
      }
    },
    removeImage(index) {
      this.formData.images.splice(index, 1)
      this.imagePreviews.splice(index, 1)
    },
    addQuantityBreak() {
      if (!this.formData.pricing_data.quantity_breaks) {
        this.formData.pricing_data.quantity_breaks = []
      }
      this.formData.pricing_data.quantity_breaks.push({ min_qty: 3, price: null })
      this.syncVariantBreakThresholds()
    },
    removeQuantityBreak(index) {
      this.formData.pricing_data.quantity_breaks.splice(index, 1)
      this.syncVariantBreakThresholds()
    },
    syncVariantBreakThresholds() {
      const thresholds = (this.formData.pricing_data.quantity_breaks || [])
        .filter(b => b.min_qty)
        .map(b => parseInt(b.min_qty, 10))
      this.formData.variants.forEach(v => {
        const existing = v.quantity_breaks || []
        v.quantity_breaks = thresholds.map(minQty => {
          const found = existing.find(b => parseInt(b.min_qty, 10) === minQty)
          return { min_qty: minQty, price: found ? found.price : null }
        })
      })
    },
    addVariant() {
      const breaks = (this.formData.pricing_data.quantity_breaks || [])
        .filter(b => b.min_qty)
        .map(b => ({ min_qty: parseInt(b.min_qty, 10), price: null }))
      this.formData.variants.push({
        name: '',
        description: '',
        price_delta: 0,
        price: null,
        sale_price: null,
        quantity_breaks: breaks,
        sort_order: this.formData.variants.length,
        is_active: true
      })
    },
    removeVariant(index) {
      this.formData.variants.splice(index, 1)
    },
    async handleSubstituteImageSelect(event) {
      const files = Array.from(event.target.files || [])
      for (const file of files) {
        if (!file.type.startsWith('image/')) continue
        const formData = new FormData()
        formData.append('image', file)
        const response = await apiClient.post('/admin/upload-image', formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        })
        const url = response.data.url
        this.formData.substitute_images.push(url)
        this.substituteImagePreviews.push(url)
      }
    },
    removeSubstituteImage(index) {
      this.formData.substitute_images.splice(index, 1)
      this.substituteImagePreviews.splice(index, 1)
    },
    async submitForm() {
      this.submitting = true
      this.error = null

      try {
        // Validate per_item pricing
        if (this.formData.pricing_type === 'per_item') {
          if (!this.formData.pricing_data.price && this.formData.variants_share_price) {
            this.error = '请输入价格'
            this.submitting = false
            return
          }
          if (!this.formData.variants_share_price) {
            const named = this.formData.variants.filter(v => (v.name || '').trim())
            if (named.some(v => v.price == null || v.price === '')) {
              this.error = '规格不同价时请为每个规格填写价格'
              this.submitting = false
              return
            }
            if (!this.formData.pricing_data.price && named.length) {
              const prices = named.map(v => parseFloat(v.price)).filter(n => Number.isFinite(n))
              if (prices.length) this.formData.pricing_data.price = Math.min(...prices)
            }
          }
        }

        // Prepare data
        const data = {
          name: this.formData.name,
          pricing_type: this.formData.pricing_type,
          pricing_data: { ...this.formData.pricing_data },
          is_active: this.formData.is_active,
          counts_toward_free_shipping: this.formData.counts_toward_free_shipping,
          variants_share_price: this.formData.pricing_type === 'per_item' ? !!this.formData.variants_share_price : true
        }

        // Clean up pricing_data based on type
        if (this.formData.pricing_type === 'per_item') {
          const breaks = (this.formData.pricing_data.quantity_breaks || [])
            .filter(b => b.min_qty && b.price != null && b.price !== '')
            .map(b => ({ min_qty: parseInt(b.min_qty, 10), price: parseFloat(b.price) }))
          data.pricing_data = {
            price: parseFloat(this.formData.pricing_data.price) || 0
          }
          if (this.formData.pricing_data.sale_price != null && this.formData.pricing_data.sale_price !== '') {
            data.pricing_data.sale_price = parseFloat(this.formData.pricing_data.sale_price)
          }
          if (breaks.length) data.pricing_data.quantity_breaks = breaks
        } else if (this.formData.pricing_type === 'weight_range') {
          // Filter out empty ranges and ensure all have prices
          data.pricing_data.ranges = this.formData.pricing_data.ranges.filter(r => r.price !== null && r.price !== '')
          const off = this.formData.pricing_data.sale_amount_off
          if (off != null && off !== '') {
            data.pricing_data.sale_amount_off = parseFloat(off)
          } else {
            delete data.pricing_data.sale_amount_off
          }
        } else if (this.formData.pricing_type === 'unit_weight') {
          data.pricing_data.price_per_unit = parseFloat(this.formData.pricing_data.price_per_unit) || 0
          data.pricing_data.unit = this.formData.pricing_data.unit
          if (this.formData.pricing_data.sale_price_per_unit != null && this.formData.pricing_data.sale_price_per_unit !== '') {
            data.pricing_data.sale_price_per_unit = parseFloat(this.formData.pricing_data.sale_price_per_unit)
          }
        } else if (this.formData.pricing_type === 'bundled_weight') {
          data.pricing_data.price_per_unit = parseFloat(this.formData.pricing_data.price_per_unit) || 0
          data.pricing_data.unit = this.formData.pricing_data.unit
          data.pricing_data.min_weight = parseFloat(this.formData.pricing_data.min_weight) || 0
          data.pricing_data.max_weight = parseFloat(this.formData.pricing_data.max_weight) || 0
          if (this.formData.pricing_data.sale_price_per_unit != null && this.formData.pricing_data.sale_price_per_unit !== '') {
            data.pricing_data.sale_price_per_unit = parseFloat(this.formData.pricing_data.sale_price_per_unit)
          }
        }

        if (this.formData.images && this.formData.images.length > 0) {
          data.images = this.formData.images
        }
        if (this.formData.description) {
          data.description = this.formData.description
        }
        if (this.formData.supplier_id !== null && this.formData.supplier_id !== '') {
          data.supplier_id = parseInt(this.formData.supplier_id)
        } else {
          data.supplier_id = null
        }
        if (this.formData.category_id) {
          data.category_id = parseInt(this.formData.category_id)
        }

        data.variants = this.formData.variants
          .filter(v => (v.name || '').trim())
          .map((v, i) => {
            const share = data.variants_share_price
            const basePrice = parseFloat(this.formData.pricing_data.price) || 0
            const absolute = v.price != null && v.price !== '' ? parseFloat(v.price) : null
            const row = {
              id: v.id,
              name: v.name.trim(),
              description: (v.description || '').trim() || null,
              sort_order: i,
              is_active: v.is_active !== false,
              price_delta: share ? (parseFloat(v.price_delta) || 0) : (absolute != null ? absolute - basePrice : 0)
            }
            if (!share && this.formData.pricing_type === 'per_item') {
              row.price = absolute
              if (v.sale_price != null && v.sale_price !== '') {
                row.sale_price = parseFloat(v.sale_price)
              }
              const vBreaks = (v.quantity_breaks || [])
                .filter(b => b.min_qty && b.price != null && b.price !== '')
                .map(b => ({ min_qty: parseInt(b.min_qty, 10), price: parseFloat(b.price) }))
              if (vBreaks.length) row.quantity_breaks = vBreaks
            }
            return row
          })
        data.substitute_enabled = !!this.formData.substitute_enabled
        if (data.substitute_enabled) {
          data.substitute_name = this.formData.substitute_name
          data.substitute_description = this.formData.substitute_description
          data.substitute_images = this.formData.substitute_images
          data.substitute_pricing_type = this.formData.pricing_type
          const subPd = { ...this.formData.substitute_pricing_data }
          if (this.formData.pricing_type === 'per_item') {
            data.substitute_pricing_data = {
              price: parseFloat(subPd.price) || 0
            }
            data.substitute_price = data.substitute_pricing_data.price
          } else if (this.formData.pricing_type === 'weight_range') {
            data.substitute_pricing_data = {
              ranges: (subPd.ranges || []).filter(r => r.price !== null && r.price !== '')
            }
          } else if (this.formData.pricing_type === 'unit_weight') {
            data.substitute_pricing_data = {
              price_per_unit: parseFloat(subPd.price_per_unit) || 0,
              unit: subPd.unit || 'lb'
            }
          } else if (this.formData.pricing_type === 'bundled_weight') {
            data.substitute_pricing_data = {
              price_per_unit: parseFloat(subPd.price_per_unit) || 0,
              unit: subPd.unit || 'lb',
              min_weight: parseFloat(subPd.min_weight) || 0,
              max_weight: parseFloat(subPd.max_weight) || 0
            }
          }
        } else {
          data.substitute_enabled = false
        }

        data.cutting_enabled = !!this.formData.cutting_enabled
        data.cutting_fee = data.cutting_enabled
          ? Math.max(0, parseFloat(this.formData.cutting_fee) || 0)
          : 0

        if (this.editingProduct) {
          await this.saveProduct(data)
        } else {
          await apiClient.post('/admin/products', data)
          this.$emit('saved')
          this.close()
        }
      } catch (error) {
        this.error = error.response?.data?.message || error.response?.data?.error || '保存失败'
        console.error('Save product error:', error)
      } finally {
        this.submitting = false
      }
    },
    close() {
      this.showPriceChoiceModal = false
      this.priceChoiceOrders = []
      this.priceChoices = {}
      this.pendingProductData = null
      this.$emit('close')
    },
    formatChoiceMoney(value) {
      const n = parseFloat(value)
      return Number.isFinite(n) ? n.toFixed(2) : '0.00'
    },
    setPriceChoice(orderId, choice) {
      this.priceChoices = { ...this.priceChoices, [orderId]: choice }
    },
    cancelPriceChoice() {
      this.showPriceChoiceModal = false
      this.priceChoiceOrders = []
      this.priceChoices = {}
      this.pendingProductData = null
    },
    async confirmPriceChoices() {
      if (!this.priceChoicesComplete || !this.pendingProductData) return
      const choices = this.priceChoiceOrders.map((row) => ({
        order_id: row.order_id,
        choice: this.priceChoices[row.order_id]
      }))
      await this.saveProduct(this.pendingProductData, choices)
    },
    async saveProduct(data, choices) {
      this.submitting = true
      this.error = null
      const body = { ...data }
      if (choices) body.order_price_choices = choices
      try {
        await apiClient.put(`/admin/products/${this.product.id}`, body)
        this.showPriceChoiceModal = false
        this.priceChoiceOrders = []
        this.priceChoices = {}
        this.pendingProductData = null
        this.$emit('saved')
        this.close()
      } catch (error) {
        const payload = error.response?.data
        if (error.response?.status === 409 && payload?.code === 'price_choice_required') {
          this.pendingProductData = data
          this.priceChoiceOrders = payload.orders || []
          const stillThere = new Set(this.priceChoiceOrders.map((row) => row.order_id))
          const next = {}
          for (const [id, choice] of Object.entries(this.priceChoices)) {
            if (stillThere.has(Number(id)) || stillThere.has(id)) next[id] = choice
          }
          this.priceChoices = next
          this.showPriceChoiceModal = true
          return
        }
        this.error = payload?.message || payload?.error || '保存失败'
      } finally {
        this.submitting = false
      }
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
  z-index: 1000;
  padding: var(--md-spacing-md);
}

.modal-container {
  background: var(--md-surface);
  border-radius: var(--md-radius-lg);
  max-width: 600px;
  width: 100%;
  max-height: 90vh;
  overflow-y: auto;
  box-shadow: var(--md-elevation-4);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--md-spacing-lg);
  padding-top: calc(var(--md-spacing-lg) + var(--app-safe-top, env(safe-area-inset-top, 0px)));
  border-bottom: 1px solid var(--md-surface-variant);
}

.modal-header h2 {
  font-size: var(--md-headline-size);
  color: var(--md-on-surface);
  font-weight: 500;
}

.close-btn {
  background: none;
  border: none;
  cursor: pointer;
  padding: var(--md-spacing-xs);
  color: var(--md-on-surface-variant);
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--md-radius-sm);
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.close-btn svg {
  width: 24px;
  height: 24px;
}

.close-btn:hover {
  background: var(--md-surface-variant);
  color: var(--md-on-surface);
}

.product-form {
  padding: var(--md-spacing-lg);
}

.form-group {
  margin-bottom: var(--md-spacing-lg);
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--md-spacing-md);
  margin-bottom: var(--md-spacing-lg);
}

label {
  display: block;
  margin-bottom: var(--md-spacing-sm);
  font-size: var(--md-body-size);
  font-weight: 500;
  color: var(--md-on-surface);
}

.form-input,
.form-textarea {
  width: 100%;
  padding: var(--md-spacing-md);
  border: 1px solid var(--md-outline);
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  font-family: var(--md-font-family);
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  background: var(--md-surface);
  color: var(--md-on-surface);
}

.form-input:focus,
.form-textarea:focus {
  outline: none;
  border-color: var(--brand-ink);
  border-width: 2px;
  box-shadow: 0 0 0 3px var(--brand-focus);
}

.form-textarea {
  resize: vertical;
  min-height: 100px;
}

.form-hint {
  display: block;
  margin-top: var(--md-spacing-xs);
  font-size: var(--md-label-size);
  color: var(--md-on-surface-variant);
}

.form-section {
  margin-top: var(--md-spacing-md);
  padding-top: var(--md-spacing-md);
  border-top: 1px solid var(--md-outline-variant);
}

.section-title {
  font-size: 1rem;
  font-weight: 600;
  margin: 0 0 var(--md-spacing-xs);
}

.variant-block {
  margin-bottom: 10px;
}

.variant-breaks {
  margin: 0 0 8px 8px;
}

.variant-row {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-bottom: 8px;
}

.variant-name {
  flex: 2;
}

.variant-delta {
  flex: 1;
  min-width: 100px;
}

.image-upload-section {
  margin-top: var(--md-spacing-sm);
}

.images-preview-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: var(--md-spacing-md);
  margin-bottom: var(--md-spacing-md);
}

.image-preview-item {
  position: relative;
  width: 100%;
  aspect-ratio: 1;
  border-radius: var(--md-radius-md);
  overflow: hidden;
  box-shadow: var(--md-elevation-1);
}

.image-preview-item img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.remove-image-btn {
  position: absolute;
  top: -10px;
  right: -10px;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: #ff4444;
  color: var(--text-on-brand);
  border: none;
  cursor: pointer;
  font-size: 1.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--md-elevation-2);
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.remove-image-btn:hover {
  background: #cc0000;
  transform: scale(1.1);
}

.image-upload-placeholder {
  border: 2px dashed var(--md-outline);
  border-radius: var(--md-radius-md);
  padding: var(--md-spacing-xl);
  text-align: center;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.image-upload-placeholder:hover {
  border-color: var(--md-primary);
  background: var(--md-surface-variant);
}

.file-input {
  display: none;
}

.upload-label {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--md-spacing-sm);
  cursor: pointer;
  color: var(--md-on-surface-variant);
}

.upload-label svg {
  width: 48px;
  height: 48px;
}

.upload-progress {
  margin-top: var(--md-spacing-sm);
  font-size: var(--md-label-size);
  color: var(--brand-ink);
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
  cursor: pointer;
}

.checkbox-input {
  width: 20px;
  height: 20px;
  cursor: pointer;
}

.error-message {
  background: #FFEBEE;
  color: #C62828;
  padding: var(--md-spacing-md);
  border-radius: var(--md-radius-md);
  margin-bottom: var(--md-spacing-md);
  font-size: var(--md-label-size);
  font-weight: 500;
  border-left: 4px solid #C62828;
}

.form-actions {
  display: flex;
  gap: var(--md-spacing-md);
  justify-content: flex-end;
  margin-top: var(--md-spacing-xl);
  padding-top: var(--md-spacing-lg);
  border-top: 1px solid var(--md-surface-variant);
}

.cancel-btn,
.submit-btn {
  padding: var(--md-spacing-md) var(--md-spacing-lg);
  border: none;
  border-radius: var(--md-radius-md);
  font-size: var(--md-body-size);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.cancel-btn {
  background: var(--md-surface-variant);
  color: var(--md-on-surface);
}

.cancel-btn:hover {
  background: var(--md-outline);
  color: var(--text-on-brand);
}

.submit-btn {
  background: var(--md-primary);
  color: var(--text-on-brand);
  box-shadow: var(--md-elevation-2);
}

.submit-btn:hover:not(:disabled) {
  background: var(--brand-hover);
  box-shadow: var(--md-elevation-3);
  transform: translateY(-2px);
}

.submit-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.weight-range-item {
  margin-bottom: var(--md-spacing-md);
  padding: var(--md-spacing-md);
  background: var(--md-surface-variant);
  border-radius: var(--md-radius-md);
}

.range-inputs {
  display: flex;
  align-items: center;
  gap: var(--md-spacing-sm);
  flex-wrap: wrap;
}

.range-inputs .form-input {
  flex: 1;
  min-width: 100px;
}

.range-inputs span {
  color: var(--md-on-surface-variant);
  font-size: var(--md-body-size);
}

.add-range-btn,
.remove-range-btn {
  padding: var(--md-spacing-xs) var(--md-spacing-sm);
  border: none;
  border-radius: var(--md-radius-sm);
  font-size: var(--md-label-size);
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.add-range-btn {
  background: var(--md-primary);
  color: var(--text-on-brand);
  margin-top: var(--md-spacing-sm);
}

.add-range-btn:hover {
  background: var(--brand-hover);
}

.remove-range-btn {
  background: #FFEBEE;
  color: #C62828;
}

.remove-range-btn:hover {
  background: #C62828;
  color: var(--text-on-brand);
}

.price-choice-overlay {
  position: fixed;
  inset: 0;
  z-index: 1200;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: flex-end;
  justify-content: center;
  padding: 0;
}

.price-choice-modal {
  background: var(--md-surface);
  color: var(--md-on-surface);
  width: 100%;
  max-width: none;
  max-height: min(88vh, 720px);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border-radius: var(--md-radius-lg) var(--md-radius-lg) 0 0;
  box-shadow: var(--md-elevation-4);
}

.price-choice-modal .modal-header {
  flex-shrink: 0;
  padding: var(--md-spacing-md) var(--md-spacing-lg);
}

.price-choice-modal .close-btn {
  width: 44px;
  height: 44px;
  padding: 0;
}

.price-choice-lead {
  margin: 0;
  padding: 0 var(--md-spacing-lg) var(--md-spacing-sm);
  color: var(--md-on-surface-variant);
  font-size: 0.875rem;
  line-height: 1.45;
}

.price-choice-list {
  padding: 0 var(--md-spacing-lg);
  overflow: auto;
  flex: 1;
  -webkit-overflow-scrolling: touch;
}

.price-choice-row {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 0;
  border-bottom: 1px solid var(--md-surface-variant);
}

.price-choice-main,
.price-choice-money {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem 0.75rem;
  font-size: 0.875rem;
  line-height: 1.35;
}

.price-choice-money {
  font-variant-numeric: tabular-nums;
  color: var(--md-on-surface);
}

.price-choice-deal {
  color: var(--md-on-surface-variant);
}

.price-choice-actions {
  display: flex;
  gap: 8px;
}

.choice-btn {
  flex: 1;
  min-height: 44px;
  border-radius: var(--md-radius-md);
  border: 1px solid var(--md-outline, #d7d0c4);
  background: var(--md-surface);
  color: var(--md-on-surface);
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
}

.choice-btn.selected {
  background: var(--md-primary);
  border-color: transparent;
  color: var(--text-on-brand);
  box-shadow: none;
}

.price-choice-modal .form-actions {
  flex-shrink: 0;
  margin-top: 0;
  padding: var(--md-spacing-md) var(--md-spacing-lg) calc(var(--md-spacing-md) + env(safe-area-inset-bottom, 0px));
  background: var(--md-surface);
}

.price-choice-modal .form-actions .cancel-btn,
.price-choice-modal .form-actions .submit-btn {
  flex: 1;
  min-height: 44px;
}

@media (min-width: 640px) {
  .price-choice-overlay {
    align-items: center;
    padding: var(--md-spacing-md);
  }

  .price-choice-modal {
    max-width: 520px;
    border-radius: var(--md-radius-lg);
  }

  .price-choice-modal .form-actions {
    padding-bottom: var(--md-spacing-md);
  }

  .price-choice-modal .form-actions .cancel-btn,
  .price-choice-modal .form-actions .submit-btn {
    flex: 0 1 auto;
  }
}
</style>

