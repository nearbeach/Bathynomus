<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRouter } from 'vue-router';
import { maxLength, required, WlkButton, WlkTextArea, WlkTextInput } from 'whelk-ui';
import ProductNav from '@/components/ProductNav.vue';
import ResultStatus from '@/components/ResultStatus.vue';
import RunSummary from '@/components/RunSummary.vue';
import { callApi, DELETE_LEVEL, EDIT_LEVEL, type FieldErrors } from '@/composables/api';
import { formatDate } from '@/composables/dates';
import { goToLogin } from '@/composables/navigation';
import { getNextOpen, getTestRunUrl, type TestRun } from '@/composables/testRuns';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string; runId: string }>();

const { t } = useI18n();
const router = useRouter();
const heading = useTemplateRef('heading');
const titleInput = useTemplateRef('title-input');
const titleRules = [required(), maxLength(255)];
const testRun = ref<TestRun | null>(null);
const state = ref<'loading' | 'ready' | 'missing' | 'failed'>('loading');
const isEditing = ref(false);
const isRunning = ref(false);
const title = ref('');
const description = ref('');
const errors = ref<FieldErrors>({});
const message = ref('');
const savedMessage = ref('');
const nextOpen = computed(() => getNextOpen(testRun.value?.results ?? []));
usePageTitle(() => testRun.value?.title ?? t('test_run_list.title'));

const url = () => getTestRunUrl(props.id, props.runId);

async function load() {
    const { status, data } = await callApi<TestRun>(url());
    if (status === 200) {
        testRun.value = data;
        state.value = 'ready';
    } else if (status === 401) {
        goToLogin();
    } else {
        state.value = status === 403 || status === 404 ? 'missing' : 'failed';
    }
}

function clearMessages() {
    errors.value = {};
    message.value = '';
    savedMessage.value = '';
}

function edit() {
    clearMessages();
    title.value = testRun.value?.title ?? '';
    description.value = testRun.value?.description ?? '';
    isEditing.value = true;
}

async function stopEditing() {
    isEditing.value = false;
    await nextTick();
    heading.value?.focus();
}

function showError(status: number, data: unknown) {
    if (status === 400) {
        errors.value = data as FieldErrors;
        message.value = t('product_form.check_fields');
    } else if (status === 401) {
        goToLogin();
    } else if (status === 404) {
        state.value = 'missing';
    } else {
        message.value = status === 403 ? t('test_run_page.forbidden') : t('app.error');
    }
}

async function save() {
    titleInput.value?.checkValidation();
    if (title.value.trim() === '' || title.value.trim().length > 255) {
        return;
    }

    clearMessages();
    isRunning.value = true;
    const { status, data } = await callApi<TestRun>(url(), 'PATCH', {
        title: title.value,
        description: description.value,
    });
    isRunning.value = false;
    if (status === 200) {
        testRun.value = data;
        savedMessage.value = t('test_run_page.saved');
        await stopEditing();
    } else {
        showError(status, data);
    }
}

async function remove() {
    if (!window.confirm(t('test_run_page.confirm_delete'))) {
        return;
    }

    clearMessages();
    const { status, data } = await callApi(url(), 'DELETE');
    if (status === 204 || status === 404) {
        await router.push({ name: 'test-runs', params: { id: props.id } });
    } else {
        showError(status, data);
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
    <p v-else-if="testRun === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="id" />
        <h1 ref="heading" tabindex="-1">{{ testRun.title }}</h1>
        <p class="muted">
            {{ t('test_run_list.created', { date: formatDate(testRun.date_created), name: testRun.created_by }) }}
        </p>
        <div role="alert">
            <p v-if="message" class="message failed">{{ message }}</p>
        </div>
        <div role="status">
            <p v-if="savedMessage" class="message done">{{ savedMessage }}</p>
        </div>

        <form v-if="isEditing" class="panel" novalidate @submit.prevent="save">
            <WlkTextInput
                ref="title-input"
                v-model="title"
                :label="t('test_run.title')"
                :status="errors.title?.join(' ')"
                status-class="error"
                :validation-rules="titleRules"
            />
            <WlkTextArea v-model="description" :label="t('test_run.description')" :rows="3" />
            <div class="actions">
                <WlkButton class="primary" type="submit" :is-action-running="isRunning">
                    {{ t('test_run_page.save') }}
                    <template #action-state>{{ t('test_run_page.saving') }}</template>
                </WlkButton>
                <button class="text-button" type="button" @click="stopEditing">{{ t('test_run_page.cancel') }}</button>
            </div>
        </form>
        <template v-else>
            <p v-if="testRun.description" class="description">{{ testRun.description }}</p>
            <div class="actions">
                <RouterLink
                    v-if="nextOpen && testRun.user_level >= EDIT_LEVEL"
                    class="button-link"
                    :to="{ name: 'test-run-result', params: { id, runId, resultId: nextOpen.id } }"
                    >{{
                        t(testRun.summary.finished === 0 ? 'test_run_page.start' : 'test_run_page.continue')
                    }}</RouterLink
                >
                <strong v-else-if="!nextOpen && testRun.summary.total > 0">{{ t('test_run_page.all_done') }}</strong>
                <RouterLink :to="{ name: 'test-run-report', params: { id, runId } }">{{
                    t('test_run_page.report')
                }}</RouterLink>
                <button v-if="testRun.user_level >= EDIT_LEVEL" class="text-button" type="button" @click="edit">
                    {{ t('test_run_page.edit') }}
                </button>
                <button
                    v-if="testRun.user_level >= DELETE_LEVEL"
                    class="text-button danger"
                    type="button"
                    @click="remove"
                >
                    {{ t('test_run_page.delete') }}
                </button>
            </div>
        </template>

        <RunSummary class="panel summary" has-details :summary="testRun.summary" />

        <h2>{{ t('test_run_page.results') }}</h2>
        <div class="panel table" tabindex="0" role="region" :aria-label="t('test_run_page.results')">
            <table>
                <thead>
                    <tr>
                        <th scope="col">{{ t('test_case.title') }}</th>
                        <th scope="col">{{ t('test_run_page.status') }}</th>
                        <th scope="col">{{ t('test_case.priority') }}</th>
                        <th scope="col">{{ t('test_run_page.executed_by') }}</th>
                        <th scope="col">{{ t('test_run_page.executed_at') }}</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="result in testRun.results" :key="result.id">
                        <td class="name">
                            <RouterLink :to="{ name: 'test-run-result', params: { id, runId, resultId: result.id } }">{{
                                result.title
                            }}</RouterLink>
                        </td>
                        <td><ResultStatus :status="result.status" /></td>
                        <td>{{ t(`test_case.priority_${result.priority}`) }}</td>
                        <td>{{ result.executed_by }}</td>
                        <td>{{ result.executed_at && formatDate(result.executed_at) }}</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </template>
</template>

<style scoped>
h1:focus {
    outline: none;
}

h1 + p {
    margin: 0.25rem 0 1.5rem;
}

h2 {
    margin: 2rem 0 0.75rem;
    font-size: 1.25rem;
}

.description {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.summary {
    margin-top: 1.5rem;
}
</style>
