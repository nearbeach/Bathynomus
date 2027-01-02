<script setup lang="ts">
import { useI18n } from 'petite-vue-i18n';

defineProps<{ status: number }>();

const { t } = useI18n();
// New, triaged, in progress, in review, resolved, verified, closed
const SYMBOLS = ['★', '◇', '…', '◎', '✓', '✓✓', '■'];
</script>

<template>
    <span class="status"
        ><span class="symbol" :data-status="status" aria-hidden="true">{{ SYMBOLS[status] }}</span
        >{{ t(`bug.status_${status}`) }}</span
    >
</template>

<style scoped>
.status {
    display: inline-flex;
    align-items: center;
    gap: 0.375rem;
    vertical-align: top;
    white-space: nowrap;
}

.symbol {
    display: inline-grid;
    flex: none;
    place-items: center;
    min-width: 1.125rem;
    height: 1.125rem;
    padding: 0 0.125rem;
    border-radius: 0.5625rem;
    background: var(--app-status-5);
    color: white;
    font-size: 0.625rem;
    font-weight: 700;
    line-height: 1;

    /* Open bugs are red and blue, resolved ones green, closed ones grey */
    &[data-status='0'] {
        background: var(--app-status-3);
    }

    &[data-status='1'],
    &[data-status='2'],
    &[data-status='3'] {
        background: var(--app-status-1);
    }

    &[data-status='4'],
    &[data-status='5'] {
        background: var(--app-status-2);
    }
}
</style>
