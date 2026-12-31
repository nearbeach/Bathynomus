import { createI18n } from 'petite-vue-i18n';
import en from '@/locales/en.json';

const i18n = createI18n<[typeof en], 'en', false>({
    fallbackLocale: 'en',
    legacy: false,
    locale: 'en',
    messages: { en },
});

export default i18n;
