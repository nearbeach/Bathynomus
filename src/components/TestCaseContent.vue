<script setup lang="ts">
import { useI18n } from 'petite-vue-i18n';
import type { Version } from '@/composables/testCases';

defineProps<{ version: Version; folder?: string }>();

const { t } = useI18n();
</script>

<template>
    <div class="panel">
        <dl>
            <div v-if="folder">
                <dt>{{ t('test_case.folder') }}</dt>
                <dd>{{ folder }}</dd>
            </div>
            <div>
                <dt>{{ t('test_case.priority') }}</dt>
                <dd>{{ t(`test_case.priority_${version.priority}`) }}</dd>
            </div>
            <div>
                <dt>{{ t('test_case.automation') }}</dt>
                <dd>{{ t(`test_case.automation_${version.automation_status}`) }}</dd>
            </div>
        </dl>

        <h2>{{ t('test_case.preconditions') }}</h2>
        <p class="text">{{ version.preconditions || t('test_case.none') }}</p>

        <h2>{{ t('test_case.steps') }}</h2>
        <p v-if="version.steps.length === 0">{{ t('test_case.no_steps') }}</p>
        <ol v-else>
            <li v-for="(step, index) in version.steps" :key="index">
                <h3>{{ t('test_case.step', { number: index + 1 }) }}</h3>
                <p class="text">{{ step.action }}</p>
                <template v-if="step.expected_result">
                    <h4>{{ t('test_case.expected_result') }}</h4>
                    <p class="text">{{ step.expected_result }}</p>
                </template>
            </li>
        </ol>
    </div>
</template>

<style scoped>
dl {
    display: flex;
    flex-wrap: wrap;
    gap: 1rem 3rem;
    margin: 0 0 1.5rem;
}

dt {
    color: var(--app-muted);
}

dd {
    margin: 0;
    font-weight: 600;
    overflow-wrap: anywhere;
}

h2 {
    margin: 1.5rem 0 0.5rem;
    font-size: 1.25rem;
}

h3,
h4 {
    margin: 0;
    color: var(--app-muted);
    font-size: 1rem;
    font-weight: 400;
}

h4 {
    margin-top: 0.75rem;
}

ol {
    margin: 0;
    padding: 0;
    list-style: none;
}

li {
    padding: 1rem 0;
    border-top: 1px solid var(--app-border);
}

.text {
    margin: 0;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}
</style>
