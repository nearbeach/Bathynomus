<script setup lang="ts">
import { nextTick, onMounted, ref, useTemplateRef } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { required, WlkButton, WlkPasswordInput, WlkTextInput } from 'whelk-ui';
import { callApi } from '@/composables/api';
import { getSafeNextUrl, goTo } from '@/composables/navigation';

const { t } = useI18n();
const form = useTemplateRef('form');
const usernameInput = useTemplateRef('username-input');
const passwordInput = useTemplateRef('password-input');
const username = ref('');
const password = ref('');
const error = ref('');
const isRunning = ref(false);
const rules = [required()];

onMounted(() => form.value?.querySelector('input')?.focus());

async function logIn() {
    error.value = '';
    usernameInput.value?.checkValidation();
    passwordInput.value?.checkValidation();
    if (username.value.trim() === '' || password.value === '') {
        await nextTick();
        form.value?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();
        return;
    }

    isRunning.value = true;
    const { status } = await callApi('session/', 'POST', { username: username.value, password: password.value });
    if (status === 204) {
        // Leave the button as it is while the next page loads
        goTo(getSafeNextUrl(new URLSearchParams(window.location.search).get('next')));
        return;
    }

    isRunning.value = false;
    if (status === 401 || status === 400) {
        error.value = t('login.wrong_details');
    } else if (status === 429) {
        error.value = t('login.too_many_attempts');
    } else {
        error.value = t('app.error');
    }
}
</script>

<template>
    <main>
        <form ref="form" class="panel" novalidate @submit.prevent="logIn">
            <h1>{{ t('login.title') }}</h1>
            <div role="alert">
                <p v-if="error" class="message failed">{{ error }}</p>
            </div>
            <WlkTextInput
                ref="username-input"
                v-model="username"
                :label="t('login.username')"
                :validation-rules="rules"
            />
            <WlkPasswordInput
                ref="password-input"
                v-model="password"
                :label="t('login.password')"
                :validation-rules="rules"
            />
            <WlkButton class="primary" type="submit" :is-action-running="isRunning">
                {{ t('login.submit') }}
                <template #action-state>{{ t('login.submitting') }}</template>
            </WlkButton>
        </form>
    </main>
</template>

<style scoped>
main {
    display: grid;
    box-sizing: border-box;
    min-height: 100dvh;
    padding: 1rem;
    place-items: center;
    background: var(--app-deep);
}

form {
    box-sizing: border-box;
    width: min(26rem, 100%);
}

h1 {
    margin-bottom: 1.5rem;
}
</style>
