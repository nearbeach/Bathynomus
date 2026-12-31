<script setup lang="ts">
import { useI18n } from 'petite-vue-i18n';
import { usePageTitle } from '@/composables/usePageTitle';

const { t } = useI18n();
usePageTitle(() => t('not_found.title'));
</script>

<template>
    <h1>{{ t('not_found.title') }}</h1>
    <p>{{ t('not_found.message') }}</p>
    <RouterLink to="/product">{{ t('not_found.back') }}</RouterLink>
</template>
