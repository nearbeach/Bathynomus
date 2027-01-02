import { flushPromises } from '@vue/test-utils';
import { beforeEach, expect, test, vi } from 'vitest';
import { goToLogin } from '@/composables/navigation';
import AccountPage from '@/pages/AccountPage.vue';
import { mockApi, mountPage } from '@/testing';

vi.mock('@/composables/navigation', async (original) => ({ ...(await original<object>()), goToLogin: vi.fn() }));
beforeEach(() => vi.mocked(goToLogin).mockClear());

async function change(current = 'old secret', password = 'new secret', repeat = password) {
    const { wrapper } = await mountPage(AccountPage, '/account');
    const inputs = wrapper.findAll<HTMLInputElement>('input[type="password"]');
    for (const [index, value] of [current, password, repeat].entries()) {
        await inputs[index]!.setValue(value);
    }
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    return { wrapper, inputs };
}

test('the account page links to the api documentation', async () => {
    mockApi({ status: 204 });
    const { wrapper } = await mountPage(AccountPage, '/account');
    const link = wrapper.findAll('a').find((item) => item.text() === 'Read the API documentation');
    expect(link?.attributes('href')).toBe('/api/v1/docs/');
});

test('changing the password empties the form', async () => {
    const mock = mockApi({ status: 204 });
    const { wrapper, inputs } = await change();

    expect(mock.mock.calls[0]![0]).toBe('/api/v1/session/password/');
    expect(JSON.parse(mock.mock.calls[0]![1]!.body as string)).toEqual({
        current_password: 'old secret',
        new_password: 'new secret',
    });
    expect(wrapper.text()).toContain('Password changed.');
    expect(inputs.map((input) => input.element.value)).toEqual(['', '', '']);
    expect(wrapper.find('[aria-invalid="true"]').exists()).toBe(false);
});

test('password managers know which password is which', async () => {
    const { wrapper } = await mountPage(AccountPage, '/account');
    expect(wrapper.findAll('input').map((input) => input.attributes('autocomplete'))).toEqual([
        'current-password',
        'new-password',
        'new-password',
    ]);
});

test('what is empty or not the same is not sent', async () => {
    const mock = mockApi({ status: 204 });
    await change('');
    const { wrapper, inputs } = await change('old secret', 'new secret', 'new secrte');
    expect(mock).not.toHaveBeenCalled();
    expect(wrapper.text()).toContain('This is not the same as the new password.');
    expect(document.activeElement).toBe(inputs[2]!.element);
});

test('what the server refuses is shown at the field', async () => {
    mockApi({ status: 400, data: { new_password: ['Too short.', 'Too common.'] } });
    const { wrapper, inputs } = await change();
    expect(wrapper.text()).toContain('Too short. Too common.');
    expect(wrapper.text()).not.toContain('Password changed.');
    expect(document.activeElement).toBe(inputs[1]!.element);
    expect(inputs[0]!.element.value).toBe('old secret');
    expect(wrapper.findAll('[aria-invalid="true"]')).toHaveLength(1);

    // The message goes away as soon as the user types something else
    await inputs[1]!.setValue('a better secret');
    await inputs[1]!.trigger('keyup', { key: 't' });
    expect(wrapper.text()).not.toContain('Too short.');
});

test.each([
    [429, 'Too many attempts.'],
    [500, 'Something went wrong.'],
])('a %i shows "%s"', async (status, message) => {
    mockApi({ status });
    const { wrapper } = await change();
    expect(wrapper.text()).toContain(message);
});

test('a session that has ended goes to the login page', async () => {
    mockApi({ status: 401 });
    await change();
    expect(goToLogin).toHaveBeenCalled();
});
