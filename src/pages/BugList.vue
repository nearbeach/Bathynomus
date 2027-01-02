<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRoute, useRouter } from 'vue-router';
import { WlkButton } from 'whelk-ui';
import BugStatus from '@/components/BugStatus.vue';
import PageLinks from '@/components/PageLinks.vue';
import ProductNav from '@/components/ProductNav.vue';
import { ADD_LEVEL } from '@/composables/api';
import { BUG_STATUSES, getBugs, SEVERITIES, type BugFilters, type BugList } from '@/composables/bugs';
import { goToLogin } from '@/composables/navigation';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string }>();

const { t } = useI18n();
const route = useRoute();
const router = useRouter();

// What to show lives in the address, so the back button and links work
const FILTERS = ['search', 'status', 'severity', 'assigned_to'] as const;
const filters = computed<BugFilters>(() => ({
    search: String(route.query.search ?? ''),
    status: String(route.query.status ?? ''),
    severity: String(route.query.severity ?? ''),
    assigned_to: String(route.query.assigned_to ?? ''),
}));
const page = computed(() => Math.max(1, Math.trunc(Number(route.query.page)) || 1));

const bugs = ref<BugList | null>(null);
const choices = ref<BugFilters>({ ...filters.value });
const state = ref<'ready' | 'missing' | 'failed'>('ready');
const canCreate = computed(() => (bugs.value?.user_level ?? 0) >= ADD_LEVEL);
const isFiltered = computed(() => FILTERS.some((key) => filters.value[key] !== ''));
usePageTitle(() => [t('bug_list.title'), bugs.value?.product.title].filter((part) => part !== undefined).join(' - '));

let lastRequest = 0;

async function load() {
    const request = ++lastRequest;
    state.value = 'ready';
    const answer = await getBugs(props.id, filters.value, page.value);
    if (request !== lastRequest) {
        return;
    }

    if (answer.status === 200) {
        bugs.value = answer.data;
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
    const query = { ...choices.value, search: choices.value.search.trim() };
    router.push({ query: Object.fromEntries(Object.entries(query).filter(([, value]) => value !== '')) });
}

onMounted(load);
watch([filters, page], load);
watch(filters, () => (choices.value = { ...filters.value }));
</script>

<template>
    <NotFound v-if="state === 'missing'" />
    <div v-else-if="state === 'failed'" role="alert">
        <p class="message failed">{{ t('app.error') }}</p>
        <WlkButton class="primary" type="button" @click="load">{{ t('app.try_again') }}</WlkButton>
    </div>
    <p v-else-if="bugs === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="id" />
        <p class="muted product">{{ bugs.product.title }}</p>
        <div class="heading">
            <h1>{{ t('bug_list.title') }}</h1>
            <RouterLink v-if="canCreate" class="button-link" :to="{ name: 'new-bug', params: { id } }">{{
                t('bug_list.new')
            }}</RouterLink>
        </div>

        <form v-if="bugs.count > 0 || isFiltered" class="search" role="search" @submit.prevent="submitSearch">
            <input
                v-model="choices.search"
                type="search"
                :aria-label="t('bug_list.search')"
                :placeholder="t('bug_list.search')"
            />
            <select v-model="choices.status" :aria-label="t('bug.status')">
                <option value="">{{ t('bug_list.any_status') }}</option>
                <option value="open">{{ t('bug_list.open') }}</option>
                <option v-for="value in BUG_STATUSES" :key="value" :value="String(value)">
                    {{ t(`bug.status_${value}`) }}
                </option>
            </select>
            <select v-model="choices.severity" :aria-label="t('bug.severity')">
                <option value="">{{ t('bug_list.any_severity') }}</option>
                <option v-for="value in SEVERITIES" :key="value" :value="String(value)">
                    {{ t(`bug.severity_${value}`) }}
                </option>
            </select>
            <select v-model="choices.assigned_to" :aria-label="t('bug.assigned_to')">
                <option value="">{{ t('bug_list.anybody') }}</option>
                <option value="none">{{ t('bug.nobody') }}</option>
                <option v-for="assignee in bugs.assignees" :key="assignee.id" :value="String(assignee.id)">
                    {{ assignee.name }}
                </option>
            </select>
            <WlkButton class="secondary" type="submit">{{ t('requirement_list.search_submit') }}</WlkButton>
        </form>

        <div v-if="bugs.results.length === 0" class="panel" role="status">
            <template v-if="isFiltered">{{ t('bug_list.no_results') }}</template>
            <template v-else>
                {{ t('bug_list.empty') }}
                <template v-if="canCreate">{{ t('bug_list.empty_create') }}</template>
            </template>
        </div>
        <div v-else class="panel table" tabindex="0" role="region" :aria-label="t('bug_list.title')">
            <table>
                <thead>
                    <tr>
                        <th scope="col">{{ t('bug.number') }}</th>
                        <th scope="col">{{ t('bug.title') }}</th>
                        <th scope="col">{{ t('bug.status') }}</th>
                        <th scope="col">{{ t('bug.severity') }}</th>
                        <th scope="col">{{ t('bug.priority') }}</th>
                        <th scope="col">{{ t('bug.assigned_to') }}</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="bug in bugs.results" :key="bug.id">
                        <td>{{ bug.number }}</td>
                        <td class="name">
                            <RouterLink :to="{ name: 'bug', params: { id, bugId: bug.id } }">{{ bug.title }}</RouterLink>
                        </td>
                        <td><BugStatus :status="bug.status" /></td>
                        <td>{{ t(`bug.severity_${bug.severity}`) }}</td>
                        <td>{{ t(`test_case.priority_${bug.priority}`) }}</td>
                        <td>{{ bug.assigned_to_name ?? t('bug.nobody') }}</td>
                    </tr>
                </tbody>
            </table>
            <PageLinks :page="page" :count="bugs.count" />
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
</style>
