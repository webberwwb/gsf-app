import { emptyProductSelection, getSelectionQuantity } from './orderItemPricing'
import { variantDealStockLimit } from './variantStock'

/**
 * Find selected products that exceed storefront remaining stock
 * (`deal_stock_limit` / variant `deal_stock_limit` = remaining for customers).
 */
export function findSelectionStockConflicts(products, selectedItems = {}) {
  const byProduct = new Map()

  for (const product of products || []) {
    if (!product?.id) continue
    const sel = selectedItems[product.id]
    const qty = getSelectionQuantity(sel || {})
    if (qty <= 0) continue

    const reasons = []
    let soldOut = false
    const soldOutVariantIds = []
    const vq = sel?.variant_quantities || {}
    const variantEntries = Object.entries(vq).filter(([, n]) => (parseInt(n, 10) || 0) > 0)

    for (const [vid, raw] of variantEntries) {
      const n = parseInt(raw, 10) || 0
      const limit = variantDealStockLimit(product, vid)
      if (limit == null || n <= limit) continue
      const variant = (product.variants || []).find((row) => String(row.id) === String(vid))
      const flavor = variant?.name ? `（${variant.name}）` : ''
      if (limit <= 0) {
        soldOut = true
        soldOutVariantIds.push(Number(vid) || vid)
        reasons.push(`${product.name}${flavor}已售罄，已自动移除且不可选`)
      } else {
        reasons.push(`${product.name}${flavor}仅剩 ${limit} 件，已自动移除`)
      }
    }

    const productRemaining = product.deal_stock_limit
    if (
      productRemaining !== undefined &&
      productRemaining !== null &&
      productRemaining !== '' &&
      Number.isFinite(Number(productRemaining)) &&
      qty > Number(productRemaining)
    ) {
      const rem = Number(productRemaining)
      if (rem <= 0) {
        soldOut = true
        reasons.push(`${product.name}已售罄，已自动移除且不可选`)
      } else {
        reasons.push(`${product.name}仅剩 ${rem} 件，已自动移除`)
      }
    }

    if (reasons.length) {
      byProduct.set(product.id, {
        productId: product.id,
        name: product.name || `商品#${product.id}`,
        reasons,
        soldOut,
        soldOutVariantIds,
      })
    }
  }

  return [...byProduct.values()]
}

/** Clear selections for conflicted products. */
export function clearSelectionStockConflicts(selectedItems, conflicts) {
  const next = { ...selectedItems }
  for (const conflict of conflicts || []) {
    if (conflict.productId == null) continue
    next[conflict.productId] = emptyProductSelection()
  }
  return next
}

/**
 * Force sold-out products/variants to remaining 0 on the local deal payload
 * so qty controls stay disabled (不可选).
 */
export function markSoldOutProductsUnselectable(products, conflicts) {
  if (!products?.length || !conflicts?.length) return products || []
  const byId = new Map(conflicts.map((c) => [c.productId, c]))
  return products.map((product) => {
    const conflict = byId.get(product.id)
    if (!conflict?.soldOut) return product
    const next = { ...product, deal_stock_limit: 0, deal_stock_remaining: 0 }
    if (conflict.soldOutVariantIds?.length && Array.isArray(product.variants)) {
      const sold = new Set(conflict.soldOutVariantIds.map(String))
      next.variants = product.variants.map((variant) => {
        if (!sold.has(String(variant.id))) return variant
        return { ...variant, deal_stock_limit: 0, deal_stock_remaining: 0 }
      })
      if (next.variants.every((v) => Number(v.deal_stock_limit) === 0)) {
        next.deal_stock_limit = 0
        next.deal_stock_remaining = 0
      }
    }
    return next
  })
}

export function stockConflictWarningMessage(conflicts) {
  const lines = (conflicts || []).flatMap((c) => c.reasons || [c.name])
  if (!lines.length) {
    return '部分选品库存不足，已自动移除。售罄商品当前不可选。'
  }
  return `以下选品库存不足，已自动移除：\n${lines.map((l) => `· ${l}`).join('\n')}`
}
