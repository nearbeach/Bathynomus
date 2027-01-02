<script setup lang="ts">
import { ref, useTemplateRef } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { maxLength, required, WlkButton, WlkSelect, WlkTextArea, WlkTextInput } from 'whelk-ui';
import type { FieldErrors } from '@/composables/api';
import { REQUIREMENT_STATUSES, type RequirementContent } from '@/composables/requirements';
import { PRIORITIES } from '@/composables/testCases';

const props = defineProps<{
    content: RequirementContent;
    errors: FieldErrors;
    isRunning: boolean;
    submitLabel: string;
    runningLabel: string;
    /** Show a cancel button, when the form replaces what it changes */
    canCancel?: boolean;
}>();
const emit = defineEmits<{ submit: [content: RequirementContent]; cancel: [] }>();

const { t } = useI18n();
const form = useTemplateRef('form');
const titleInput = useTemplateRef('title-input');
const titleRules = [required(), maxLength(255)];

// The form works on its own copy, so cancelling leaves everything as it was
const title = ref(props.content.title);
const description = ref(props.content.description);
const priority = ref(props.content.priority);
const status = ref(props.content.status);

const priorityOptions = PRIORITIES.map((value) => ({ value, label: t(`test_case.priority_${value}`) }));
const statusOptions = REQUIREMENT_STATUSES.map((value) => ({ value, label: t(`requirement.status_${value}`) }));

function submit() {
    titleInput.value?.checkValidation();
    if (title.value.trim() === '' || title.value.trim().length > 255) {
        form.value?.querySelector('input')?.focus();
        return;
    }

    emit('submit', {
        title: title.value,
        description: description.value,
        priority: Number(priority.value),
        status: Number(status.value),
    });
}
</script>

<template>
    <form ref="form" class="panel" novalidate @submit.prevent="submit">
        <WlkTextInput
            ref="title-input"
            v-model="title"
            :label="t('requirement.title')"
            :status="errors.title?.join(' ')"
            status-class="error"
            :validation-rules="titleRules"
        />
        <div class="columns">
            <WlkSelect v-model="status" :label="t('requirement.status')" :options="statusOptions" />
            <WlkSelect v-model="priority" :label="t('requirement.priority')" :options="priorityOptions" />
        </div>
        <WlkTextArea v-model="description" :label="t('requirement.description')" :rows="5" />
        <!-- E.g. the test cases that cover a new requirement -->
        <slot />
        <div role="alert">
            <slot name="message" />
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
.columns {
    display: grid;
    column-gap: 1rem;

    @media (min-width: 40rem) {
        grid-auto-columns: minmax(0, 1fr);
        grid-auto-flow: column;
    }
}
</style>
