<script setup lang="ts">
import { nextTick, onMounted, ref, useTemplateRef } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { required, WlkButton, WlkPasswordInput, type ValidationRuleInterface } from 'whelk-ui';
import { callApi, type FieldErrors } from '@/composables/api';
import { goToLogin } from '@/composables/navigation';
import { usePageTitle } from '@/composables/usePageTitle';
import { useSessionStore } from '@/stores/session';

const { t } = useI18n();
const sessionStore = useSessionStore();
usePageTitle(() => t('account.title'));

const form = useTemplateRef('form');
const currentInput = useTemplateRef('current-input');
const newInput = useTemplateRef('new-input');
const repeatInput = useTemplateRef('repeat-input');
const currentPassword = ref('');
const newPassword = ref('');
const repeatPassword = ref('');
/** What the server refused, and why. As a rule, so Whelk UI marks the field as invalid until it is changed */
const refused = ref<Record<string, { value: string; reason: string }>>({});
const message = ref('');
const isSaved = ref(false);
const isRunning = ref(false);

const getRefusedRule =
    (field: string): ValidationRuleInterface =>
    (value: unknown) =>
        refused.value[field]?.value === value ? refused.value[field]!.reason : true;
const currentRules = [required(), getRefusedRule('current_password')];
const newRules = [required(), getRefusedRule('new_password')];
const repeatRules = [
    required(),
    (value: unknown) => value === newPassword.value || t('account.not_the_same'),
];

// Tells a password manager what to fill in and what to save. Whelk UI has no property for it
onMounted(() => {
    form.value?.querySelectorAll('input').forEach((input, index) => {
        input.autocomplete = index === 0 ? 'current-password' : 'new-password';
    });
});

/** Check every field, and go to the first one with a mistake. Returns false if there is one */
async function check(): Promise<boolean> {
    [currentInput, newInput, repeatInput].forEach((input) => input.value?.checkValidation());
    await nextTick();
    const invalid = form.value?.querySelector<HTMLElement>('[aria-invalid="true"]');
    invalid?.focus();
    return !invalid;
}

async function save() {
    refused.value = {};
    message.value = '';
    isSaved.value = false;
    if (!(await check())) {
        return;
    }

    const body: Record<string, string> = {
        current_password: currentPassword.value,
        new_password: newPassword.value,
    };
    isRunning.value = true;
    const { status, data } = await callApi<FieldErrors>('session/password/', 'POST', body);
    isRunning.value = false;

    if (status === 204) {
        currentPassword.value = newPassword.value = repeatPassword.value = '';
        isSaved.value = true;
    } else if (status === 400) {
        refused.value = Object.fromEntries(
            Object.entries(data ?? {}).map(([field, reasons]) => [
                field,
                { value: body[field] ?? '', reason: reasons.join(' ') },
            ])
        );
        await check();
    } else if (status === 401) {
        goToLogin();
    } else {
        message.value = status === 429 ? t('login.too_many_attempts') : t('app.error');
    }
}
</script>

<template>
    <h1>{{ t('account.title') }}</h1>
    <p class="muted">{{ t('account.logged_in_as', { username: sessionStore.session?.username ?? '' }) }}</p>
    <form ref="form" class="panel" novalidate @submit.prevent="save">
        <h2>{{ t('account.change_password') }}</h2>
        <div role="alert">
            <p v-if="message" class="message failed">{{ message }}</p>
        </div>
        <div role="status">
            <p v-if="isSaved" class="message done">{{ t('account.saved') }}</p>
        </div>
        <WlkPasswordInput
            ref="current-input"
            v-model="currentPassword"
            :label="t('account.current_password')"
            :validation-rules="currentRules"
        />
        <WlkPasswordInput
            ref="new-input"
            v-model="newPassword"
            :label="t('account.new_password')"
            :validation-rules="newRules"
        />
        <WlkPasswordInput
            ref="repeat-input"
            v-model="repeatPassword"
            :label="t('account.repeat_password')"
            :validation-rules="repeatRules"
        />
        <WlkButton class="primary" type="submit" :is-action-running="isRunning">
            {{ t('account.submit') }}
            <template #action-state>{{ t('account.submitting') }}</template>
        </WlkButton>
    </form>

    <section class="panel" aria-labelledby="api-title">
        <h2 id="api-title">{{ t('account.api_title') }}</h2>
        <p>{{ t('account.api_help') }}</p>
        <!-- A page of the server, not of this application, so a normal link -->
        <a href="/api/v1/docs/">{{ t('account.api_link') }}</a>
    </section>
</template>

<style scoped>
h1 + p {
    margin: 0.25rem 0 1.5rem;
    overflow-wrap: anywhere;
}

h2 {
    margin: 0 0 1rem;
    font-size: 1.25rem;
}

form {
    max-width: 26rem;
}

section {
    max-width: 26rem;
    margin-top: 1.5rem;

    p {
        margin: 0 0 0.75rem;
    }
}
</style>
