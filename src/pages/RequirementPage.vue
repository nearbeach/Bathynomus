<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRouter } from 'vue-router';
import { WlkButton } from 'whelk-ui';
import BugStatus from '@/components/BugStatus.vue';
import ProductNav from '@/components/ProductNav.vue';
import RequirementForm from '@/components/RequirementForm.vue';
import ResultStatus from '@/components/ResultStatus.vue';
import RunSummary from '@/components/RunSummary.vue';
import TestCasePicker from '@/components/TestCasePicker.vue';
import { callApi, DELETE_LEVEL, EDIT_LEVEL, type FieldErrors } from '@/composables/api';
import { formatDate } from '@/composables/dates';
import { goToLogin } from '@/composables/navigation';
import { getRequirementUrl, type Requirement, type RequirementContent } from '@/composables/requirements';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string; requirementId: string }>();

const { t } = useI18n();
const router = useRouter();
const heading = useTemplateRef('heading');
const requirement = ref<Requirement | null>(null);
const state = ref<'loading' | 'ready' | 'missing' | 'failed'>('loading');
const editing = ref<'nothing' | 'details' | 'coverage'>('nothing');
const isRunning = ref(false);
const testCases = ref<string[]>([]);
const errors = ref<FieldErrors>({});
const message = ref('');
const savedMessage = ref('');
const canEdit = computed(() => (requirement.value?.user_level ?? 0) >= EDIT_LEVEL);
const product = computed(() => ({ id: props.id, title: requirement.value?.product_title ?? '' }));
usePageTitle(() => requirement.value?.title ?? t('requirement_list.title'));

const url = () => getRequirementUrl(props.id, props.requirementId);

async function load() {
    const { status, data } = await callApi<Requirement>(url());
    if (status === 200) {
        requirement.value = data;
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

function edit(part: 'details' | 'coverage') {
    clearMessages();
    testCases.value = requirement.value?.test_cases.map((testCase) => testCase.id) ?? [];
    editing.value = part;
}

async function stopEditing() {
    editing.value = 'nothing';
    await nextTick();
    heading.value?.focus();
}

function showError(status: number, data: unknown) {
    if (status === 400) {
        errors.value = data as FieldErrors;
        message.value = t('test_cases' in errors.value ? 'requirement_page.gone' : 'product_form.check_fields');
    } else if (status === 401) {
        goToLogin();
    } else if (status === 404) {
        state.value = 'missing';
    } else {
        message.value = status === 403 ? t('requirement_page.forbidden') : t('app.error');
    }
}

async function save(changes: Partial<RequirementContent> | { test_cases: string[] }) {
    clearMessages();
    isRunning.value = true;
    const { status, data } = await callApi<Requirement>(url(), 'PATCH', changes);
    isRunning.value = false;
    if (status === 200) {
        requirement.value = data;
        savedMessage.value = t('requirement_page.saved');
        await stopEditing();
    } else {
        showError(status, data);
    }
}

async function remove() {
    if (!window.confirm(t('requirement_page.confirm_delete'))) {
        return;
    }

    clearMessages();
    const { status, data } = await callApi(url(), 'DELETE');
    if (status === 204 || status === 404) {
        await router.push({ name: 'requirements', params: { id: props.id } });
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
    <p v-else-if="requirement === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="id" />
        <p class="muted product">{{ requirement.product_title }}</p>
        <h1 ref="heading" tabindex="-1">{{ requirement.title }}</h1>
        <p class="muted">
            {{ t('test_run_list.created', { date: formatDate(requirement.date_created), name: requirement.created_by }) }}
        </p>
        <div v-if="editing === 'nothing'" role="alert">
            <p v-if="message" class="message failed">{{ message }}</p>
        </div>
        <div role="status">
            <p v-if="savedMessage" class="message done">{{ savedMessage }}</p>
        </div>

        <RequirementForm
            v-if="editing === 'details'"
            :content="requirement"
            :errors="errors"
            :is-running="isRunning"
            :submit-label="t('requirement_page.save')"
            :running-label="t('requirement_page.saving')"
            can-cancel
            @submit="save"
            @cancel="stopEditing"
        >
            <template #message>
                <p v-if="message" class="message failed">{{ message }}</p>
            </template>
        </RequirementForm>
        <template v-else>
            <dl class="details">
                <div>
                    <dt>{{ t('requirement.status') }}</dt>
                    <dd>{{ t(`requirement.status_${requirement.status}`) }}</dd>
                </div>
                <div>
                    <dt>{{ t('requirement.priority') }}</dt>
                    <dd>{{ t(`test_case.priority_${requirement.priority}`) }}</dd>
                </div>
            </dl>
            <p v-if="requirement.description" class="description">{{ requirement.description }}</p>
            <p v-else class="muted">{{ t('product_page.no_description') }}</p>
            <div v-if="editing === 'nothing'" class="actions">
                <button v-if="canEdit" class="text-button" type="button" @click="edit('details')">
                    {{ t('requirement_page.edit') }}
                </button>
                <button
                    v-if="requirement.user_level >= DELETE_LEVEL"
                    class="text-button danger"
                    type="button"
                    @click="remove"
                >
                    {{ t('requirement_page.delete') }}
                </button>
            </div>
        </template>

        <div class="heading coverage-heading">
            <h2>{{ t('requirement.coverage') }}</h2>
            <button v-if="canEdit && editing === 'nothing'" class="text-button" type="button" @click="edit('coverage')">
                {{ t('requirement_page.edit_coverage') }}
            </button>
        </div>

        <form v-if="editing === 'coverage'" class="panel" novalidate @submit.prevent="save({ test_cases: testCases })">
            <TestCasePicker
                v-model="testCases"
                :product="product"
                :help="t('requirement_page.coverage_help')"
                only-product
            />
            <div role="alert">
                <p v-if="message" class="message failed">{{ message }}</p>
            </div>
            <div class="actions">
                <WlkButton class="primary" type="submit" :is-action-running="isRunning">
                    {{ t('requirement_page.save') }}
                    <template #action-state>{{ t('requirement_page.saving') }}</template>
                </WlkButton>
                <button class="text-button" type="button" @click="stopEditing">
                    {{ t('requirement_page.cancel') }}
                </button>
            </div>
        </form>
        <template v-else>
            <div v-if="requirement.test_cases.length === 0" class="panel" role="status">
                {{ t('requirement_page.not_covered') }}
            </div>
            <template v-else>
                <RunSummary class="panel summary" has-details :summary="requirement.coverage" />
                <p class="muted">{{ t('requirement_page.last_result_help') }}</p>
                <div class="panel table" tabindex="0" role="region" :aria-label="t('requirement.coverage')">
                    <table>
                        <thead>
                            <tr>
                                <th scope="col">{{ t('test_case.title') }}</th>
                                <th scope="col">{{ t('requirement_page.last_result') }}</th>
                                <th scope="col">{{ t('test_case.priority') }}</th>
                                <th scope="col">{{ t('requirement_page.test_run') }}</th>
                                <th scope="col">{{ t('test_run_page.executed_at') }}</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr v-for="testCase in requirement.test_cases" :key="testCase.id">
                                <td class="name">
                                    <RouterLink :to="{ name: 'test-case', params: { id: testCase.id } }">{{
                                        testCase.title
                                    }}</RouterLink>
                                </td>
                                <td><ResultStatus :status="testCase.last_result?.status ?? 0" /></td>
                                <td>{{ t(`test_case.priority_${testCase.priority}`) }}</td>
                                <td class="name">
                                    <RouterLink
                                        v-if="testCase.last_result"
                                        :to="{
                                            name: 'test-run-result',
                                            params: {
                                                id: testCase.last_result.test_run.product,
                                                runId: testCase.last_result.test_run.id,
                                                resultId: testCase.last_result.id,
                                            },
                                        }"
                                        >{{ testCase.last_result.test_run.title }}</RouterLink
                                    >
                                </td>
                                <td>{{ testCase.last_result && formatDate(testCase.last_result.executed_at) }}</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </template>
        </template>

        <template v-if="requirement.bugs.length > 0">
            <h2 class="bugs-heading">{{ t('requirement_page.bugs') }}</h2>
            <p class="muted">{{ t('requirement_page.bugs_help') }}</p>
            <div class="panel table" tabindex="0" role="region" :aria-label="t('requirement_page.bugs')">
                <table>
                    <thead>
                        <tr>
                            <th scope="col">{{ t('bug.title') }}</th>
                            <th scope="col">{{ t('bug.status') }}</th>
                            <th scope="col">{{ t('bug.severity') }}</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr v-for="bug in requirement.bugs" :key="bug.id">
                            <td class="name">
                                <RouterLink :to="{ name: 'bug', params: { id: bug.product, bugId: bug.id } }">{{
                                    t('bug_page.title', { number: bug.number, title: bug.title })
                                }}</RouterLink>
                            </td>
                            <td><BugStatus :status="bug.status" /></td>
                            <td>{{ t(`bug.severity_${bug.severity}`) }}</td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </template>
    </template>
</template>

<style scoped>
.product {
    margin: 0;
    overflow-wrap: anywhere;
}

h1:focus {
    outline: none;
}

h1 + p {
    margin: 0.25rem 0 1.5rem;
}

h2 {
    margin: 0;
    font-size: 1.25rem;
}

.details {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem 2rem;
    margin: 0 0 1rem;

    dt {
        color: var(--app-muted);
        font-size: 0.875rem;
    }

    dd {
        margin: 0;
        font-weight: 600;
    }
}

.description {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.coverage-heading {
    margin: 2rem 0 0.75rem;
}

.summary {
    margin-bottom: 0.5rem;
}

.bugs-heading {
    margin: 2rem 0 0.25rem;
}
</style>
