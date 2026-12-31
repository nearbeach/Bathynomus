<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { maxLength, required, WlkButton, WlkSelect, WlkTextArea, WlkTextInput } from 'whelk-ui';
import type { FieldErrors } from '@/composables/api';
import { AUTOMATION_STATUSES, PRIORITIES, type FolderRow, type Step, type TestCaseContent } from '@/composables/testCases';

const props = defineProps<{
    content: TestCaseContent;
    folder: string;
    folders: FolderRow[];
    errors: FieldErrors;
    isRunning: boolean;
    submitLabel: string;
    runningLabel: string;
    /** Ask what was changed, for the version history */
    hasChangeNote?: boolean;
}>();
const emit = defineEmits<{ submit: [folder: string, content: TestCaseContent, changeNote: string] }>();

const { t } = useI18n();
const form = useTemplateRef('form');
const titleInput = useTemplateRef('title-input');
const titleRules = [required(), maxLength(255)];

// The form works on its own copy, so cancelling leaves everything as it was
let lastKey = 0;
const title = ref(props.content.title);
const preconditions = ref(props.content.preconditions);
const priority = ref(props.content.priority);
const automationStatus = ref(props.content.automation_status);
const steps = ref(props.content.steps.map((step) => ({ ...step, key: ++lastKey })));
const folder = ref(props.folder);
const changeNote = ref('');
const showStepErrors = ref(false);

const folderOptions = computed(() => props.folders.map((row) => ({ value: row.id, label: row.path })));
const priorityOptions = PRIORITIES.map((value) => ({ value, label: t(`test_case.priority_${value}`) }));
const automationOptions = AUTOMATION_STATUSES.map((value) => ({ value, label: t(`test_case.automation_${value}`) }));

function getFields(): NodeListOf<HTMLTextAreaElement> | undefined {
    return form.value?.querySelectorAll<HTMLTextAreaElement>('.step .action textarea');
}

async function addStep() {
    steps.value.push({ action: '', expected_result: '', key: ++lastKey });
    await nextTick();
    getFields()?.item(steps.value.length - 1)?.focus();
}

async function moveStep(index: number, offset: number) {
    const [step] = steps.value.splice(index, 1);
    if (step !== undefined) {
        steps.value.splice(index + offset, 0, step);
        // Moving an element takes the focus away from it
        await nextTick();
        getFields()?.item(index + offset)?.focus();
    }
}

async function removeStep(index: number) {
    steps.value.splice(index, 1);
    await nextTick();
    // The button that had the focus is gone
    (getFields()?.item(Math.min(index, steps.value.length - 1)) ?? form.value?.querySelector<HTMLElement>('.add'))?.focus();
}

/** A step that is completely empty is left out, so nobody has to remove the one a new test case starts with */
function isEmpty(step: Step): boolean {
    return step.action.trim() === '' && step.expected_result.trim() === '';
}

function isWrong(step: Step): boolean {
    return step.action.trim() === '' && !isEmpty(step);
}

async function submit() {
    titleInput.value?.checkValidation();
    const isTitleValid = title.value.trim() !== '' && title.value.trim().length <= 255;
    const wrongStep = steps.value.findIndex(isWrong);
    showStepErrors.value = wrongStep !== -1;
    if (!isTitleValid || wrongStep !== -1) {
        await nextTick();
        const field = isTitleValid ? getFields()?.item(wrongStep) : form.value?.querySelector('input');
        field?.focus();
        return;
    }

    emit(
        'submit',
        folder.value,
        {
            title: title.value,
            preconditions: preconditions.value,
            priority: priority.value,
            automation_status: automationStatus.value,
            steps: steps.value
                .filter((step) => !isEmpty(step))
                .map(({ action, expected_result }) => ({ action, expected_result })),
        },
        changeNote.value
    );
}
</script>

<template>
    <form ref="form" class="panel" novalidate @submit.prevent="submit">
        <WlkTextInput
            ref="title-input"
            v-model="title"
            :label="t('test_case.title')"
            :status="errors.title?.join(' ')"
            status-class="error"
            :validation-rules="titleRules"
        />
        <div class="columns">
            <WlkSelect
                v-model="folder"
                :label="t('test_case.folder')"
                :options="folderOptions"
                :status="errors.folder?.join(' ')"
                status-class="error"
            />
            <WlkSelect v-model="priority" :label="t('test_case.priority')" :options="priorityOptions" />
            <WlkSelect v-model="automationStatus" :label="t('test_case.automation')" :options="automationOptions" />
        </div>
        <WlkTextArea v-model="preconditions" :label="t('test_case.preconditions')" :rows="3" />

        <h2>{{ t('test_case.steps') }}</h2>
        <ol v-if="steps.length > 0">
            <li v-for="(step, index) in steps" :key="step.key" class="step">
                <div class="columns">
                    <WlkTextArea
                        v-model="step.action"
                        class="action"
                        :label="t('test_case.step_action', { number: index + 1 })"
                        :rows="3"
                        :status="showStepErrors && isWrong(step) ? t('test_case.step_needs_action') : ''"
                        status-class="error"
                    />
                    <WlkTextArea
                        v-model="step.expected_result"
                        :label="t('test_case.step_expected', { number: index + 1 })"
                        :rows="3"
                    />
                </div>
                <div class="actions">
                    <button
                        class="text-button"
                        type="button"
                        :disabled="index === 0"
                        @click="moveStep(index, -1)"
                    >
                        {{ t('test_case.move_up', { number: index + 1 }) }}
                    </button>
                    <button
                        class="text-button"
                        type="button"
                        :disabled="index === steps.length - 1"
                        @click="moveStep(index, 1)"
                    >
                        {{ t('test_case.move_down', { number: index + 1 }) }}
                    </button>
                    <button class="text-button danger" type="button" @click="removeStep(index)">
                        {{ t('test_case.remove_step', { number: index + 1 }) }}
                    </button>
                </div>
            </li>
        </ol>
        <WlkButton class="secondary add" type="button" @click="addStep">{{ t('test_case.add_step') }}</WlkButton>

        <div class="end">
            <WlkTextArea v-if="hasChangeNote" v-model="changeNote" :label="t('test_case.change_note')" :rows="2" />
            <div class="actions">
                <WlkButton class="primary" type="submit" :is-action-running="isRunning">
                    {{ submitLabel }}
                    <template #action-state>{{ runningLabel }}</template>
                </WlkButton>
                <slot />
            </div>
        </div>
    </form>
</template>

<style scoped>
h2 {
    margin: 0 0 1rem;
    font-size: 1.25rem;
}

ol {
    margin: 0;
    padding: 0;
    list-style: none;
}

.columns {
    display: grid;
    column-gap: 1rem;

    @media (min-width: 40rem) {
        grid-auto-columns: minmax(0, 1fr);
        grid-auto-flow: column;
    }
}

.step {
    margin-bottom: 1rem;
    padding: 1rem;
    border: 1px solid var(--app-border);
    border-radius: 0.5rem;
}

.end {
    margin-top: 1.5rem;
    padding-top: 1.5rem;
    border-top: 1px solid var(--app-border);
}
</style>
