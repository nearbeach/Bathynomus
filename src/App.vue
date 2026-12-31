<script setup lang="ts">
import { nextTick, onMounted, ref, useTemplateRef, watch } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRoute } from 'vue-router';
import { WlkButton } from 'whelk-ui';
import AppHeader from '@/components/AppHeader.vue';
import { goToLogin } from '@/composables/navigation';
import { useSessionStore } from '@/stores/session';

const { t } = useI18n();
const route = useRoute();
const sessionStore = useSessionStore();
const main = useTemplateRef('main');
const hasFailed = ref(false);

async function loadSession() {
    hasFailed.value = false;
    const status = await sessionStore.load();
    if (status === 401) {
        goToLogin();
    } else if (status !== 200) {
        hasFailed.value = true;
    }
}

onMounted(loadSession);

// Nothing tells a screen reader that the page changed, so move the focus to the new content
watch(
    () => route.path,
    async (_, previous) => {
        if (previous !== '/') {
            await nextTick();
            main.value?.focus();
        }
    }
);
</script>

<template>
    <a class="skip-link" href="#main" @click.prevent="main?.focus()">{{ t('app.skip_to_main') }}</a>
    <AppHeader v-if="sessionStore.session" :session="sessionStore.session" />
    <main id="main" ref="main" tabindex="-1">
        <RouterView v-if="sessionStore.session" :key="route.path" />
        <div v-else-if="hasFailed" role="alert">
            <p class="message failed">{{ t('app.error') }}</p>
            <WlkButton class="primary" type="button" @click="loadSession">{{ t('app.try_again') }}</WlkButton>
        </div>
        <p v-else class="muted">{{ t('app.loading') }}</p>
    </main>
</template>

<style scoped>
main {
    box-sizing: border-box;
    max-width: var(--app-width);
    margin: 0 auto;
    padding: 1.5rem 1rem 3rem;

    &:focus {
        outline: none;
    }
}

.skip-link {
    position: absolute;
    z-index: 1;
    left: -100vw;
    padding: 0.5rem 1rem;
    background: white;

    &:focus {
        left: 1rem;
    }
}
</style>
