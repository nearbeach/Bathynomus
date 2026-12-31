<script setup lang="ts">
import { onMounted, ref, useTemplateRef } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRouter } from 'vue-router';
import { maxLength, required, WlkButton, WlkTextArea, WlkTextInput } from 'whelk-ui';
import ProductNav from '@/components/ProductNav.vue';
import TestCasePicker from '@/components/TestCasePicker.vue';
import { ADD_LEVEL, callApi, type FieldErrors } from '@/composables/api';
import { goToLogin } from '@/composables/navigation';
import { getTestRunsUrl, type TestRun, type TestRunList } from '@/composables/testRuns';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string }>();

const { t } = useI18n();
const router = useRouter();
usePageTitle(() => t('test_run_new.title'));

const titleInput = useTemplateRef('title-input');
const form = useTemplateRef('form');
const titleRules = [required(), maxLength(255)];
// The list says which product this is, and what the user can do
const list = ref<TestRunList | null>(null);
const state = ref<'loading' | 'ready' | 'missing' | 'failed'>('loading');
const title = ref('');
const description = ref('');
const testCases = ref<string[]>([]);
const errors = ref<FieldErrors>({});
const message = ref('');
const isRunning = ref(false);

async function load() {
    state.value = 'loading';
    const { status, data } = await callApi<TestRunList>(`${getTestRunsUrl(props.id)}?page_size=1`);
    if (status === 200) {
        list.value = data;
        state.value = 'ready';
    } else if (status === 401) {
        goToLogin();
    } else {
        state.value = status === 403 || status === 404 ? 'missing' : 'failed';
    }
}

async function create() {
    titleInput.value?.checkValidation();
    errors.value = {};
    message.value = '';
    if (title.value.trim() === '' || title.value.trim().length > 255) {
        form.value?.querySelector('input')?.focus();
        return;
    }
    if (testCases.value.length === 0) {
        message.value = t('test_run_new.pick_one');
        return;
    }

    isRunning.value = true;
    const { status, data } = await callApi<TestRun | FieldErrors>(getTestRunsUrl(props.id), 'POST', {
        title: title.value,
        description: description.value,
        test_cases: testCases.value,
    });
    isRunning.value = false;

    if (status === 201) {
        await router.push({ name: 'test-run', params: { id: props.id, runId: (data as TestRun).id } });
    } else if (status === 400) {
        errors.value = data as FieldErrors;
        message.value = t('test_cases' in errors.value ? 'test_run_new.gone' : 'product_form.check_fields');
    } else if (status === 401) {
        goToLogin();
    } else {
        message.value = status === 403 ? t('test_run_new.forbidden') : t('app.error');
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
    <p v-else-if="list === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="id" />
        <h1>{{ t('test_run_new.title') }}</h1>
        <p v-if="list.user_level < ADD_LEVEL">{{ t('test_run_new.forbidden') }}</p>
        <form v-else ref="form" class="panel" novalidate @submit.prevent="create">
            <WlkTextInput
                ref="title-input"
                v-model="title"
                :label="t('test_run.title')"
                :status="errors.title?.join(' ')"
                status-class="error"
                :validation-rules="titleRules"
            />
            <WlkTextArea v-model="description" :label="t('test_run.description')" :rows="3" />
            <TestCasePicker v-model="testCases" :product="list.product" />
            <div role="alert">
                <p v-if="message" class="message failed">{{ message }}</p>
            </div>
            <WlkButton class="primary" type="submit" :is-action-running="isRunning">
                {{ t('test_run_new.submit') }}
                <template #action-state>{{ t('test_run_new.submitting') }}</template>
            </WlkButton>
        </form>
    </template>
</template>

<style scoped>
h1 {
    margin-bottom: 1.5rem;
}
</style>
