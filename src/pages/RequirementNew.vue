<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRouter } from 'vue-router';
import { WlkButton } from 'whelk-ui';
import ProductNav from '@/components/ProductNav.vue';
import RequirementForm from '@/components/RequirementForm.vue';
import TestCasePicker from '@/components/TestCasePicker.vue';
import { ADD_LEVEL, callApi, type FieldErrors } from '@/composables/api';
import { goToLogin } from '@/composables/navigation';
import {
    getRequirementsUrl,
    type Requirement,
    type RequirementContent,
    type RequirementList,
} from '@/composables/requirements';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string }>();

const { t } = useI18n();
const router = useRouter();
usePageTitle(() => t('requirement_new.title'));

const EMPTY: RequirementContent = { title: '', description: '', priority: 2, status: 0 };
// The list says which product this is, and what the user can do
const list = ref<RequirementList | null>(null);
const state = ref<'loading' | 'ready' | 'missing' | 'failed'>('loading');
const testCases = ref<string[]>([]);
const errors = ref<FieldErrors>({});
const message = ref('');
const isRunning = ref(false);

async function load() {
    state.value = 'loading';
    const { status, data } = await callApi<RequirementList>(`${getRequirementsUrl(props.id)}?page_size=1`);
    if (status === 200) {
        list.value = data;
        state.value = 'ready';
    } else if (status === 401) {
        goToLogin();
    } else {
        state.value = status === 403 || status === 404 ? 'missing' : 'failed';
    }
}

async function create(content: RequirementContent) {
    errors.value = {};
    message.value = '';
    isRunning.value = true;
    const { status, data } = await callApi<Requirement | FieldErrors>(getRequirementsUrl(props.id), 'POST', {
        ...content,
        test_cases: testCases.value,
    });
    isRunning.value = false;

    if (status === 201) {
        await router.push({ name: 'requirement', params: { id: props.id, requirementId: (data as Requirement).id } });
    } else if (status === 400) {
        errors.value = data as FieldErrors;
        message.value = t('test_cases' in errors.value ? 'requirement_page.gone' : 'product_form.check_fields');
    } else if (status === 401) {
        goToLogin();
    } else {
        message.value = status === 403 ? t('requirement_new.forbidden') : t('app.error');
    }
}

onMounted(load);
</script>

<template>
    <NotFound v-if="state === 'missing'" />
    <div v-else-if="state === 'failed'" role="alert">
        <p class="message failed">{{ t('app.error') }}</p>
        <WlkButton class="primary" type="button" @click="load">{{ t('app.try_again') }}</WlkButton>
    </div>
    <p v-else-if="list === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="id" />
        <h1>{{ t('requirement_new.title') }}</h1>
        <p v-if="list.user_level < ADD_LEVEL">{{ t('requirement_new.forbidden') }}</p>
        <RequirementForm
            v-else
            :content="EMPTY"
            :errors="errors"
            :is-running="isRunning"
            :submit-label="t('requirement_new.submit')"
            :running-label="t('requirement_new.submitting')"
            @submit="create"
        >
            <TestCasePicker
                v-model="testCases"
                :product="list.product"
                :help="t('requirement_page.coverage_help')"
                only-product
            />
            <template #message>
                <p v-if="message" class="message failed">{{ message }}</p>
            </template>
        </RequirementForm>
    </template>
</template>

<style scoped>
h1 {
    margin-bottom: 1.5rem;
}
</style>
