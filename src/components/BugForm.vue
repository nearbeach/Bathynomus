<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { WlkButton, WlkSelect, WlkTextArea, WlkTextInput } from 'whelk-ui';
import type { FieldErrors } from '@/composables/api';
import {
    BUG_TYPES,
    EMPTY_BUG,
    ENVIRONMENTS,
    REPRODUCIBILITIES,
    SEVERITIES,
    type Assignee,
    type BugContent,
} from '@/composables/bugs';
import { PRIORITIES } from '@/composables/testCases';

const props = defineProps<{
    content: BugContent;
    assignees: Assignee[];
    errors: FieldErrors;
    isRunning: boolean;
    submitLabel: string;
    runningLabel: string;
    /** Show a cancel button, when the form replaces what it changes */
    canCancel?: boolean;
}>();
const emit = defineEmits<{ submit: [content: BugContent]; cancel: [] }>();

const { t } = useI18n();
const form = useTemplateRef('form');

// What a report needs. The rest is filled in later, while the bug is triaged
const REQUIRED = ['title', 'steps_to_reproduce', 'expected_result', 'actual_result', 'environment'] as const;

// The form works on its own copy, so cancelling leaves everything as it was. Only the fields of the form are taken,
// so saving never sends the status, which somebody else could have changed meanwhile
const bug = ref<BugContent>({ ...EMPTY_BUG });
for (const key of Object.keys(EMPTY_BUG) as (keyof BugContent)[]) {
    (bug.value as Record<keyof BugContent, unknown>)[key] = props.content[key];
}
const missing = ref<string[]>([]);

const options = (values: number[], key: string) => values.map((value) => ({ value, label: t(`${key}_${value}`) }));
const environmentOptions = [{ value: '', label: t('bug_form.choose') }, ...options(ENVIRONMENTS, 'bug.environment')];
const assigneeOptions = computed(() => [
    { value: '', label: t('bug.nobody') },
    ...props.assignees.map((assignee) => ({ value: assignee.id, label: assignee.name })),
]);
const assignedTo = computed({
    get: () => bug.value.assigned_to ?? '',
    set: (value: number | string) => (bug.value.assigned_to = value === '' ? null : Number(value)),
});

/** The message for a field: what is missing here, or what the server said */
function getStatus(field: string): string {
    if (missing.value.includes(field)) {
        return t('bug_form.required');
    }
    if (field === 'title' && bug.value.title.trim().length > 255) {
        return t('bug_form.too_long');
    }
    return props.errors[field]?.join(' ') ?? '';
}

async function submit() {
    missing.value = REQUIRED.filter((field) => String(bug.value[field]).trim() === '');
    if (missing.value.length > 0 || bug.value.title.trim().length > 255) {
        await nextTick();
        const field = form.value?.querySelector(`[data-field="${missing.value[0] ?? 'title'}"]`);
        field?.querySelector<HTMLElement>('input, textarea, select')?.focus();
        return;
    }

    emit('submit', {
        ...bug.value,
        environment: Number(bug.value.environment),
        reproducibility: Number(bug.value.reproducibility),
        bug_type: Number(bug.value.bug_type),
        severity: Number(bug.value.severity),
        priority: Number(bug.value.priority),
        workaround: bug.value.has_workaround ? bug.value.workaround : '',
    });
}
</script>

<template>
    <form ref="form" class="panel" novalidate @submit.prevent="submit">
        <fieldset>
            <legend>{{ t('bug_form.what_happened') }}</legend>
            <WlkTextInput
                v-model="bug.title"
                :label="t('bug.title')"
                :status="getStatus('title')"
                status-class="error"
                data-field="title"
            />
            <p class="muted help">{{ t('bug_form.title_help') }}</p>
            <WlkTextArea
                v-model="bug.steps_to_reproduce"
                :label="t('bug.steps_to_reproduce')"
                :rows="5"
                :status="getStatus('steps_to_reproduce')"
                status-class="error"
                data-field="steps_to_reproduce"
            />
            <div class="columns">
                <WlkTextArea
                    v-model="bug.expected_result"
                    :label="t('bug.expected_result')"
                    :rows="3"
                    :status="getStatus('expected_result')"
                    status-class="error"
                    data-field="expected_result"
                />
                <WlkTextArea
                    v-model="bug.actual_result"
                    :label="t('bug.actual_result')"
                    :rows="3"
                    :status="getStatus('actual_result')"
                    status-class="error"
                    data-field="actual_result"
                />
            </div>
            <WlkSelect
                v-model="bug.reproducibility"
                :label="t('bug.reproducibility')"
                :options="options(REPRODUCIBILITIES, 'bug.reproducibility')"
            />
            <WlkTextArea v-model="bug.description" :label="t('bug.description')" :rows="3" />
        </fieldset>

        <fieldset>
            <legend>{{ t('bug_form.where') }}</legend>
            <div class="columns">
                <WlkSelect
                    v-model="bug.environment"
                    :label="t('bug.environment')"
                    :options="environmentOptions"
                    :status="getStatus('environment')"
                    status-class="error"
                    data-field="environment"
                />
                <WlkTextInput
                    v-model="bug.build_version"
                    :label="t('bug.build_version')"
                    :status="getStatus('build_version')"
                    status-class="error"
                />
            </div>
            <WlkTextInput
                v-model="bug.platform"
                :label="t('bug.platform')"
                :placeholder-text="t('bug_form.platform_example')"
                :status="getStatus('platform')"
                status-class="error"
            />
        </fieldset>

        <fieldset>
            <legend>{{ t('bug_form.triage') }}</legend>
            <p class="muted help">{{ t('bug_form.triage_help') }}</p>
            <div class="columns">
                <WlkSelect v-model="bug.severity" :label="t('bug.severity')" :options="options(SEVERITIES, 'bug.severity')" />
                <WlkSelect
                    v-model="bug.priority"
                    :label="t('bug.priority')"
                    :options="options(PRIORITIES, 'test_case.priority')"
                />
                <WlkSelect v-model="bug.bug_type" :label="t('bug.bug_type')" :options="options(BUG_TYPES, 'bug.bug_type')" />
            </div>
            <div class="columns">
                <WlkSelect
                    v-model="assignedTo"
                    :label="t('bug.assigned_to')"
                    :options="assigneeOptions"
                    :status="getStatus('assigned_to')"
                    status-class="error"
                />
                <WlkTextInput
                    v-model="bug.target_release"
                    :label="t('bug.target_release')"
                    :status="getStatus('target_release')"
                    status-class="error"
                />
            </div>
            <label class="check">
                <input v-model="bug.has_workaround" type="checkbox" />
                {{ t('bug.has_workaround') }}
            </label>
            <WlkTextArea v-if="bug.has_workaround" v-model="bug.workaround" :label="t('bug.workaround')" :rows="2" />
        </fieldset>

        <!-- E.g. the result where a new bug was found -->
        <slot />
        <div role="alert">
            <p v-if="missing.length > 0" class="message failed">{{ t('product_form.check_fields') }}</p>
            <slot v-else name="message" />
        </div>
        <div class="actions">
            <WlkButton class="primary" type="submit" :is-action-running="isRunning">
                {{ submitLabel }}
                <template #action-state>{{ runningLabel }}</template>
            </WlkButton>
            <button v-if="canCancel" class="text-button" type="button" @click="emit('cancel')">
                {{ t('requirement_page.cancel') }}
            </button>
        </div>
    </form>
</template>

<style scoped>
fieldset {
    min-width: 0;
    margin: 0 0 1.5rem;
    padding: 0;
    border: 0;
}

legend {
    margin-bottom: 0.75rem;
    padding: 0;
    font-size: 1.125rem;
    font-weight: 600;
}

.help {
    margin: -0.5rem 0 1rem;
    font-size: 0.875rem;
}

legend + .help {
    margin-top: 0;
}

.columns {
    display: grid;
    column-gap: 1rem;

    @media (min-width: 40rem) {
        grid-auto-columns: minmax(0, 1fr);
        grid-auto-flow: column;
    }
}

.check {
    display: flex;
    gap: 0.5rem;
    align-items: center;
    margin-bottom: 1rem;
    cursor: pointer;
}
</style>
