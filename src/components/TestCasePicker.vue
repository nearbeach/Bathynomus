<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { WlkButton, WlkSelect } from 'whelk-ui';
import { callApi, type Page } from '@/composables/api';
import { goToLogin } from '@/composables/navigation';
import type { Product } from '@/composables/products';
import { getTestCaseTree, type PickerFolder } from '@/composables/testRuns';

/**
 * Pick test cases from every product the user can read, starting with the product of the test run
 *
 * With onlyProduct the user can only pick from that product, e.g. for the test cases that cover a requirement.
 */
const props = defineProps<{ product: { id: string; title: string }; help?: string; onlyProduct?: boolean }>();
const selected = defineModel<string[]>({ required: true });

const { t } = useI18n();
const productId = ref<string | number>(props.product.id);
const otherProducts = ref<Product[]>([]);
const folders = ref<PickerFolder[]>([]);
const state = ref<'loading' | 'ready' | 'forbidden' | 'failed'>('loading');
const search = ref('');

const productOptions = computed(() =>
    [props.product, ...otherProducts.value].map(({ id, title }) => ({ value: id, label: title }))
);
const isSelected = computed(() => new Set(selected.value));

/** The folders with what matches the filter. Folders without a match in them, or in a folder inside them, are left out */
const rows = computed(() => {
    const text = search.value.trim().toLocaleLowerCase();
    const matches = folders.value.map((folder) => ({
        ...folder,
        testCases: folder.testCases.filter((testCase) => testCase.title.toLocaleLowerCase().includes(text)),
    }));

    return matches
        .map((folder, index) => {
            const end = matches.findIndex((other, otherIndex) => otherIndex > index && other.depth <= folder.depth);
            const inside = matches.slice(index, end === -1 ? undefined : end);
            return { ...folder, allIds: inside.flatMap((other) => other.testCases.map((testCase) => testCase.id)) };
        })
        .filter((folder) => folder.allIds.length > 0);
});

let lastRequest = 0;

async function load() {
    const request = ++lastRequest;
    state.value = 'loading';
    const answer = await getTestCaseTree(String(productId.value));
    if (request !== lastRequest) {
        return;
    }

    if (answer.status === 401) {
        goToLogin();
        return;
    }
    folders.value = answer.folders;
    state.value = answer.status === 200 ? 'ready' : answer.status === 403 ? 'forbidden' : 'failed';
}

async function loadProducts() {
    if (props.onlyProduct) {
        return;
    }
    // Without this list the user can still pick from the product itself
    const { data } = await callApi<Page<Product>>('product/?page_size=1000');
    otherProducts.value = (data?.results ?? []).filter((product) => product.id !== props.product.id);
}

function toggle(ids: string[], isOn: boolean) {
    const change = new Set(ids);
    const others = selected.value.filter((id) => !change.has(id));
    selected.value = isOn ? [...others, ...ids] : others;
}

const countSelected = (ids: string[]) => ids.filter((id) => isSelected.value.has(id)).length;
const isChecked = (event: Event) => (event.target as HTMLInputElement).checked;

onMounted(() => Promise.all([load(), loadProducts()]));
watch(productId, load);
</script>

<template>
    <fieldset>
        <legend>{{ t('picker.title') }}</legend>
        <p class="muted">{{ help ?? t('picker.help') }}</p>
        <WlkSelect
            v-if="otherProducts.length > 0"
            v-model="productId"
            :label="t('picker.product')"
            :options="productOptions"
        />
        <p v-if="state === 'loading'" class="muted">{{ t('picker.loading') }}</p>
        <p v-else-if="state === 'forbidden'">{{ t('picker.forbidden') }}</p>
        <div v-else-if="state === 'failed'" role="alert">
            <p class="message failed">{{ t('app.error') }}</p>
            <WlkButton class="secondary" type="button" @click="load">{{ t('app.try_again') }}</WlkButton>
        </div>
        <p v-else-if="rows.length === 0 && search === ''">{{ t('picker.empty') }}</p>
        <template v-else>
            <!-- Enter would send the form -->
            <input
                v-model="search"
                class="filter"
                type="search"
                :aria-label="t('picker.search')"
                :placeholder="t('picker.search')"
                @keydown.enter.prevent
            />
            <p v-if="rows.length === 0" role="status">{{ t('picker.no_results', { search }) }}</p>
            <ul v-else tabindex="0" :aria-label="t('picker.title')">
                <li v-for="row in rows" :key="row.id" :style="{ marginLeft: `${row.depth * 1.5}rem` }">
                    <label class="folder">
                        <input
                            type="checkbox"
                            :checked="countSelected(row.allIds) === row.allIds.length"
                            :indeterminate="
                                countSelected(row.allIds) > 0 && countSelected(row.allIds) < row.allIds.length
                            "
                            @change="toggle(row.allIds, isChecked($event))"
                        />
                        {{ row.folder_name }} ({{ row.allIds.length }})
                    </label>
                    <label v-for="testCase in row.testCases" :key="testCase.id" class="test-case">
                        <input
                            type="checkbox"
                            :checked="isSelected.has(testCase.id)"
                            @change="toggle([testCase.id], isChecked($event))"
                        />
                        {{ testCase.title }}
                    </label>
                </li>
            </ul>
        </template>
        <div class="actions">
            <strong role="status">{{ t('picker.selected', { count: selected.length }) }}</strong>
            <button v-if="selected.length > 0" class="text-button" type="button" @click="selected = []">
                {{ t('picker.clear') }}
            </button>
        </div>
    </fieldset>
</template>

<style scoped>
fieldset {
    min-width: 0;
    margin: 0 0 1.5rem;
    padding: 0;
    border: 0;
}

legend {
    padding: 0;
    font-size: 1.25rem;
    font-weight: 600;
}

legend + p {
    margin: 0 0 1rem;
}

.filter {
    box-sizing: border-box;
    width: 100%;
    padding: 0.5rem 0.75rem;
    border: 1px solid var(--app-muted);
    border-radius: 0.25rem;
    font: inherit;
}

ul {
    max-height: 24rem;
    margin: 0.75rem 0;
    padding: 0.5rem 0.75rem;
    overflow-y: auto;
    border: 1px solid var(--app-border);
    border-radius: 0.25rem;
    list-style: none;
}

label {
    display: flex;
    gap: 0.5rem;
    align-items: baseline;
    padding: 0.25rem 0;
    overflow-wrap: anywhere;

    &.folder {
        font-weight: 600;
    }

    &.test-case {
        margin-left: 1.5rem;
    }
}
</style>
