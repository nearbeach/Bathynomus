<script setup lang="ts">
import { useI18n } from 'petite-vue-i18n';
import type { VersionSummary } from '@/composables/testCases';

defineProps<{ id: string; versions: VersionSummary[]; current: string }>();

const { t } = useI18n();
const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' });

function getDetails(version: VersionSummary): string {
    return t('test_case_page.by', {
        date: dateFormat.format(new Date(version.date_created)),
        name: version.created_by,
    });
}
</script>

<template>
    <section aria-labelledby="history-title">
        <h2 id="history-title">{{ t('test_case_page.history') }}</h2>
        <ol class="panel">
            <li v-for="version in versions" :key="version.id">
                <strong v-if="version.id === current">
                    {{ t('test_case_page.version', { version: version.version_number }) }}
                    ({{ t('test_case_page.current') }})
                </strong>
                <RouterLink v-else :to="{ name: 'test-case-version', params: { id, versionId: version.id } }">
                    {{ t('test_case_page.version', { version: version.version_number }) }}
                </RouterLink>
                <span class="muted">{{ getDetails(version) }}</span>
                <p v-if="version.change_note">{{ version.change_note }}</p>
            </li>
        </ol>
    </section>
</template>

<style scoped>
h2 {
    margin: 2rem 0 0.75rem;
    font-size: 1.25rem;
}

ol {
    margin: 0;
    padding: 0.5rem 1.5rem;
    list-style: none;
}

li {
    display: flex;
    flex-wrap: wrap;
    gap: 0 1rem;
    padding: 0.75rem 0;

    & + li {
        border-top: 1px solid var(--app-border);
    }
}

p {
    flex-basis: 100%;
    margin: 0;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}
</style>
