<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRoute, useRouter } from 'vue-router';
import { WlkButton } from 'whelk-ui';
import { goToLogin } from '@/composables/navigation';
import { getProducts, PAGE_SIZE, type ProductList } from '@/composables/products';
import { usePageTitle } from '@/composables/usePageTitle';
import { useSessionStore } from '@/stores/session';

const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const sessionStore = useSessionStore();
usePageTitle(() => t('product_list.title'));

// The search and page live in the address, so the back button and links work
const search = computed(() => String(route.query.search ?? ''));
const page = computed(() => Math.max(1, Math.trunc(Number(route.query.page)) || 1));

const searchText = ref('');
const products = ref<ProductList | null>(null);
const hasFailed = ref(false);
const pages = computed(() => Math.max(1, Math.ceil((products.value?.count ?? 0) / PAGE_SIZE)));
const canCreate = computed(() => (sessionStore.session?.product_creation_groups.length ?? 0) > 0);

let lastRequest = 0;

async function load() {
    const request = ++lastRequest;
    hasFailed.value = false;
    const { status, data } = await getProducts(search.value, page.value);

    // A newer search has started, so this answer is out of date
    if (request !== lastRequest) {
        return;
    }

    if (status === 200) {
        products.value = data;
    } else if (status === 401) {
        goToLogin();
    } else if (status === 404 && page.value > 1) {
        // The page is past the end, e.g. an old link
        await router.replace({ query: getQuery(1) });
    } else {
        hasFailed.value = true;
    }
}

function getQuery(newPage: number, newSearch = search.value) {
    return {
        ...(newSearch === '' ? {} : { search: newSearch }),
        ...(newPage === 1 ? {} : { page: String(newPage) }),
    };
}

function submitSearch() {
    router.push({ query: getQuery(1, searchText.value.trim()) });
}

watch(
    [search, page],
    () => {
        searchText.value = search.value;
        load();
    },
    { immediate: true }
);
</script>

<template>
    <div class="heading">
        <h1>{{ t('product_list.title') }}</h1>
        <RouterLink v-if="canCreate" class="new" to="/product/new">{{ t('product_list.new') }}</RouterLink>
    </div>

    <form class="search" role="search" @submit.prevent="submitSearch">
        <input v-model="searchText" type="search" :aria-label="t('product_list.search')" :placeholder="t('product_list.search')" />
        <WlkButton class="secondary" type="submit">{{ t('product_list.search_submit') }}</WlkButton>
    </form>

    <div v-if="hasFailed" role="alert">
        <p class="message failed">{{ t('app.error') }}</p>
        <WlkButton class="primary" type="button" @click="load">{{ t('app.try_again') }}</WlkButton>
    </div>
    <p v-else-if="products === null" class="muted">{{ t('app.loading') }}</p>
    <div v-else-if="products.results.length === 0" class="panel" role="status">
        <template v-if="search">{{ t('product_list.no_results', { search }) }}</template>
        <template v-else>
            {{ t('product_list.empty') }}
            {{ canCreate ? t('product_list.empty_create') : t('product_list.empty_ask') }}
        </template>
    </div>
    <template v-else>
        <ul class="products">
            <li v-for="product in products.results" :key="product.id" class="panel">
                <RouterLink :to="{ name: 'product', params: { id: product.id } }">{{ product.title }}</RouterLink>
                <p v-if="product.description" class="muted">{{ product.description }}</p>
            </li>
        </ul>

        <nav v-if="pages > 1" class="pages" :aria-label="t('product_list.pages')">
            <RouterLink v-if="page > 1" :to="{ query: getQuery(page - 1) }">
                {{ t('product_list.previous') }}
            </RouterLink>
            <span>{{ t('product_list.page', { page, pages }) }}</span>
            <RouterLink v-if="page < pages" :to="{ query: getQuery(page + 1) }">
                {{ t('product_list.next') }}
            </RouterLink>
        </nav>
    </template>
</template>

<style scoped>
.heading {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
}

.new {
    padding: 0.5rem 1rem;
    border-radius: 0.25rem;
    background: var(--app-deep);
    color: white;
    font-weight: 600;
    text-decoration: none;

    &:hover {
        background: var(--app-deep-hover);
    }
}

.search {
    display: flex;
    gap: 0.5rem;
    margin: 1.5rem 0;

    > input {
        box-sizing: border-box;
        flex: 1;
        min-width: 0;
        padding: 0.5rem 0.75rem;
        border: 1px solid var(--app-muted);
        border-radius: 0.25rem;
        font: inherit;
    }
}

.products {
    display: grid;
    gap: 0.75rem;
    margin: 0;
    padding: 0;
    list-style: none;

    > li {
        padding: 1rem 1.25rem;
        overflow-wrap: anywhere;
    }

    a {
        font-size: 1.125rem;
        font-weight: 600;
    }

    p {
        display: -webkit-box;
        margin: 0.25rem 0 0;
        overflow: hidden;
        -webkit-box-orient: vertical;
        -webkit-line-clamp: 2;
        line-clamp: 2;
    }
}

.pages {
    display: flex;
    justify-content: center;
    gap: 1.5rem;
    margin-top: 1.5rem;
}
</style>
