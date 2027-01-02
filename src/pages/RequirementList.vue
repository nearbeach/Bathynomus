<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRoute, useRouter } from 'vue-router';
import { WlkButton } from 'whelk-ui';
import PageLinks from '@/components/PageLinks.vue';
import ProductNav from '@/components/ProductNav.vue';
import RunSummary from '@/components/RunSummary.vue';
import { ADD_LEVEL } from '@/composables/api';
import { goToLogin } from '@/composables/navigation';
import { getRequirements, REQUIREMENT_STATUSES, type RequirementList } from '@/composables/requirements';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string }>();

const { t } = useI18n();
const route = useRoute();
const router = useRouter();

// What to show lives in the address, so the back button and links work
const search = computed(() => String(route.query.search ?? ''));
const status = computed(() => String(route.query.status ?? ''));
const page = computed(() => Math.max(1, Math.trunc(Number(route.query.page)) || 1));

const requirements = ref<RequirementList | null>(null);
const searchText = ref('');
const statusChoice = ref('');
const state = ref<'ready' | 'missing' | 'failed'>('ready');
const canCreate = computed(() => (requirements.value?.user_level ?? 0) >= ADD_LEVEL);
const isFiltered = computed(() => search.value !== '' || status.value !== '');
usePageTitle(() =>
    [t('requirement_list.title'), requirements.value?.product.title].filter((part) => part !== undefined).join(' - ')
);

let lastRequest = 0;

async function load() {
    const request = ++lastRequest;
    state.value = 'ready';
    const answer = await getRequirements(props.id, search.value, status.value, page.value);
    if (request !== lastRequest) {
        return;
    }

    if (answer.status === 200) {
        requirements.value = answer.data;
    } else if (answer.status === 404 && page.value > 1) {
        // The page is past the end, e.g. an old link
        await router.replace({ query: { ...route.query, page: undefined } });
    } else if (answer.status === 401) {
        goToLogin();
    } else {
        state.value = [400, 403, 404].includes(answer.status) ? 'missing' : 'failed';
    }
}

function submitSearch() {
    const text = searchText.value.trim();
    router.push({
        query: {
            ...(text === '' ? {} : { search: text }),
            ...(statusChoice.value === '' ? {} : { status: statusChoice.value }),
        },
    });
}

onMounted(load);
watch([search, status, page], load);
watch(search, () => (searchText.value = search.value), { immediate: true });
watch(status, () => (statusChoice.value = status.value), { immediate: true });
</script>

<template>
    <NotFound v-if="state === 'missing'" />
    <div v-else-if="state === 'failed'" role="alert">
        <p class="message failed">{{ t('app.error') }}</p>
        <WlkButton class="primary" type="button" @click="load">{{ t('app.try_again') }}</WlkButton>
    </div>
    <p v-else-if="requirements === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="id" />
        <p class="muted product">{{ requirements.product.title }}</p>
        <div class="heading">
            <h1>{{ t('requirement_list.title') }}</h1>
            <RouterLink v-if="canCreate" class="button-link" :to="{ name: 'new-requirement', params: { id } }">{{
                t('requirement_list.new')
            }}</RouterLink>
        </div>

        <form
            v-if="requirements.count > 0 || isFiltered"
            class="search"
            role="search"
            @submit.prevent="submitSearch"
        >
            <input
                v-model="searchText"
                type="search"
                :aria-label="t('requirement_list.search')"
                :placeholder="t('requirement_list.search')"
            />
            <select v-model="statusChoice" :aria-label="t('requirement.status')">
                <option value="">{{ t('requirement_list.any_status') }}</option>
                <option v-for="value in REQUIREMENT_STATUSES" :key="value" :value="String(value)">
                    {{ t(`requirement.status_${value}`) }}
                </option>
            </select>
            <WlkButton class="secondary" type="submit">{{ t('requirement_list.search_submit') }}</WlkButton>
        </form>

        <div v-if="requirements.results.length === 0" class="panel" role="status">
            <template v-if="isFiltered">{{ t('requirement_list.no_results') }}</template>
            <template v-else>
                {{ t('requirement_list.empty') }}
                <template v-if="canCreate">{{ t('requirement_list.empty_create') }}</template>
            </template>
        </div>
        <div v-else class="panel table">
            <table>
                <thead>
                    <tr>
                        <th scope="col">{{ t('requirement.title') }}</th>
                        <th scope="col">{{ t('requirement.status') }}</th>
                        <th scope="col">{{ t('requirement.priority') }}</th>
                        <th scope="col">{{ t('requirement.coverage') }}</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="requirement in requirements.results" :key="requirement.id">
                        <td class="name">
                            <RouterLink
                                :to="{ name: 'requirement', params: { id, requirementId: requirement.id } }"
                                >{{ requirement.title }}</RouterLink
                            >
                        </td>
                        <td>{{ t(`requirement.status_${requirement.status}`) }}</td>
                        <td>{{ t(`test_case.priority_${requirement.priority}`) }}</td>
                        <td class="coverage"><RunSummary :summary="requirement.coverage" /></td>
                    </tr>
                </tbody>
            </table>
            <PageLinks :page="page" :count="requirements.count" />
        </div>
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

.search {
    flex-wrap: wrap;

    > input {
        min-width: 12rem;
    }
}

.search select {
    padding: 0.5rem 0.75rem;
    border: 1px solid var(--app-muted);
    border-radius: 0.25rem;
    font: inherit;
}

.coverage {
    min-width: 10rem;

    :deep(p) {
        margin: 0 0 0.25rem;
        font-size: 0.875rem;
    }
}
</style>
