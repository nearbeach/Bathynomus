import 'vite/modulepreload-polyfill';
import 'whelk-ui/dist/whelk-ui.css';
import '@/styles/style.css';
import { createApp } from 'vue';
import i18n from '@/i18n';
import LoginPage from '@/pages/LoginPage.vue';

createApp(LoginPage).use(i18n).mount('#login-app');
