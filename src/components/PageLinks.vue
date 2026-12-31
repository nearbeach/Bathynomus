<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRoute } from 'vue-router';
import { PAGE_SIZE } from '@/composables/api';

const props = defineProps<{ page: number; count: number }>();

const { t } = useI18n();
const route = useRoute();
const pages = computed(() => Math.max(1, Math.ceil(props.count / PAGE_SIZE)));

/** Keep the rest of the address, like the search */
function getPage(page: number) {
    return { query: { ...route.query, page: page === 1 ? undefined : String(page) } };
}
</script>

<template>
    <nav v-if="pages > 1" class="pages" :aria-label="t('pages.label')">
        <RouterLink v-if="page > 1" :to="getPage(page - 1)">{{ t('pages.previous') }}</RouterLink>
        <span>{{ t('pages.page', { page, pages }) }}</span>
        <RouterLink v-if="page < pages" :to="getPage(page + 1)">{{ t('pages.next') }}</RouterLink>
    </nav>
</template>

<style scoped>
.pages {
    display: flex;
    justify-content: center;
    gap: 1.5rem;
    margin-top: 1.5rem;
}
</style>
