<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRouter } from 'vue-router';
import { WlkButton, WlkSelect, WlkTextArea, WlkTextInput } from 'whelk-ui';
import BugForm from '@/components/BugForm.vue';
import BugStatus from '@/components/BugStatus.vue';
import ProductNav from '@/components/ProductNav.vue';
import ResultStatus from '@/components/ResultStatus.vue';
import { callApi, DELETE_LEVEL, EDIT_LEVEL, type FieldErrors } from '@/composables/api';
import {
    BUG_STATUSES,
    DUPLICATE,
    getBugUrl,
    RESOLUTIONS,
    RESOLVED,
    type Bug,
    type BugContent,
    type BugWorkflow,
} from '@/composables/bugs';
import { formatDate } from '@/composables/dates';
import { goToLogin } from '@/composables/navigation';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string; bugId: string }>();

const { t } = useI18n();
const router = useRouter();
const heading = useTemplateRef('heading');
const bug = ref<Bug | null>(null);
const state = ref<'loading' | 'ready' | 'missing' | 'failed'>('loading');
const isEditing = ref(false);
const isRunning = ref(false);
const errors = ref<FieldErrors>({});
const message = ref('');
const savedMessage = ref('');
const canEdit = computed(() => (bug.value?.user_level ?? 0) >= EDIT_LEVEL);
usePageTitle(() => (bug.value ? t('bug_page.title', { number: bug.value.number, title: bug.value.title }) : t('bug_list.title')));

// The workflow form is always there for people who can change the bug
const workflow = ref<BugWorkflow>({
    status: 0,
    resolution: null,
    duplicate_of: null,
    root_cause: '',
    fix_description: '',
    fix_link: '',
});
const isResolved = computed(() => workflow.value.status >= RESOLVED);
const statusOptions = BUG_STATUSES.map((value) => ({ value, label: t(`bug.status_${value}`) }));
const resolutionOptions = [
    { value: '', label: t('bug_form.choose') },
    ...RESOLUTIONS.map((value) => ({ value, label: t(`bug.resolution_${value}`) })),
];
const resolution = computed({
    get: () => workflow.value.resolution ?? '',
    set: (value: number | string) => (workflow.value.resolution = value === '' ? null : Number(value)),
});
const duplicateOf = computed({
    get: () => (workflow.value.duplicate_of === null ? '' : String(workflow.value.duplicate_of)),
    set: (value: string) => (workflow.value.duplicate_of = /^\d+$/.test(value.trim()) ? Number(value.trim()) : null),
});

const url = () => getBugUrl(props.id, props.bugId);

function show(data: Bug) {
    bug.value = data;
    workflow.value = {
        status: data.status,
        resolution: data.resolution,
        duplicate_of: data.duplicate_of?.number ?? null,
        root_cause: data.root_cause,
        fix_description: data.fix_description,
        fix_link: data.fix_link,
    };
}

async function load() {
    const { status, data } = await callApi<Bug>(url());
    if (status === 200 && data !== null) {
        show(data);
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
    isEditing.value = true;
}

async function stopEditing() {
    isEditing.value = false;
    await nextTick();
    heading.value?.focus();
}

async function send(changes: object): Promise<boolean> {
    clearMessages();
    isRunning.value = true;
    const { status, data } = await callApi<Bug | FieldErrors>(url(), 'PATCH', changes);
    isRunning.value = false;

    if (status === 200) {
        show(data as Bug);
        savedMessage.value = t('requirement_page.saved');
        return true;
    }
    if (status === 400) {
        errors.value = data as FieldErrors;
        message.value = t('product_form.check_fields');
    } else if (status === 401) {
        goToLogin();
    } else if (status === 404) {
        state.value = 'missing';
    } else if (status === 409) {
        // Show what the other person saved, so the user can decide again
        await load();
        message.value = t('bug_page.conflict');
    } else {
        message.value = status === 403 ? t('bug_page.forbidden') : t('app.error');
    }
    return false;
}

async function saveDetails(content: BugContent) {
    if (await send(content)) {
        await stopEditing();
    }
}

/** Only send what this user changed, so somebody else's work is not put back */
async function saveWorkflow() {
    const old = bug.value;
    if (old === null) {
        return;
    }

    const changes: Record<string, unknown> = {};
    const wanted = workflow.value;
    if (wanted.status !== old.status) {
        changes.status = wanted.status;
        changes.expected_status = old.status;
    }
    for (const field of ['resolution', 'root_cause', 'fix_description', 'fix_link'] as const) {
        if (wanted[field] !== old[field]) {
            changes[field] = wanted[field];
        }
    }
    if (wanted.duplicate_of !== (old.duplicate_of?.number ?? null)) {
        changes.duplicate_of = wanted.duplicate_of;
    }
    await send(changes);
}

async function remove() {
    if (!window.confirm(t('bug_page.confirm_delete'))) {
        return;
    }

    clearMessages();
    const { status } = await callApi(url(), 'DELETE');
    if (status === 204 || status === 404) {
        await router.push({ name: 'bugs', params: { id: props.id } });
    } else if (status === 401) {
        goToLogin();
    } else {
        message.value = status === 403 ? t('bug_page.forbidden') : t('app.error');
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
    <p v-else-if="bug === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="id" />
        <p class="muted product">{{ bug.product_title }}</p>
        <h1 ref="heading" tabindex="-1">{{ t('bug_page.title', { number: bug.number, title: bug.title }) }}</h1>
        <p class="muted">
            {{ t('bug_page.reported', { date: formatDate(bug.date_created), name: bug.created_by }) }}
        </p>
        <div v-if="!isEditing" role="alert">
            <p v-if="message" class="message failed">{{ message }}</p>
        </div>
        <div role="status">
            <p v-if="savedMessage" class="message done">{{ savedMessage }}</p>
        </div>

        <dl class="details">
            <div>
                <dt>{{ t('bug.status') }}</dt>
                <dd><BugStatus :status="bug.status" /></dd>
            </div>
            <div v-if="bug.resolution !== null">
                <dt>{{ t('bug.resolution') }}</dt>
                <dd>{{ t(`bug.resolution_${bug.resolution}`) }}</dd>
            </div>
            <div v-if="bug.duplicate_of">
                <dt>{{ t('bug.duplicate_of') }}</dt>
                <dd>
                    <RouterLink :to="{ name: 'bug', params: { id, bugId: bug.duplicate_of.id } }">{{
                        t('bug_page.title', { number: bug.duplicate_of.number, title: bug.duplicate_of.title })
                    }}</RouterLink>
                </dd>
            </div>
            <div>
                <dt>{{ t('bug.severity') }}</dt>
                <dd>{{ t(`bug.severity_${bug.severity}`) }}</dd>
            </div>
            <div>
                <dt>{{ t('bug.priority') }}</dt>
                <dd>{{ t(`test_case.priority_${bug.priority}`) }}</dd>
            </div>
            <div>
                <dt>{{ t('bug.assigned_to') }}</dt>
                <dd>{{ bug.assigned_to_name ?? t('bug.nobody') }}</dd>
            </div>
            <div>
                <dt>{{ t('bug.environment') }}</dt>
                <dd>{{ t(`bug.environment_${bug.environment}`) }}</dd>
            </div>
            <div>
                <dt>{{ t('bug.reproducibility') }}</dt>
                <dd>{{ t(`bug.reproducibility_${bug.reproducibility}`) }}</dd>
            </div>
            <div>
                <dt>{{ t('bug.bug_type') }}</dt>
                <dd>{{ t(`bug.bug_type_${bug.bug_type}`) }}</dd>
            </div>
            <div v-if="bug.build_version">
                <dt>{{ t('bug.build_version') }}</dt>
                <dd>{{ bug.build_version }}</dd>
            </div>
            <div v-if="bug.platform">
                <dt>{{ t('bug.platform') }}</dt>
                <dd>{{ bug.platform }}</dd>
            </div>
            <div v-if="bug.target_release">
                <dt>{{ t('bug.target_release') }}</dt>
                <dd>{{ bug.target_release }}</dd>
            </div>
        </dl>

        <BugForm
            v-if="isEditing"
            :content="bug"
            :assignees="bug.assignees"
            :errors="errors"
            :is-running="isRunning"
            :submit-label="t('requirement_page.save')"
            :running-label="t('requirement_page.saving')"
            can-cancel
            @submit="saveDetails"
            @cancel="stopEditing"
        >
            <template #message>
                <p v-if="message" class="message failed">{{ message }}</p>
            </template>
        </BugForm>
        <template v-else>
            <h2>{{ t('bug.steps_to_reproduce') }}</h2>
            <p class="text">{{ bug.steps_to_reproduce }}</p>
            <div class="columns">
                <div>
                    <h2>{{ t('bug.expected_result') }}</h2>
                    <p class="text">{{ bug.expected_result }}</p>
                </div>
                <div>
                    <h2>{{ t('bug.actual_result') }}</h2>
                    <p class="text">{{ bug.actual_result }}</p>
                </div>
            </div>
            <template v-if="bug.description">
                <h2>{{ t('bug.description') }}</h2>
                <p class="text">{{ bug.description }}</p>
            </template>
            <template v-if="bug.has_workaround">
                <h2>{{ t('bug.workaround') }}</h2>
                <p class="text">{{ bug.workaround || t('bug_page.workaround_exists') }}</p>
            </template>
            <div class="actions">
                <button v-if="canEdit" class="text-button" type="button" @click="edit">
                    {{ t('requirement_page.edit') }}
                </button>
                <button v-if="bug.user_level >= DELETE_LEVEL" class="text-button danger" type="button" @click="remove">
                    {{ t('requirement_page.delete') }}
                </button>
            </div>
        </template>

        <section class="panel" aria-labelledby="workflow-title">
            <h2 id="workflow-title">{{ t('bug_page.workflow') }}</h2>
            <ul class="muted dates">
                <li v-if="bug.resolved_at">{{ t('bug_page.resolved_at', { date: formatDate(bug.resolved_at) }) }}</li>
                <li v-if="bug.verified_at">
                    {{ t('bug_page.verified', { date: formatDate(bug.verified_at), name: bug.verified_by ?? '' }) }}
                </li>
                <li v-if="bug.closed_at">{{ t('bug_page.closed_at', { date: formatDate(bug.closed_at) }) }}</li>
            </ul>
            <form v-if="canEdit && !isEditing" novalidate @submit.prevent="saveWorkflow">
                <div class="columns">
                    <WlkSelect v-model="workflow.status" :label="t('bug.status')" :options="statusOptions" />
                    <WlkSelect
                        v-if="isResolved"
                        v-model="resolution"
                        :label="t('bug.resolution')"
                        :options="resolutionOptions"
                        :status="errors.resolution?.join(' ')"
                        status-class="error"
                    />
                    <WlkTextInput
                        v-if="isResolved && workflow.resolution === DUPLICATE"
                        v-model="duplicateOf"
                        :label="t('bug_page.duplicate_number')"
                        :status="errors.duplicate_of?.join(' ')"
                        status-class="error"
                    />
                </div>
                <p v-if="!isResolved" class="muted help">{{ t('bug_page.resolution_help') }}</p>
                <WlkTextArea v-model="workflow.root_cause" :label="t('bug.root_cause')" :rows="2" />
                <WlkTextArea v-model="workflow.fix_description" :label="t('bug.fix_description')" :rows="2" />
                <WlkTextInput
                    v-model="workflow.fix_link"
                    :label="t('bug.fix_link')"
                    :placeholder-text="t('bug_page.fix_link_example')"
                    :status="errors.fix_link?.join(' ')"
                    status-class="error"
                />
                <div class="actions">
                    <WlkButton class="primary" type="submit" :is-action-running="isRunning">
                        {{ t('bug_page.save_workflow') }}
                        <template #action-state>{{ t('requirement_page.saving') }}</template>
                    </WlkButton>
                </div>
            </form>
            <dl v-else class="resolution">
                <div v-if="bug.root_cause">
                    <dt>{{ t('bug.root_cause') }}</dt>
                    <dd class="text">{{ bug.root_cause }}</dd>
                </div>
                <div v-if="bug.fix_description">
                    <dt>{{ t('bug.fix_description') }}</dt>
                    <dd class="text">{{ bug.fix_description }}</dd>
                </div>
                <div v-if="bug.fix_link">
                    <dt>{{ t('bug.fix_link') }}</dt>
                    <dd><a :href="bug.fix_link" rel="noopener noreferrer">{{ bug.fix_link }}</a></dd>
                </div>
            </dl>
        </section>

        <h2 class="found-heading">{{ t('bug_page.found_in') }}</h2>
        <div v-if="bug.test_case_results.length === 0" class="panel" role="status">
            {{ t('bug_page.not_found_in_results') }}
        </div>
        <div v-else class="panel table" tabindex="0" role="region" :aria-label="t('bug_page.found_in')">
            <table>
                <thead>
                    <tr>
                        <th scope="col">{{ t('test_case.title') }}</th>
                        <th scope="col">{{ t('result_page.result') }}</th>
                        <th scope="col">{{ t('requirement_page.test_run') }}</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="found in bug.test_case_results" :key="found.id">
                        <td class="name">
                            <RouterLink
                                :to="{
                                    name: 'test-run-result',
                                    params: { id, runId: found.test_run.id, resultId: found.id },
                                }"
                                >{{ found.title }}</RouterLink
                            >
                        </td>
                        <td><ResultStatus :status="found.status" /></td>
                        <td class="name">
                            <RouterLink :to="{ name: 'test-run', params: { id, runId: found.test_run.id } }">{{
                                found.test_run.title
                            }}</RouterLink>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>
    </template>
</template>

<style scoped>
.product {
    margin: 0;
    overflow-wrap: anywhere;
}

h1 {
    overflow-wrap: anywhere;

    &:focus {
        outline: none;
    }
}

h1 + p {
    margin: 0.25rem 0 1.5rem;
}

h2 {
    margin: 1.5rem 0 0.5rem;
    font-size: 1.125rem;
}

.details,
.resolution {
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
        overflow-wrap: anywhere;
    }
}

.resolution {
    flex-direction: column;

    dd {
        font-weight: 400;
    }
}

.text {
    margin: 0;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.columns {
    display: grid;
    column-gap: 1rem;

    @media (min-width: 40rem) {
        grid-auto-columns: minmax(0, 1fr);
        grid-auto-flow: column;
    }
}

.actions {
    margin-top: 1rem;
}

section {
    margin-top: 2rem;

    h2 {
        margin-top: 0;
    }
}

.dates {
    margin: 0 0 1rem;
    padding: 0;
    list-style: none;

    &:empty {
        display: none;
    }
}

.help {
    margin: -0.5rem 0 1rem;
    font-size: 0.875rem;
}

.found-heading {
    margin-top: 2rem;
}
</style>
