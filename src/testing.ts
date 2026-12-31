import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import { vi } from 'vitest';
import type { Component } from 'vue';
import { createMemoryHistory, createRouter } from 'vue-router';
import i18n from '@/i18n';
import { routes } from '@/router/router';
import { useSessionStore, type GroupOption } from '@/stores/session';

/** Make the api answer with these responses, in order. The last one is used for any further calls. */
export function mockApi(...answers: { status: number; data?: unknown }[]) {
    const mock = vi.spyOn(globalThis, 'fetch');
    const toResponse = ({ status, data }: { status: number; data?: unknown }) =>
        data === undefined ? new Response(null, { status }) : Response.json(data, { status });
    mock.mockImplementation(() => Promise.resolve(toResponse(answers[answers.length - 1]!)));
    answers.slice(0, -1).forEach((answer) => mock.mockResolvedValueOnce(toResponse(answer)));
    return mock;
}

/** Mount a page at a url, for a user who can create products for the groups. Only administrators have an adminUrl */
export async function mountPage(
    page: Component,
    url: string,
    groups: GroupOption[] = [],
    adminUrl: string | null = null
) {
    const pinia = createPinia();
    setActivePinia(pinia);
    useSessionStore().session = {
        username: 'tester',
        name: 'Tester',
        admin_url: adminUrl,
        product_creation_groups: groups,
    };

    const router = createRouter({ history: createMemoryHistory(), routes });
    await router.push(url);
    const wrapper = mount(page, {
        attachTo: document.body,
        global: { plugins: [pinia, i18n, router] },
        props: router.currentRoute.value.params,
    });
    await flushPromises();
    return { wrapper, router };
}

type Answer = { status: number; data?: unknown };

/** Answer by url, as these pages make more than one call at the same time */
export function mockUrls(answers: Record<string, Answer | (() => Answer)>) {
    return vi.spyOn(globalThis, 'fetch').mockImplementation((input, init) => {
        const call = `${init?.method ?? 'GET'} ${String(input).replace('/api/v1/', '')}`;
        const key = Object.keys(answers).find((start) => call.startsWith(start));
        if (key === undefined) {
            throw new Error(`No answer for ${call}`);
        }
        const answer = answers[key]!;
        const { status, data } = typeof answer === 'function' ? answer() : answer;
        return Promise.resolve(data === undefined ? new Response(null, { status }) : Response.json(data, { status }));
    });
}
