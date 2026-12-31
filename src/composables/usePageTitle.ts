import { toValue, watchEffect, type MaybeRefOrGetter } from 'vue';

/** Set the title of the browser tab */
export function usePageTitle(title: MaybeRefOrGetter<string>): void {
    watchEffect(() => {
        document.title = `${toValue(title)} | Bathynomus`;
    });
}
