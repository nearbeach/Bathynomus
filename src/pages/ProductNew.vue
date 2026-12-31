<script setup lang="ts">
import { computed, ref } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRouter } from 'vue-router';
import { WlkMultiSelect } from 'whelk-ui';
import ProductForm from '@/components/ProductForm.vue';
import { callApi, type FieldErrors } from '@/composables/api';
import { goToLogin } from '@/composables/navigation';
import type { Product } from '@/composables/products';
import { usePageTitle } from '@/composables/usePageTitle';
import { useSessionStore, type GroupOption } from '@/stores/session';

const { t } = useI18n();
const router = useRouter();
const sessionStore = useSessionStore();
usePageTitle(() => t('product_new.title'));

const groups = computed(() => sessionStore.session?.product_creation_groups ?? []);
const title = ref('');
const description = ref('');
// With one group there is nothing to choose
const selectedGroups = ref<GroupOption[]>(groups.value.length === 1 ? [...groups.value] : []);
const errors = ref<FieldErrors>({});
const message = ref('');
const isRunning = ref(false);

async function create() {
    errors.value = {};
    message.value = '';
    isRunning.value = true;
    const { status, data } = await callApi<Product | FieldErrors>('product/', 'POST', {
        title: title.value,
        description: description.value,
        group_list: selectedGroups.value.map((group) => group.id),
    });
    isRunning.value = false;

    if (status === 201) {
        await router.push({ name: 'product', params: { id: (data as Product).id } });
    } else if (status === 400) {
        errors.value = data as FieldErrors;
        message.value = t('product_form.check_fields');
    } else if (status === 401) {
        goToLogin();
    } else {
        message.value = status === 403 ? t('product_new.forbidden') : t('app.error');
    }
}
</script>

<template>
    <h1>{{ t('product_new.title') }}</h1>
    <div role="alert">
        <p v-if="message" class="message failed">{{ message }}</p>
    </div>
    <p v-if="groups.length === 0">{{ t('product_new.forbidden') }}</p>
    <ProductForm
        v-else
        v-model:title="title"
        v-model:description="description"
        :errors="errors"
        :is-running="isRunning"
        :submit-label="t('product_new.submit')"
        :running-label="t('product_new.submitting')"
        @submit="create"
    >
        <WlkMultiSelect
            v-model:results-model="selectedGroups"
            :label="t('product_form.groups')"
            :options="groups"
            options-label="name"
            options-value="id"
            :status="errors.group_list?.join(' ')"
            status-class="error"
        />
    </ProductForm>
</template>

<style scoped>
h1 {
    margin-bottom: 1.5rem;
}
</style>
