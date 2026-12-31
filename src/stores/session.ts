import { defineStore } from 'pinia';
import { ref } from 'vue';
import { callApi } from '@/composables/api';
import { goTo } from '@/composables/navigation';

export interface GroupOption {
    id: number;
    name: string;
    [key: string]: unknown;
}

export interface Session {
    username: string;
    name: string;
    admin_url: string | null;
    product_creation_groups: GroupOption[];
}

export const useSessionStore = defineStore('session', () => {
    const session = ref<Session | null>(null);

    /** Load who is logged in, and return the status of the api */
    async function load(): Promise<number> {
        const { status, data } = await callApi<Session>('session/');
        if (status === 200) {
            session.value = data;
        }
        return status;
    }

    /** Log out, and return false if that did not work */
    async function logOut(): Promise<boolean> {
        const { status } = await callApi('session/', 'DELETE');
        // 401 - the session had already ended
        if (status !== 204 && status !== 401) {
            return false;
        }

        goTo('/login/');
        return true;
    }

    return { session, load, logOut };
});
