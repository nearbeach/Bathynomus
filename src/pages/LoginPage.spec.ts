import { flushPromises, mount } from '@vue/test-utils';
import { beforeEach, expect, test, vi } from 'vitest';
import { goTo } from '@/composables/navigation';
import i18n from '@/i18n';
import LoginPage from '@/pages/LoginPage.vue';
import { mockApi } from '@/testing';

vi.mock('@/composables/navigation', async (original) => ({ ...(await original<object>()), goTo: vi.fn() }));

beforeEach(() => {
    vi.mocked(goTo).mockClear();
    window.history.replaceState(null, '', '/login/');
});

async function logIn(username = 'tester', password = 'secret') {
    const wrapper = mount(LoginPage, { global: { plugins: [i18n] } });
    await wrapper.get('input[type="text"]').setValue(username);
    await wrapper.get('input[type="password"]').setValue(password);
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    return wrapper;
}

test('logging in goes to the page the user came from', async () => {
    window.history.replaceState(null, '', '/login/?next=/product/1');
    const mock = mockApi({ status: 204 });
    await logIn();

    expect(JSON.parse(mock.mock.calls[0]![1]!.body as string)).toEqual({ username: 'tester', password: 'secret' });
    expect(goTo).toHaveBeenCalledWith('/product/1');
});

test.each([
    [401, 'Incorrect username or password.'],
    [429, 'Too many attempts.'],
    [500, 'Something went wrong.'],
])('a %i shows "%s" and lets the user try again', async (status, message) => {
    mockApi({ status });
    const wrapper = await logIn();

    expect(wrapper.text()).toContain(message);
    expect(wrapper.get('button').attributes('disabled')).toBeUndefined();
    expect(goTo).not.toHaveBeenCalled();
});

test('empty fields are not sent', async () => {
    const mock = mockApi({ status: 204 });
    await logIn('', '');
    expect(mock).not.toHaveBeenCalled();
});
