<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRoute, useRouter } from 'vue-router';
import { WlkButton } from 'whelk-ui';
import ProductNav from '@/components/ProductNav.vue';
import TestCaseForm from '@/components/TestCaseForm.vue';
import { ADD_LEVEL, callApi, type FieldErrors } from '@/composables/api';
import { goToLogin } from '@/composables/navigation';
import {
    getFolders,
    sortFolders,
    type FolderList,
    type TestCase,
    type TestCaseContent,
} from '@/composables/testCases';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string }>();

const { t } = useI18n();
const route = useRoute();
const router = useRouter();
usePageTitle(() => t('test_case_new.title'));

const EMPTY: TestCaseContent = {
    title: '',
    preconditions: '',
    priority: 2,
    automation_status: 1,
    steps: [{ action: '', expected_result: '' }],
};

const folderList = ref<FolderList | null>(null);
const state = ref<'loading' | 'ready' | 'missing' | 'failed'>('loading');
const folders = computed(() => sortFolders(folderList.value?.results ?? []));
const firstFolder = computed(
    () => (folders.value.find((folder) => folder.id === route.query.folder) ?? folders.value[0])?.id ?? ''
);
const errors = ref<FieldErrors>({});
const message = ref('');
const isRunning = ref(false);

async function load() {
    state.value = 'loading';
    const { status, data } = await getFolders(props.id);
    if (status === 200) {
        folderList.value = data;
        state.value = 'ready';
    } else if (status === 401) {
        goToLogin();
    } else {
        state.value = status === 403 || status === 400 ? 'missing' : 'failed';
    }
}

async function create(folder: string, content: TestCaseContent) {
    errors.value = {};
    message.value = '';
    isRunning.value = true;
    const { status, data } = await callApi<TestCase | FieldErrors>('test_case/', 'POST', { folder, ...content });
    isRunning.value = false;

    if (status === 201) {
        await router.push({ name: 'test-case', params: { id: (data as TestCase).id } });
    } else if (status === 400) {
        errors.value = data as FieldErrors;
        message.value = t('product_form.check_fields');
    } else if (status === 401) {
        goToLogin();
    } else {
        message.value = status === 403 ? t('test_case_new.forbidden') : t('app.error');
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
    <p v-else-if="folderList === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="id" />
        <h1>{{ t('test_case_new.title') }}</h1>
        <div role="alert">
            <p v-if="message" class="message failed">{{ message }}</p>
        </div>
        <p v-if="folderList.user_level < ADD_LEVEL">{{ t('test_case_new.forbidden') }}</p>
        <p v-else-if="folders.length === 0">{{ t('test_case_list.no_folders') }}</p>
        <TestCaseForm
            v-else
            :content="EMPTY"
            :folder="firstFolder"
            :folders="folders"
            :errors="errors"
            :is-running="isRunning"
            :submit-label="t('test_case_new.submit')"
            :running-label="t('test_case_new.submitting')"
            @submit="create"
        />
    </template>
</template>

<style scoped>
h1 {
    margin-bottom: 1.5rem;
}
</style>
