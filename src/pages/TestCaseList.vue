<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRoute, useRouter } from 'vue-router';
import { WlkButton } from 'whelk-ui';
import FolderPanel from '@/components/FolderPanel.vue';
import PageLinks from '@/components/PageLinks.vue';
import ProductNav from '@/components/ProductNav.vue';
import { ADD_LEVEL, type Page } from '@/composables/api';
import { goToLogin } from '@/composables/navigation';
import { getFolders, getTestCases, sortFolders, type FolderList, type TestCaseRow } from '@/composables/testCases';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string }>();

const { t } = useI18n();
const route = useRoute();
const router = useRouter();

// What to show lives in the address, so the back button and links work
const folder = computed(() => String(route.query.folder ?? ''));
const search = computed(() => String(route.query.search ?? ''));
const page = computed(() => Math.max(1, Math.trunc(Number(route.query.page)) || 1));

const folderList = ref<FolderList | null>(null);
const testCases = ref<Page<TestCaseRow> | null>(null);
const searchText = ref('');
const state = ref<'ready' | 'missing' | 'failed'>('ready');
const folders = computed(() => sortFolders(folderList.value?.results ?? []));
const paths = computed(() => new Map(folders.value.map((row) => [row.id, row.path])));
const canCreate = computed(() => (folderList.value?.user_level ?? 0) >= ADD_LEVEL);
usePageTitle(() =>
    [t('test_case_list.title'), folderList.value?.product.title].filter((part) => part !== undefined).join(' - ')
);

let lastRequest = 0;

function showError(status: number) {
    if (status === 401) {
        goToLogin();
    } else {
        state.value = status === 403 || status === 400 ? 'missing' : 'failed';
    }
}

async function loadFolders() {
    const { status, data } = await getFolders(props.id);
    if (status === 200) {
        folderList.value = data;
    } else {
        showError(status);
    }
}

async function loadTestCases() {
    const request = ++lastRequest;
    const { status, data } = await getTestCases(props.id, folder.value, search.value, page.value);

    // The user has already gone to another folder or search, so this answer is out of date
    if (request !== lastRequest) {
        return;
    }

    if (status === 200) {
        testCases.value = data;
    } else if (status === 404 && page.value > 1) {
        // The page is past the end, e.g. an old link
        await router.replace({ query: { ...route.query, page: undefined } });
    } else {
        showError(status);
    }
}

async function load() {
    state.value = 'ready';
    await Promise.all([loadFolders(), loadTestCases()]);
}

/** A search looks through the whole product */
function submitSearch() {
    const text = searchText.value.trim();
    router.push({ query: text === '' ? {} : { search: text } });
}

onMounted(load);
watch([folder, search, page], loadTestCases);
watch(search, () => (searchText.value = search.value), { immediate: true });
</script>

<template>
    <NotFound v-if="state === 'missing'" />
    <div v-else-if="state === 'failed'" role="alert">
        <p class="message failed">{{ t('app.error') }}</p>
        <WlkButton class="primary" type="button" @click="load">{{ t('app.try_again') }}</WlkButton>
    </div>
    <p v-else-if="folderList === null || testCases === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="id" />
        <p class="muted product">{{ folderList.product.title }}</p>
        <div class="heading">
            <h1>{{ t('test_case_list.title') }}</h1>
            <RouterLink
                v-if="canCreate && folders.length > 0"
                class="button-link"
                :to="{ name: 'new-test-case', params: { id }, query: folder ? { folder } : {} }"
                >{{ t('test_case_list.new') }}</RouterLink
            >
        </div>

        <form v-if="folders.length > 0" class="search" role="search" @submit.prevent="submitSearch">
            <input
                v-model="searchText"
                type="search"
                :aria-label="t('test_case_list.search')"
                :placeholder="t('test_case_list.search')"
            />
            <WlkButton class="secondary" type="submit">{{ t('test_case_list.search_submit') }}</WlkButton>
        </form>

        <div class="layout">
            <FolderPanel
                v-if="canCreate || folders.length > 0"
                :product-id="id"
                :folders="folders"
                :selected="folder"
                :user-level="folderList.user_level"
                :reload="loadFolders"
            />
            <div v-if="testCases.results.length === 0" class="panel" role="status">
                <template v-if="search">{{ t('test_case_list.no_results', { search }) }}</template>
                <template v-else-if="folders.length > 0">{{ t('test_case_list.empty') }}</template>
                <template v-else>
                    {{ canCreate ? t('test_case_list.no_folders') : t('test_case_list.no_folders_read_only') }}
                </template>
            </div>
            <div v-else class="panel table">
                <table>
                    <thead>
                        <tr>
                            <th scope="col">{{ t('test_case_list.name') }}</th>
                            <th v-if="!folder" scope="col">{{ t('test_case.folder') }}</th>
                            <th scope="col">{{ t('test_case_list.priority') }}</th>
                            <th scope="col">{{ t('test_case_list.type') }}</th>
                            <th scope="col">{{ t('test_case_list.version') }}</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr v-for="testCase in testCases.results" :key="testCase.id">
                            <td class="name">
                                <RouterLink :to="{ name: 'test-case', params: { id: testCase.id } }">{{
                                    testCase.title
                                }}</RouterLink>
                            </td>
                            <td v-if="!folder" class="name">{{ paths.get(testCase.folder) }}</td>
                            <td>{{ t(`test_case.priority_${testCase.priority}`) }}</td>
                            <td>{{ t(`test_case.automation_${testCase.automation_status}`) }}</td>
                            <td>{{ testCase.version_number }}</td>
                        </tr>
                    </tbody>
                </table>
                <PageLinks :page="page" :count="testCases.count" />
            </div>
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

.layout {
    display: grid;
    gap: 1rem;
    align-items: start;

    @media (min-width: 48rem) {
        grid-template-columns: 16rem minmax(0, 1fr);

        > :only-child {
            grid-column: 1 / -1;
        }
    }
}

.table {
    padding: 0.5rem 1rem 1rem;
    overflow-x: auto;
}

table {
    width: 100%;
    border-collapse: collapse;
}

th,
td {
    padding: 0.625rem 0.75rem 0.625rem 0;
    border-bottom: 1px solid var(--app-border);
    text-align: left;
    vertical-align: top;
}

.name {
    min-width: 8rem;
    overflow-wrap: anywhere;
}
</style>
