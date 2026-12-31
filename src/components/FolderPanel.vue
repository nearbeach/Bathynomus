<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { useRouter } from 'vue-router';
import { maxLength, required, WlkButton, WlkSelect, WlkTextInput } from 'whelk-ui';
import { ADD_LEVEL, callApi, DELETE_LEVEL, EDIT_LEVEL, type FieldErrors } from '@/composables/api';
import { goToLogin } from '@/composables/navigation';
import { getPossibleParents, type Folder, type FolderRow } from '@/composables/testCases';

const props = defineProps<{
    productId: string;
    folders: FolderRow[];
    selected: string;
    userLevel: number;
    /** Load the folders again after a change. A function, as the panel has to wait for it before it moves on */
    reload: () => Promise<void>;
}>();

const { t } = useI18n();
const router = useRouter();
const form = useTemplateRef('form');
const nameInput = useTemplateRef('name-input');
const mode = ref<'closed' | 'new' | 'edit'>('closed');
const name = ref('');
const parent = ref('');
const message = ref('');
const errors = ref<FieldErrors>({});
const isRunning = ref(false);
const nameRules = [required(), maxLength(255)];

const current = computed(() => props.folders.find((folder) => folder.id === props.selected));
const parentOptions = computed(() => [
    { value: '', label: t('folders.top_level') },
    ...(mode.value === 'edit' ? getPossibleParents(props.folders, props.selected) : props.folders).map((folder) => ({
        value: folder.id,
        label: folder.path,
    })),
]);

watch(() => props.selected, close);

function close() {
    mode.value = 'closed';
    message.value = '';
}

async function open(newMode: 'new' | 'edit') {
    mode.value = newMode;
    message.value = '';
    errors.value = {};
    name.value = newMode === 'edit' ? (current.value?.folder_name ?? '') : '';
    parent.value = newMode === 'edit' ? (current.value?.parent_folder ?? '') : props.selected;
    await nextTick();
    form.value?.querySelector('input')?.focus();
}

function showError(status: number, data: unknown) {
    if (status === 401) {
        goToLogin();
    } else if (status === 400) {
        errors.value = data as FieldErrors;
        message.value = t('product_form.check_fields');
    } else if (status === 409) {
        message.value = t('folders.not_empty');
    } else {
        message.value = status === 403 ? t('folders.forbidden') : t('app.error');
    }
}

async function save() {
    nameInput.value?.checkValidation();
    if (name.value.trim() === '' || name.value.trim().length > 255) {
        return;
    }

    errors.value = {};
    message.value = '';
    isRunning.value = true;
    const body = { folder_name: name.value, parent_folder: parent.value || null };
    const { status, data } =
        mode.value === 'edit'
            ? await callApi<Folder>(`folder/${props.selected}/`, 'PATCH', body)
            : await callApi<Folder>('folder/', 'POST', { ...body, product: props.productId });
    isRunning.value = false;

    if ((status === 200 || status === 201) && data !== null) {
        close();
        await props.reload();
        await router.push({ query: { folder: data.id } });
    } else {
        showError(status, data);
    }
}

async function remove() {
    const folder = current.value;
    if (folder === undefined || !window.confirm(t('folders.confirm_delete', { name: folder.folder_name }))) {
        return;
    }

    message.value = '';
    const { status, data } = await callApi(`folder/${folder.id}/`, 'DELETE');
    if (status === 204) {
        await router.replace({ query: folder.parent_folder ? { folder: folder.parent_folder } : {} });
        await props.reload();
    } else {
        showError(status, data);
    }
}
</script>

<template>
    <section class="panel" aria-labelledby="folders-title">
        <h2 id="folders-title">{{ t('folders.title') }}</h2>
        <ul v-if="folders.length > 0">
            <li v-for="row in [undefined, ...folders]" :key="row?.id ?? ''">
                <RouterLink v-slot="{ href, navigate }" custom :to="{ query: row ? { folder: row.id } : {} }">
                    <a
                        :href="href"
                        :aria-current="selected === (row?.id ?? '') ? 'page' : undefined"
                        :aria-label="row?.path"
                        :style="{ paddingLeft: `${0.5 + (row?.depth ?? 0)}rem` }"
                        @click="navigate"
                        >{{ row?.folder_name ?? t('folders.all') }}</a
                    >
                </RouterLink>
            </li>
        </ul>

        <div role="alert">
            <p v-if="message" class="message failed">{{ message }}</p>
        </div>
        <form v-if="mode !== 'closed'" ref="form" novalidate @submit.prevent="save">
            <WlkTextInput
                ref="name-input"
                v-model="name"
                :label="t('folders.name')"
                :status="errors.folder_name?.join(' ')"
                status-class="error"
                :validation-rules="nameRules"
            />
            <WlkSelect
                v-model="parent"
                :label="t('folders.parent')"
                :options="parentOptions"
                :status="errors.parent_folder?.join(' ')"
                status-class="error"
            />
            <div class="actions">
                <WlkButton class="primary" type="submit" :is-action-running="isRunning">
                    {{ t('folders.save') }}
                    <template #action-state>{{ t('folders.saving') }}</template>
                </WlkButton>
                <button class="text-button" type="button" @click="close">{{ t('folders.cancel') }}</button>
            </div>
        </form>
        <div v-else class="actions">
            <button v-if="userLevel >= ADD_LEVEL" class="text-button" type="button" @click="open('new')">
                {{ t('folders.new') }}
            </button>
            <button v-if="current && userLevel >= EDIT_LEVEL" class="text-button" type="button" @click="open('edit')">
                {{ t('folders.edit') }}
            </button>
            <button v-if="current && userLevel >= DELETE_LEVEL" class="text-button danger" type="button" @click="remove">
                {{ t('folders.delete') }}
            </button>
        </div>
    </section>
</template>

<style scoped>
.panel {
    padding: 1rem;
}

h2 {
    margin: 0 0 0.5rem 0.5rem;
    font-size: 1.125rem;
}

ul {
    margin: 0 0 1rem;
    padding: 0;
    list-style: none;
}

li > a {
    display: block;
    padding: 0.375rem 0.5rem;
    border-radius: 0.25rem;
    color: var(--app-text);
    text-decoration: none;
    overflow-wrap: anywhere;

    &:hover {
        background: var(--app-page);
    }

    &[aria-current] {
        background: var(--app-border);
        font-weight: 600;
    }
}
</style>
