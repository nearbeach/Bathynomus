<script setup lang="ts">
import { nextTick, useTemplateRef } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { maxLength, required, WlkButton, WlkTextArea, WlkTextInput } from 'whelk-ui';
import type { FieldErrors } from '@/composables/api';

defineProps<{
    errors: FieldErrors;
    isRunning: boolean;
    submitLabel: string;
    runningLabel: string;
}>();
const emit = defineEmits<{ submit: [] }>();
const title = defineModel<string>('title', { required: true });
const description = defineModel<string>('description', { required: true });

const { t } = useI18n();
const form = useTemplateRef('form');
const titleInput = useTemplateRef('title-input');
const titleRules = [required(), maxLength(255)];

async function submit() {
    titleInput.value?.checkValidation();
    const value = title.value.trim();
    if (value === '' || value.length > 255) {
        await nextTick();
        form.value?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();
        return;
    }

    emit('submit');
}
</script>

<template>
    <form ref="form" class="panel" novalidate @submit.prevent="submit">
        <WlkTextInput
            ref="title-input"
            v-model="title"
            :label="t('product_form.title')"
            :status="errors.title?.join(' ')"
            status-class="error"
            :validation-rules="titleRules"
        />
        <WlkTextArea
            v-model="description"
            :label="t('product_form.description')"
            :rows="6"
            :status="errors.description?.join(' ')"
            status-class="error"
        />
        <slot />
        <WlkButton class="primary" type="submit" :is-action-running="isRunning">
            {{ submitLabel }}
            <template #action-state>{{ runningLabel }}</template>
        </WlkButton>
    </form>
</template>
