<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import ResultStatus from '@/components/ResultStatus.vue';
import { BAR_STATUSES, STATUSES, type Summary } from '@/composables/testRuns';

/** Without details this is only the bar, for the list of test runs */
const props = defineProps<{ summary: Summary; hasDetails?: boolean }>();

const { t } = useI18n();
const getCount = (status: number) => props.summary.counts[status] ?? 0;
const parts = computed(() => BAR_STATUSES.filter((status) => getCount(status) > 0));
const finished = computed(() =>
    props.summary.total === 0
        ? t('run_summary.empty')
        : t('run_summary.finished', {
              finished: props.summary.finished,
              total: props.summary.total,
              progress: props.summary.progress ?? 0,
          })
);
</script>

<template>
    <div>
        <p class="finished">{{ finished }}</p>
        <!-- Everything in the bar is also written down -->
        <div class="bar" aria-hidden="true">
            <span
                v-for="status in parts"
                :key="status"
                :title="`${t(`status.${status}`)}: ${getCount(status)}`"
                :style="{ flexGrow: getCount(status), background: `var(--app-status-${status})` }"
            ></span>
            <span v-if="getCount(0) > 0" :style="{ flexGrow: getCount(0) }" :title="`${t('status.0')}: ${getCount(0)}`"></span>
        </div>
        <dl v-if="hasDetails">
            <div v-for="status in STATUSES" :key="status">
                <dt><ResultStatus :status="status" /></dt>
                <dd>{{ getCount(status) }}</dd>
            </div>
            <div>
                <dt>{{ t('run_summary.pass_rate') }}</dt>
                <dd>{{ summary.pass_rate === null ? t('run_summary.pass_rate_none') : `${summary.pass_rate}%` }}</dd>
                <dd class="muted help">{{ t('run_summary.pass_rate_help') }}</dd>
            </div>
        </dl>
    </div>
</template>

<style scoped>
.finished {
    margin: 0 0 0.375rem;
}

.bar {
    display: flex;
    gap: 2px;
    height: 0.5rem;
    border-radius: 0.25rem;
    overflow: hidden;

    > span {
        flex-basis: 0;
        min-width: 3px;
        background: var(--app-border);
    }
}

dl {
    display: flex;
    flex-wrap: wrap;
    gap: 1rem 2rem;
    margin: 1.25rem 0 0;
}

dd {
    margin: 0;
    font-size: 1.25rem;
    font-weight: 600;

    &.help {
        font-size: 0.875rem;
        font-weight: 400;
    }
}
</style>
