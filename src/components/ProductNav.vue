<script setup lang="ts">
import { useI18n } from 'petite-vue-i18n';
import { useRoute } from 'vue-router';

defineProps<{ id: string }>();

const { t } = useI18n();
const route = useRoute();
const isIn = (section: string) => String(route.name).includes(section);
</script>

<template>
    <nav :aria-label="t('product_nav.label')">
        <RouterLink :to="{ name: 'product', params: { id } }">{{ t('product_nav.details') }}</RouterLink>
        <!-- The tab is also active when looking at one requirement, test case, test run or bug -->
        <RouterLink :class="{ active: isIn('requirement') }" :to="{ name: 'requirements', params: { id } }">{{
            t('product_nav.requirements')
        }}</RouterLink>
        <RouterLink :class="{ active: isIn('test-case') }" :to="{ name: 'test-cases', params: { id } }">{{
            t('product_nav.test_cases')
        }}</RouterLink>
        <RouterLink :class="{ active: isIn('test-run') }" :to="{ name: 'test-runs', params: { id } }">{{
            t('product_nav.test_runs')
        }}</RouterLink>
        <RouterLink :class="{ active: isIn('bug') }" :to="{ name: 'bugs', params: { id } }">{{
            t('product_nav.bugs')
        }}</RouterLink>
    </nav>
</template>

<style scoped>
nav {
    display: flex;
    flex-wrap: wrap;
    gap: 0 1.5rem;
    margin-bottom: 1.5rem;
    border-bottom: 1px solid var(--app-border);
}

a {
    padding: 0.5rem 0;
    border-bottom: 3px solid transparent;
    text-decoration: none;

    &:hover,
    &.active,
    &.router-link-exact-active {
        border-color: var(--app-deep);
    }

    &.active,
    &.router-link-exact-active {
        color: var(--app-text);
        font-weight: 600;
    }
}
</style>
