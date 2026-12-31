<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { WlkButton } from 'whelk-ui';
import ProductNav from '@/components/ProductNav.vue';
import RunSummary from '@/components/RunSummary.vue';
import { API_URL, callApi } from '@/composables/api';
import { formatDate } from '@/composables/dates';
import { goToLogin } from '@/composables/navigation';
import { FAILED, getTestRunUrl, type TestRun } from '@/composables/testRuns';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string; runId: string }>();

const { t } = useI18n();
const testRun = ref<TestRun | null>(null);
const state = ref<'loading' | 'ready' | 'missing' | 'failed'>('loading');
const title = computed(() => t('report.title', { title: testRun.value?.title ?? '' }));
const failures = computed(() => (testRun.value?.results ?? []).filter((result) => result.status === FAILED));
const isDone = computed(() => testRun.value?.summary.finished === testRun.value?.summary.total);
usePageTitle(title);

async function load() {
    const { status, data } = await callApi<TestRun>(getTestRunUrl(props.id, props.runId));
    if (status === 200) {
        testRun.value = data;
        state.value = 'ready';
    } else if (status === 401) {
        goToLogin();
    } else {
        state.value = status === 403 || status === 404 ? 'missing' : 'failed';
    }
}

onMounted(load);
</script>

<template>
    <NotFound v-if="state === 'missing'" />
    <div v-else-if="state === 'failed'" role="alert">
        <p class="message failed">{{ t('app.error') }}</p>
        <WlkButton class="primary" type="button" @click="load">{{ t('app.try_again') }}</WlkButton>
    </div>
    <p v-else-if="testRun === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="id" />
        <p class="back">
            <RouterLink :to="{ name: 'test-run', params: { id, runId } }">{{
                t('result_page.back', { title: testRun.title })
            }}</RouterLink>
        </p>
        <div class="heading">
            <h1>{{ title }}</h1>
            <!-- Only a link to the file, so the browser downloads it -->
            <a class="button-link" :href="`${API_URL}${getTestRunUrl(id, runId)}csv/`" download>{{
                t('report.download')
            }}</a>
        </div>
        <p class="muted">
            {{ testRun.product_title }} ·
            {{ t('test_run_list.created', { date: formatDate(testRun.date_created), name: testRun.created_by }) }}
        </p>
        <p v-if="testRun.description" class="text">{{ testRun.description }}</p>
        <RunSummary class="panel" has-details :summary="testRun.summary" />

        <h2>{{ t('report.failures') }}</h2>
        <p v-if="failures.length === 0">{{ t(isDone ? 'report.no_failures' : 'report.no_failures_yet') }}</p>
        <ul v-else class="panel">
            <li v-for="failure in failures" :key="failure.id">
                <RouterLink :to="{ name: 'test-run-result', params: { id, runId, resultId: failure.id } }">{{
                    failure.title
                }}</RouterLink>
                <span class="muted">
                    {{ t('report.version', { version: failure.version_number }) }},
                    {{ t(`test_case.priority_${failure.priority}`) }}</span
                >
                <p v-if="failure.notes" class="text">{{ failure.notes }}</p>
                <p v-else class="muted">{{ t('report.no_notes') }}</p>
            </li>
        </ul>
    </template>
</template>

<style scoped>
.back {
    margin: 0 0 0.5rem;
    overflow-wrap: anywhere;
}

h2 {
    margin: 2rem 0 0.75rem;
    font-size: 1.25rem;
}

ul {
    margin: 0;
    padding: 0.5rem 1.5rem;
    list-style: none;
}

li {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem 1rem;
    padding: 0.75rem 0;
    overflow-wrap: anywhere;

    & + li {
        border-top: 1px solid var(--app-border);
    }

    > a {
        font-weight: 600;
    }

    > p {
        flex-basis: 100%;
        margin: 0;
    }
}

.text {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}
</style>
