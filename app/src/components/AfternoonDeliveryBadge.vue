<template>
  <span class="afternoon-badge-wrap">
    <span class="afternoon-choice-badge">新增下午配送</span>
    <button
      type="button"
      class="afternoon-info-btn"
      aria-label="查看可下午配送的邮编"
      @click.stop="showModal = true"
    >
      <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
        <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    </button>

    <Teleport to="body">
      <Transition name="afternoon-modal">
        <div
          v-if="showModal"
          class="afternoon-modal-overlay"
          @click.self="showModal = false"
        >
          <div class="afternoon-modal" role="dialog" aria-labelledby="afternoon-fsa-title">
            <div class="afternoon-modal-header">
              <h3 id="afternoon-fsa-title">下午配送邮编范围</h3>
              <button type="button" class="afternoon-modal-close" aria-label="关闭" @click="showModal = false">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            <p class="afternoon-modal-hint">
              以下为邮编前三位（FSA）。仅这些区域可选下午配送时段；其他地址请选择晚间档。
            </p>
            <div class="afternoon-fsa-grid">
              <span v-for="fsa in fsaList" :key="fsa" class="afternoon-fsa-chip">{{ fsa }}</span>
            </div>
            <button type="button" class="afternoon-modal-ok" @click="showModal = false">知道了</button>
          </div>
        </div>
      </Transition>
    </Teleport>
  </span>
</template>

<script>
import { AFTERNOON_FSA_LIST } from '@shared/order-pricing/deliveryTimeSlots.js'

export default {
  name: 'AfternoonDeliveryBadge',
  data() {
    return {
      showModal: false,
      fsaList: AFTERNOON_FSA_LIST
    }
  }
}
</script>

<style scoped>
.afternoon-badge-wrap {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.afternoon-choice-badge {
  display: inline-flex;
  align-items: center;
  padding: 3px 8px;
  border-radius: 999px;
  background: rgba(245, 155, 52, 0.16);
  color: var(--md-primary);
  font-size: 12px;
  font-weight: 700;
  line-height: 1.2;
  letter-spacing: 0.01em;
}

.afternoon-info-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  padding: 0;
  border: none;
  border-radius: 50%;
  background: transparent;
  color: var(--md-primary);
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.afternoon-info-btn svg {
  width: 18px;
  height: 18px;
}

.afternoon-info-btn:active {
  background: rgba(245, 155, 52, 0.12);
}

.afternoon-modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 2000;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  padding: 0;
  background: rgba(0, 0, 0, 0.45);
}

.afternoon-modal {
  width: 100%;
  max-width: 480px;
  max-height: min(78vh, 640px);
  display: flex;
  flex-direction: column;
  padding: 16px 16px calc(16px + env(safe-area-inset-bottom, 0px));
  border-radius: 16px 16px 0 0;
  background: var(--md-surface, #fff);
  box-shadow: 0 -8px 28px rgba(0, 0, 0, 0.18);
}

.afternoon-modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
}

.afternoon-modal-header h3 {
  margin: 0;
  font-size: 1.0625rem;
  font-weight: 700;
  color: var(--md-on-surface, #1a1a1a);
}

.afternoon-modal-close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  padding: 0;
  border: none;
  border-radius: 50%;
  background: var(--md-surface-variant, #f3f3f3);
  color: var(--md-on-surface, #333);
  cursor: pointer;
}

.afternoon-modal-close svg {
  width: 18px;
  height: 18px;
}

.afternoon-modal-hint {
  margin: 0 0 12px;
  font-size: 0.8125rem;
  line-height: 1.45;
  color: var(--md-on-surface-variant, #666);
}

.afternoon-fsa-grid {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
  padding-bottom: 12px;
  -webkit-overflow-scrolling: touch;
}

.afternoon-fsa-chip {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8px 4px;
  border-radius: 8px;
  background: rgba(245, 155, 52, 0.1);
  color: var(--md-on-surface, #222);
  font-size: 0.8125rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.02em;
}

.afternoon-modal-ok {
  width: 100%;
  margin-top: 4px;
  padding: 12px 16px;
  border: none;
  border-radius: 12px;
  background: linear-gradient(135deg, #F9D561 0%, #F59B34 100%);
  color: #fff;
  font-size: 1rem;
  font-weight: 700;
  cursor: pointer;
}

.afternoon-modal-enter-active,
.afternoon-modal-leave-active {
  transition: opacity 0.2s ease;
}

.afternoon-modal-enter-active .afternoon-modal,
.afternoon-modal-leave-active .afternoon-modal {
  transition: transform 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}

.afternoon-modal-enter-from,
.afternoon-modal-leave-to {
  opacity: 0;
}

.afternoon-modal-enter-from .afternoon-modal,
.afternoon-modal-leave-to .afternoon-modal {
  transform: translateY(100%);
}

@media (min-width: 640px) {
  .afternoon-modal-overlay {
    align-items: center;
    padding: 24px;
  }

  .afternoon-modal {
    border-radius: 16px;
    max-height: min(70vh, 560px);
  }

  .afternoon-fsa-grid {
    grid-template-columns: repeat(5, minmax(0, 1fr));
  }
}
</style>
