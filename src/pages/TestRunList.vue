<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRoute, useRouter } from 'vue-router';
import { WlkButton } from 'whelk-ui';
import PageLinks from '@/components/PageLinks.vue';
import ProductNav from '@/components/ProductNav.vue';
import RunSummary from '@/components/RunSummary.vue';
import { ADD_LEVEL, callApi } from '@/composables/api';
import { formatDate } from '@/composables/dates';
import { goToLogin } from '@/composables/navigation';
import { getTestRunsUrl, type TestRunList } from '@/composables/testRuns';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string }>();

const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const page = computed(() => Math.max(1, Math.trunc(Number(route.query.page)) || 1));
const testRuns = ref<TestRunList | null>(null);
const state = ref<'ready' | 'missing' | 'failed'>('ready');
const canCreate = computed(() => (testRuns.value?.user_level ?? 0) >= ADD_LEVEL);
usePageTitle(() =>
    [t('test_run_list.title'), testRuns.value?.product.title].filter((part) => part !== undefined).join(' - ')
);

let lastRequest = 0;

async function load() {
    const request = ++lastRequest;
    state.value = 'ready';
    const { status, data } = await callApi<TestRunList>(`${getTestRunsUrl(props.id)}?page=${page.value}`);
    if (request !== lastRequest) {
        return;
    }

    if (status === 200) {
        testRuns.value = data;
    } else if (status === 404 && page.value > 1) {
        // The page is past the end, e.g. an old link
        await router.replace({ query: {} });
    } else if (status === 401) {
        goToLogin();
    } else {
        state.value = status === 403 || status === 404 ? 'missing' : 'failed';
    }
}

onMounted(load);
watch(page, load);
</script>

<template>
    <NotFound v-if="state === 'missing'" />
    <div v-else-if="state === 'failed'" role="alert">
        <p class="message failed">{{ t('app.error') }}</p>
        <WlkButton class="primary" type="button" @click="load">{{ t('app.try_again') }}</WlkButton>
    </div>
    <p v-else-if="testRuns === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="id" />
        <p class="muted product">{{ testRuns.product.title }}</p>
        <div class="heading">
            <h1>{{ t('test_run_list.title') }}</h1>
            <RouterLink v-if="canCreate" class="button-link" :to="{ name: 'new-test-run', params: { id } }">{{
                t('test_run_list.new')
            }}</RouterLink>
        </div>

        <div v-if="testRuns.results.length === 0" class="panel" role="status">
            {{ t('test_run_list.empty') }}
            <template v-if="canCreate">{{ t('test_run_list.empty_create') }}</template>
        </div>
        <template v-else>
            <ul>
                <li v-for="testRun in testRuns.results" :key="testRun.id" class="panel">
                    <RouterLink :to="{ name: 'test-run', params: { id, runId: testRun.id } }">{{
                        testRun.title
                    }}</RouterLink>
                    <p class="muted">
                        {{
                            t('test_run_list.created', {
                                date: formatDate(testRun.date_created),
                                name: testRun.created_by,
                            })
                        }}
                    </p>
                    <RunSummary :summary="testRun.summary" />
                </li>
            </ul>
            <PageLinks :page="page" :count="testRuns.count" />
        </template>
    </template>
</template>

<style scoped>
.product {
    margin: 0;
    overflow-wrap: anywhere;
}

.heading {
    margin-bottom: 1.5rem;
}

ul {
    display: grid;
    gap: 0.75rem;
    margin: 0;
    padding: 0;
    list-style: none;
}

li {
    padding: 1rem 1.25rem;
    overflow-wrap: anywhere;

    > a {
        font-size: 1.125rem;
        font-weight: 600;
    }

    > p {
        margin: 0.25rem 0 0.75rem;
    }
}
</style>
