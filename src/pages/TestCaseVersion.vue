<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { WlkButton } from 'whelk-ui';
import TestCaseContent from '@/components/TestCaseContent.vue';
import { callApi } from '@/composables/api';
import { goToLogin } from '@/composables/navigation';
import { getTestCaseUrl, type Version } from '@/composables/testCases';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string; versionId: string }>();

const { t } = useI18n();
const version = ref<Version | null>(null);
const state = ref<'loading' | 'ready' | 'missing' | 'failed'>('loading');
usePageTitle(() => version.value?.title ?? t('test_case_page.history'));

async function load() {
    state.value = 'loading';
    const { status, data } = await callApi<Version>(
        `${getTestCaseUrl(props.id)}test_case_version/${encodeURIComponent(props.versionId)}/`
    );
    if (status === 200) {
        version.value = data;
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
    <p v-else-if="version === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <h1>{{ version.title }}</h1>
        <p>
            {{ t('test_case_version.old', { version: version.version_number }) }}
            <RouterLink :to="{ name: 'test-case', params: { id } }">{{ t('test_case_version.back') }}</RouterLink>
        </p>
        <TestCaseContent :version="version" />
    </template>
</template>
