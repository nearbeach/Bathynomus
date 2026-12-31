<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { WlkButton } from 'whelk-ui';
import ProductForm from '@/components/ProductForm.vue';
import ProductNav from '@/components/ProductNav.vue';
import { callApi, EDIT_LEVEL, type FieldErrors } from '@/composables/api';
import { goToLogin } from '@/composables/navigation';
import { getProduct, type ProductDetails } from '@/composables/products';
import { usePageTitle } from '@/composables/usePageTitle';
import NotFound from '@/pages/NotFound.vue';

const props = defineProps<{ id: string }>();

const { t } = useI18n();
const product = ref<ProductDetails | null>(null);
const title = ref('');
const description = ref('');
const errors = ref<FieldErrors>({});
const message = ref('');
const isSaved = ref(false);
const isRunning = ref(false);
const state = ref<'loading' | 'ready' | 'missing' | 'failed'>('loading');
const canEdit = computed(() => (product.value?.user_level ?? 0) >= EDIT_LEVEL);
usePageTitle(() => product.value?.title ?? (state.value === 'missing' ? t('not_found.title') : t('app.products')));

function show(data: ProductDetails) {
    product.value = data;
    title.value = data.title;
    description.value = data.description;
}

async function load() {
    state.value = 'loading';
    const { status, data } = await getProduct(props.id);
    if (status === 200 && data !== null) {
        show(data);
        state.value = 'ready';
    } else if (status === 401) {
        goToLogin();
    } else {
        // The page does not say if a product exists that the user has no access to
        state.value = status === 403 || status === 404 ? 'missing' : 'failed';
    }
}

async function save() {
    errors.value = {};
    message.value = '';
    isSaved.value = false;
    isRunning.value = true;
    const { status, data } = await callApi<ProductDetails | FieldErrors>(
        `product/${encodeURIComponent(props.id)}/`,
        'PATCH',
        { title: title.value, description: description.value }
    );
    isRunning.value = false;

    if (status === 200) {
        show(data as ProductDetails);
        isSaved.value = true;
    } else if (status === 400) {
        errors.value = data as FieldErrors;
        message.value = t('product_form.check_fields');
    } else if (status === 401) {
        goToLogin();
    } else if (status === 404) {
        state.value = 'missing';
    } else {
        message.value = status === 403 ? t('product_page.forbidden') : t('app.error');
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
    <p v-else-if="product === null" class="muted">{{ t('app.loading') }}</p>
    <template v-else>
        <ProductNav :id="product.id" />
        <h1>{{ product.title }}</h1>
        <div role="alert">
            <p v-if="message" class="message failed">{{ message }}</p>
        </div>
        <div role="status">
            <p v-if="isSaved" class="message done">{{ t('product_page.saved') }}</p>
        </div>
        <ProductForm
            v-if="canEdit"
            v-model:title="title"
            v-model:description="description"
            :errors="errors"
            :is-running="isRunning"
            :submit-label="t('product_page.submit')"
            :running-label="t('product_page.submitting')"
            @submit="save"
        />
        <p v-else class="panel description">{{ product.description || t('product_page.no_description') }}</p>
    </template>
</template>

<style scoped>
h1 {
    margin-bottom: 1.5rem;
}

.description {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}
</style>
