<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRouter } from 'vue-router';
import { WlkButton } from 'whelk-ui';
import ProductNav from '@/components/ProductNav.vue';
import TestCaseContentView from '@/components/TestCaseContent.vue';
import TestCaseForm from '@/components/TestCaseForm.vue';
import VersionHistory from '@/components/VersionHistory.vue';
import { callApi, DELETE_LEVEL, EDIT_LEVEL, type FieldErrors } from '@/composables/api';
import { goToLogin } from '@/composables/navigation';
import {
    getFolders,
    getTestCaseUrl,
    sortFolders,
    type Folder,
    type TestCase,
    type TestCaseContent,
    type VersionSummary,
} from '@/composables/testCases';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string }>();

const { t } = useI18n();
const router = useRouter();
const heading = useTemplateRef('heading');
const testCase = ref<TestCase | null>(null);
const allFolders = ref<Folder[]>([]);
const versions = ref<VersionSummary[]>([]);
const state = ref<'loading' | 'ready' | 'missing' | 'failed'>('loading');
const isEditing = ref(false);
const isRunning = ref(false);
const hasConflict = ref(false);
const errors = ref<FieldErrors>({});
const message = ref('');
const savedMessage = ref('');
const folders = computed(() => sortFolders(allFolders.value));
const folderPath = computed(() => folders.value.find((folder) => folder.id === testCase.value?.folder)?.path);
usePageTitle(() => testCase.value?.current_version.title ?? t('test_case_list.title'));

function clearMessages() {
    errors.value = {};
    message.value = '';
    savedMessage.value = '';
    hasConflict.value = false;
}

function showLoadError(status: number) {
    if (status === 401) {
        goToLogin();
    } else {
        state.value = status === 403 || status === 404 ? 'missing' : 'failed';
    }
}

async function loadVersions(): Promise<number> {
    const { status, data } = await callApi<{ results: VersionSummary[] }>(
        `${getTestCaseUrl(props.id)}test_case_version/`
    );
    versions.value = data?.results ?? versions.value;
    return status;
}

async function load() {
    clearMessages();
    isEditing.value = false;
    const { status, data } = await callApi<TestCase>(getTestCaseUrl(props.id));
    if (status !== 200 || data === null) {
        showLoadError(status);
        return;
    }

    const [folderAnswer, versionStatus] = await Promise.all([getFolders(data.product), loadVersions()]);
    if (folderAnswer.status !== 200 || versionStatus !== 200) {
        showLoadError(folderAnswer.status === 200 ? versionStatus : folderAnswer.status);
        return;
    }

    allFolders.value = folderAnswer.data?.results ?? [];
    testCase.value = data;
    state.value = 'ready';
}

async function stopEditing() {
    isEditing.value = false;
    await nextTick();
    heading.value?.focus();
}

function edit() {
    clearMessages();
    isEditing.value = true;
}

function cancel() {
    clearMessages();
    return stopEditing();
}

async function save(folder: string, content: TestCaseContent, changeNote: string) {
    clearMessages();
    const oldVersion = testCase.value?.current_version.version_number;
    isRunning.value = true;
    const { status, data } = await callApi<TestCase | FieldErrors>(getTestCaseUrl(props.id), 'PATCH', {
        folder,
        ...content,
        change_note: changeNote,
        version_number: oldVersion,
    });
    isRunning.value = false;

    if (status === 200) {
        testCase.value = data as TestCase;
        const version = testCase.value.current_version.version_number;
        savedMessage.value = t(version === oldVersion ? 'test_case_page.saved_no_version' : 'test_case_page.saved', {
            version,
        });
        await Promise.all([stopEditing(), loadVersions()]);
    } else if (status === 400) {
        errors.value = data as FieldErrors;
        message.value = t('product_form.check_fields');
    } else if (status === 401) {
        goToLogin();
    } else if (status === 404) {
        state.value = 'missing';
    } else if (status === 409) {
        hasConflict.value = true;
        message.value = t('test_case_page.conflict');
    } else {
        message.value = status === 403 ? t('test_case_page.forbidden') : t('app.error');
    }
}

async function remove() {
    if (testCase.value === null || !window.confirm(t('test_case_page.confirm_delete'))) {
        return;
    }

    clearMessages();
    const { product, folder } = testCase.value;
    const { status } = await callApi(getTestCaseUrl(props.id), 'DELETE');
    if (status === 204 || status === 404) {
        await router.push({ name: 'test-cases', params: { id: product }, query: { folder } });
    } else if (status === 401) {
        goToLogin();
    } else {
        message.value = status === 403 ? t('test_case_page.forbidden') : t('app.error');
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
    <p v-else-if="testCase === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="testCase.product" />
        <h1 ref="heading" tabindex="-1">{{ testCase.current_version.title }}</h1>
        <p class="muted">{{ t('test_case_page.version', { version: testCase.current_version.version_number }) }}</p>
        <div role="alert">
            <p v-if="message" class="message failed">{{ message }}</p>
            <p v-if="hasConflict">
                <WlkButton class="secondary" type="button" @click="load">
                    {{ t('test_case_page.load_latest') }}
                </WlkButton>
            </p>
        </div>
        <div role="status">
            <p v-if="savedMessage" class="message done">{{ savedMessage }}</p>
        </div>

        <TestCaseForm
            v-if="isEditing"
            has-change-note
            :content="testCase.current_version"
            :folder="testCase.folder"
            :folders="folders"
            :errors="errors"
            :is-running="isRunning"
            :submit-label="t('test_case_page.save')"
            :running-label="t('test_case_page.saving')"
            @submit="save"
        >
            <button class="text-button" type="button" @click="cancel">{{ t('test_case_page.cancel') }}</button>
        </TestCaseForm>
        <template v-else>
            <div v-if="testCase.user_level >= EDIT_LEVEL" class="actions">
                <WlkButton class="primary" type="button" @click="edit">{{ t('test_case_page.edit') }}</WlkButton>
                <button
                    v-if="testCase.user_level >= DELETE_LEVEL"
                    class="text-button danger"
                    type="button"
                    @click="remove"
                >
                    {{ t('test_case_page.delete') }}
                </button>
            </div>
            <TestCaseContentView :version="testCase.current_version" :folder="folderPath" />
            <VersionHistory :id="testCase.id" :versions="versions" :current="testCase.current_version.id" />
        </template>
    </template>
</template>

<style scoped>
h1:focus {
    outline: none;
}

h1 + p {
    margin: 0.25rem 0 1.5rem;
}

.actions {
    margin-bottom: 1rem;
}
</style>
