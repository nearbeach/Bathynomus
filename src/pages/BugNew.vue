<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRoute, useRouter } from 'vue-router';
import { WlkButton } from 'whelk-ui';
import BugForm from '@/components/BugForm.vue';
import ProductNav from '@/components/ProductNav.vue';
import ResultStatus from '@/components/ResultStatus.vue';
import { ADD_LEVEL, callApi, type FieldErrors } from '@/composables/api';
import { EMPTY_BUG, getBugsUrl, type Bug, type BugContent, type BugList } from '@/composables/bugs';
import { goToLogin } from '@/composables/navigation';
import { getResultUrl, type Result } from '@/composables/testRuns';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string }>();

const { t } = useI18n();
const route = useRoute();
const router = useRouter();
usePageTitle(() => t('bug_new.title'));

// A bug logged from a failed result starts with what the test case says
const runId = typeof route.query.run === 'string' ? route.query.run : '';
const resultId = typeof route.query.result === 'string' ? route.query.result : '';

// The list says which product this is, who can have the bug, and what the user can do
const list = ref<BugList | null>(null);
const result = ref<Result | null>(null);
const content = ref<BugContent>({ ...EMPTY_BUG });
const state = ref<'loading' | 'ready' | 'missing' | 'failed'>('loading');
const errors = ref<FieldErrors>({});
const message = ref('');
const isRunning = ref(false);

function fromResult(found: Result): BugContent {
    const version = found.test_case_version;
    const steps = version.steps.map((step, index) => `${index + 1}. ${step.action}`).join('\n');
    const expected = version.steps
        .map((step, index) => (step.expected_result ? `${index + 1}. ${step.expected_result}` : ''))
        .filter((line) => line !== '')
        .join('\n');
    return {
        ...EMPTY_BUG,
        steps_to_reproduce: version.preconditions ? `${version.preconditions}\n\n${steps}` : steps,
        expected_result: expected,
        actual_result: found.notes,
    };
}

function showLoadError(status: number) {
    if (status === 401) {
        goToLogin();
    } else {
        state.value = status === 403 || status === 404 ? 'missing' : 'failed';
    }
}

async function load() {
    state.value = 'loading';
    const [listAnswer, resultAnswer] = await Promise.all([
        callApi<BugList>(`${getBugsUrl(props.id)}?page_size=1`),
        resultId && runId ? callApi<Result>(getResultUrl(props.id, runId, resultId)) : null,
    ]);

    if (listAnswer.status !== 200 || listAnswer.data === null) {
        showLoadError(listAnswer.status);
    } else if (resultAnswer !== null && (resultAnswer.status !== 200 || resultAnswer.data === null)) {
        showLoadError(resultAnswer.status);
    } else {
        list.value = listAnswer.data;
        result.value = resultAnswer?.data ?? null;
        content.value = result.value ? fromResult(result.value) : { ...EMPTY_BUG };
        state.value = 'ready';
    }
}

async function create(bug: BugContent) {
    errors.value = {};
    message.value = '';
    isRunning.value = true;
    const { status, data } = await callApi<Bug | FieldErrors>(getBugsUrl(props.id), 'POST', {
        ...bug,
        test_case_results: result.value ? [result.value.id] : [],
    });
    isRunning.value = false;

    if (status === 201) {
        await router.push({ name: 'bug', params: { id: props.id, bugId: (data as Bug).id } });
    } else if (status === 400) {
        errors.value = data as FieldErrors;
        message.value = t('test_case_results' in errors.value ? 'bug_new.result_gone' : 'product_form.check_fields');
    } else if (status === 401) {
        goToLogin();
    } else {
        message.value = status === 403 ? t('bug_new.forbidden') : t('app.error');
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
    <p v-else-if="list === null || state === 'loading'" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="id" />
        <p class="muted product">{{ list.product.title }}</p>
        <h1>{{ t('bug_new.title') }}</h1>
        <p v-if="list.user_level < ADD_LEVEL">{{ t('bug_new.forbidden') }}</p>
        <template v-else>
            <p v-if="result" class="found-in">
                {{ t('bug_new.found_in', { title: result.test_case_version.title }) }}
                <ResultStatus :status="result.status" />
                <RouterLink :to="{ name: 'test-run-result', params: { id, runId, resultId } }">{{
                    t('bug_new.back_to_result')
                }}</RouterLink>
            </p>
            <p class="muted">{{ t('bug_new.help') }}</p>
            <BugForm
                :content="content"
                :assignees="list.assignees"
                :errors="errors"
                :is-running="isRunning"
                :submit-label="t('bug_new.submit')"
                :running-label="t('bug_new.submitting')"
                @submit="create"
            >
                <template #message>
                    <p v-if="message" class="message failed">{{ message }}</p>
                </template>
            </BugForm>
        </template>
    </template>
</template>

<style scoped>
.product {
    margin: 0;
    overflow-wrap: anywhere;
}

h1 {
    margin-bottom: 1rem;
}

.found-in {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem 1rem;
    align-items: center;
    overflow-wrap: anywhere;
}
</style>
