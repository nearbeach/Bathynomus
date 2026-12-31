import 'vite/modulepreload-polyfill';
import 'whelk-ui/dist/whelk-ui.css';
import '@/styles/style.css';
import { createPinia } from 'pinia';
import { createApp } from 'vue';
import App from '@/App.vue';
import i18n from '@/i18n';
import router from '@/router/router';

createApp(App).use(createPinia()).use(i18n).use(router).mount('#app');
