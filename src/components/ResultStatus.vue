<script setup lang="ts">
import { useI18n } from 'petite-vue-i18n';

defineProps<{ status: number }>();

const { t } = useI18n();
const SYMBOLS = ['○', '…', '✓', '✕', '!', '–'];
</script>

<template>
    <span class="status"
        ><span class="symbol" :data-status="status" aria-hidden="true">{{ SYMBOLS[status] }}</span
        >{{ t(`status.${status}`) }}</span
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
    width: 1.125rem;
    height: 1.125rem;
    border-radius: 50%;
    background: var(--app-status-5);
    color: white;
    font-size: 0.75rem;
    font-weight: 700;
    line-height: 1;

    &[data-status='0'] {
        background: none;
        color: var(--app-muted);
        font-size: 1.125rem;
    }

    &[data-status='1'] {
        background: var(--app-status-1);
    }

    &[data-status='2'] {
        background: var(--app-status-2);
    }

    &[data-status='3'] {
        background: var(--app-status-3);
    }

    &[data-status='4'] {
        background: var(--app-status-4);
        color: black;
    }
}
</style>
