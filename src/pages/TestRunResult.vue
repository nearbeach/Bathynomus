<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { onBeforeRouteLeave, onBeforeRouteUpdate, useRouter } from 'vue-router';
import { WlkButton, WlkTextArea } from 'whelk-ui';
import BugStatus from '@/components/BugStatus.vue';
import ProductNav from '@/components/ProductNav.vue';
import ResultStatus from '@/components/ResultStatus.vue';
import TestCaseContent from '@/components/TestCaseContent.vue';
import { ADD_LEVEL, callApi, EDIT_LEVEL } from '@/composables/api';
import { formatDate } from '@/composables/dates';
import { goToLogin } from '@/composables/navigation';
import {
    getNextOpen,
    getResultUrl,
    getTestRunUrl,
    FAILED,
    isFinished,
    STATUSES,
    type Result,
    type TestRun,
} from '@/composables/testRuns';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string; runId: string; resultId: string }>();

const { t } = useI18n();
const router = useRouter();
const testRun = ref<TestRun | null>(null);
const result = ref<Result | null>(null);
const state = ref<'loading' | 'ready' | 'missing' | 'failed'>('loading');
const status = ref(0);
const notes = ref('');
const isRunning = ref(false);
const message = ref('');
const savedMessage = ref('');
usePageTitle(() => result.value?.test_case_version.title ?? t('test_run_list.title'));

const results = computed(() => testRun.value?.results ?? []);
const index = computed(() => results.value.findIndex((row) => row.id === props.resultId));
const canEdit = computed(() => (result.value?.user_level ?? 0) >= EDIT_LEVEL);
// Offered once the failure is saved, so the bug can start from the notes
const canLogBug = computed(() => result.value?.status === FAILED && result.value.bug_level >= ADD_LEVEL);

const hasChanges = computed(
    () => result.value !== null && (status.value !== result.value.status || notes.value !== result.value.notes)
);
const canLeave = () => !hasChanges.value || window.confirm(t('result_page.confirm_leave'));
onBeforeRouteLeave(canLeave);
onBeforeRouteUpdate(canLeave);

const getRoute = (resultId: string) => ({
    name: 'test-run-result',
    params: { id: props.id, runId: props.runId, resultId },
});

function showLoadError(errorStatus: number) {
    if (errorStatus === 401) {
        goToLogin();
    } else {
        state.value = errorStatus === 403 || errorStatus === 404 ? 'missing' : 'failed';
    }
}

function show(data: Result) {
    result.value = data;
    status.value = data.status;
    notes.value = data.notes;
}

async function load() {
    const [runAnswer, resultAnswer] = await Promise.all([
        callApi<TestRun>(getTestRunUrl(props.id, props.runId)),
        callApi<Result>(getResultUrl(props.id, props.runId, props.resultId)),
    ]);

    if (runAnswer.data === null || runAnswer.status !== 200) {
        showLoadError(runAnswer.status);
    } else if (resultAnswer.data === null || resultAnswer.status !== 200) {
        showLoadError(resultAnswer.status);
    } else {
        testRun.value = runAnswer.data;
        show(resultAnswer.data);
        state.value = 'ready';
    }
}

/** Only send what this user changed, so somebody else's status or notes are not put back */
async function save(goToNext: boolean) {
    const old = result.value;
    if (old === null) {
        return;
    }

    message.value = '';
    savedMessage.value = '';
    const changes = {
        ...(status.value !== old.status && { status: status.value }),
        ...(notes.value !== old.notes && { notes: notes.value }),
    };
    isRunning.value = true;
    const answer = await callApi<Result>(getResultUrl(props.id, props.runId, props.resultId), 'PATCH', changes);
    isRunning.value = false;

    if (answer.status !== 200 || answer.data === null) {
        if (answer.status === 401) {
            goToLogin();
        } else if (answer.status === 404) {
            state.value = 'missing';
        } else {
            message.value = answer.status === 403 ? t('test_run_page.forbidden') : t('app.error');
        }
        return;
    }

    show(answer.data);
    const row = results.value[index.value];
    if (row !== undefined) {
        row.status = answer.data.status;
    }
    if (goToNext) {
        const next = getNextOpen(results.value, props.resultId);
        await router.push(
            next ? getRoute(next.id) : { name: 'test-run', params: { id: props.id, runId: props.runId } }
        );
    } else {
        savedMessage.value = t('result_page.saved');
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
    <p v-else-if="testRun === null || result === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="id" />
        <p class="back">
            <RouterLink :to="{ name: 'test-run', params: { id, runId } }">{{
                t('result_page.back', { title: testRun.title })
            }}</RouterLink>
        </p>
        <h1>{{ result.test_case_version.title }}</h1>
        <div class="heading">
            <p class="muted">
                {{
                    t('result_page.position', {
                        position: index + 1,
                        total: results.length,
                        version: result.test_case_version.version_number,
                    })
                }}
            </p>
            <nav class="actions" :aria-label="t('result_page.nav')">
                <RouterLink v-if="results[index - 1]" :to="getRoute(results[index - 1]!.id)">{{
                    t('result_page.previous')
                }}</RouterLink>
                <RouterLink v-if="results[index + 1]" :to="getRoute(results[index + 1]!.id)">{{
                    t('result_page.next')
                }}</RouterLink>
            </nav>
        </div>

        <TestCaseContent :version="result.test_case_version" />

        <section class="panel" aria-labelledby="result-title">
            <h2 id="result-title">{{ t('result_page.result') }}</h2>
            <p v-if="isFinished(result) && result.executed_at" class="muted">
                {{
                    t('result_page.executed', {
                        status: t(`status.${result.status}`),
                        date: formatDate(result.executed_at),
                        name: result.executed_by ?? '',
                    })
                }}
            </p>
            <form v-if="canEdit || result.can_write_notes" @submit.prevent="save(true)">
                <fieldset v-if="canEdit">
                    <legend>{{ t('result_page.status') }}</legend>
                    <label v-for="option in STATUSES" :key="option">
                        <input v-model="status" type="radio" name="status" :value="option" />
                        <ResultStatus :status="option" />
                    </label>
                </fieldset>
                <p v-else><ResultStatus :status="result.status" /></p>
                <WlkTextArea v-model="notes" :label="t('result_page.notes')" :rows="4" />
                <div role="alert">
                    <p v-if="message" class="message failed">{{ message }}</p>
                </div>
                <div role="status">
                    <p v-if="savedMessage" class="message done">{{ savedMessage }}</p>
                </div>
                <div class="actions">
                    <WlkButton v-if="canEdit" class="primary" type="submit" :is-action-running="isRunning">
                        {{ t('result_page.save_next') }}
                        <template #action-state>{{ t('result_page.saving') }}</template>
                    </WlkButton>
                    <WlkButton class="secondary" type="button" :disabled="isRunning" @click="save(false)">
                        {{ t('result_page.save') }}
                    </WlkButton>
                </div>
            </form>
            <template v-else>
                <p><ResultStatus :status="result.status" /></p>
                <p class="notes">{{ result.notes }}</p>
            </template>
        </section>

        <section v-if="result.bugs.length > 0 || canLogBug" class="panel" aria-labelledby="bugs-title">
            <h2 id="bugs-title">{{ t('result_page.bugs') }}</h2>
            <ul v-if="result.bugs.length > 0" class="bugs">
                <li v-for="bug in result.bugs" :key="bug.id">
                    <RouterLink :to="{ name: 'bug', params: { id: bug.product, bugId: bug.id } }">{{
                        t('bug_page.title', { number: bug.number, title: bug.title })
                    }}</RouterLink>
                    <BugStatus :status="bug.status" />
                </li>
            </ul>
            <RouterLink
                v-if="canLogBug"
                class="button-link"
                :to="{ name: 'new-bug', params: { id }, query: { run: runId, result: resultId } }"
                >{{ t('result_page.log_bug') }}</RouterLink
            >
        </section>
    </template>
</template>

<style scoped>
.back {
    margin: 0 0 0.5rem;
    overflow-wrap: anywhere;
}

.heading {
    margin: 0.25rem 0 1rem;

    > p {
        margin: 0;
    }
}

section {
    margin-top: 1rem;
}

h2 {
    margin: 0 0 0.75rem;
    font-size: 1.25rem;
}

fieldset {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    min-width: 0;
    margin: 0 0 1.5rem;
    padding: 0;
    border: 0;
}

legend {
    margin-bottom: 0.25rem;
    padding: 0;
}

label:has(> input[type='radio']) {
    display: flex;
    gap: 0.5rem;
    align-items: center;
    padding: 0.5rem 0.75rem;
    border: 1px solid var(--app-muted);
    border-radius: 0.25rem;
    cursor: pointer;

    &:has(:checked) {
        border-color: var(--app-deep);
        box-shadow: inset 0 0 0 1px var(--app-deep);
        font-weight: 600;
    }
}

.bugs {
    margin: 0 0 1rem;
    padding: 0;
    list-style: none;

    li {
        display: flex;
        flex-wrap: wrap;
        gap: 0.25rem 1rem;
        margin-bottom: 0.5rem;
        overflow-wrap: anywhere;
    }
}

.notes {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}
</style>
