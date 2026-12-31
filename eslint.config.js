import { defineConfigWithVueTs, vueTsConfigs } from '@vue/eslint-config-typescript';
import pluginVue from 'eslint-plugin-vue';
import { globalIgnores } from 'eslint/config';

export default defineConfigWithVueTs(
    globalIgnores(['venv/**', 'Bathynomus/**', 'docs/**', 'dist/**']),
    pluginVue.configs['flat/essential'],
    vueTsConfigs.recommended
);
