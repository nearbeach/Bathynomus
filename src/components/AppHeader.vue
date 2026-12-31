<script setup lang="ts">
import { ref } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useSessionStore, type Session } from '@/stores/session';

defineProps<{ session: Session }>();

const { t } = useI18n();
const sessionStore = useSessionStore();
const hasFailed = ref(false);

async function logOut() {
    hasFailed.value = !(await sessionStore.logOut());
}
</script>

<template>
    <header>
        <div class="bar">
            <RouterLink class="brand" to="/product">Bathynomus</RouterLink>
            <nav :aria-label="t('app.navigation')">
                <RouterLink to="/product">{{ t('app.products') }}</RouterLink>
                <a v-if="session.admin_url" :href="session.admin_url">{{ t('app.administration') }}</a>
            </nav>
            <span class="user">{{ session.name }}</span>
            <RouterLink to="/account">{{ t('app.account') }}</RouterLink>
            <button type="button" @click="logOut">{{ t('app.log_out') }}</button>
        </div>
        <p v-if="hasFailed" class="failed" role="alert">{{ t('app.error') }}</p>
    </header>
</template>

<style scoped>
header {
    background: var(--app-deep);
    color: white;
}

.bar {
    display: flex;
    box-sizing: border-box;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.25rem 1rem;
    max-width: var(--app-width);
    margin: 0 auto;
    padding: 0.5rem 1rem;
}

nav {
    display: flex;
    flex: 1;
    gap: 0.25rem;

    /* A row of its own on a phone, below the name of the app and the links about the user */
    @media (max-width: 40rem) {
        order: 1;
        flex-basis: 100%;
    }
}

a,
button {
    padding: 0.5rem 0.75rem;
    border: 0;
    border-radius: 0.25rem;
    background: none;
    color: white;
    font: inherit;
    text-decoration: none;
    cursor: pointer;

    &:hover,
    &.router-link-active:not(.brand) {
        background: var(--app-deep-hover);
    }
}

.brand {
    margin-right: auto;
    padding-left: 0;
    font-size: 1.125rem;
    font-weight: 700;

    &:hover {
        background: none;
    }
}

.user {
    overflow-wrap: anywhere;

    /* Leave the room on a phone for the links */
    @media (max-width: 40rem) {
        display: none;
    }
}

button {
    margin-right: -0.75rem;
}

.failed {
    margin: 0;
    padding: 0.5rem 1rem;
    background: var(--app-danger);
    text-align: center;
}
</style>
