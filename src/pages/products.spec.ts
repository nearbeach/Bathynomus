import { flushPromises } from '@vue/test-utils';
import { beforeEach, expect, test, vi } from 'vitest';
import { WlkMultiSelect } from 'whelk-ui';
import { goToLogin } from '@/composables/navigation';
import ProductList from '@/pages/ProductList.vue';
import ProductNew from '@/pages/ProductNew.vue';
import ProductPage from '@/pages/ProductPage.vue';
import { mockApi, mountPage } from '@/testing';

vi.mock('@/composables/navigation', async (original) => ({ ...(await original<object>()), goToLogin: vi.fn() }));
beforeEach(() => vi.mocked(goToLogin).mockClear());

const ONE = { id: 1, name: 'One' };
const TWO = { id: 2, name: 'Two' };
const product = (level = 2) => ({ id: 'a', title: 'Whelk', description: 'Shell', user_level: level });
const list = (count: number, ...titles: string[]) => ({
    status: 200,
    data: { count, results: titles.map((title) => ({ id: title, title, description: '' })) },
});
const bodyOf = (mock: ReturnType<typeof mockApi>, call: number) => JSON.parse(mock.mock.calls[call]![1]!.body as string);

test('the list shows the products, and links to them', async () => {
    mockApi(list(1, 'Whelk'));
    const { wrapper } = await mountPage(ProductList, '/product');
    expect(wrapper.get('li a').attributes('href')).toBe('/product/Whelk');
    expect(wrapper.find('.pages').exists()).toBe(false);
});

test('only users who can create products get the button for it', async () => {
    mockApi(list(0));
    const reader = await mountPage(ProductList, '/product');
    expect(reader.wrapper.text()).not.toContain('New product');
    expect(reader.wrapper.text()).toContain('Ask an administrator');

    const creator = await mountPage(ProductList, '/product', [ONE]);
    expect(creator.wrapper.text()).toContain('New product');
});

test('an administrator without access is told how to get it, until they have it', async () => {
    mockApi(list(0));
    const { wrapper } = await mountPage(ProductList, '/product', [], '/admin/');
    expect(wrapper.text()).not.toContain('Ask an administrator');
    expect(wrapper.findAll('ol li')).toHaveLength(3);
    expect(wrapper.get('[role="status"] a').attributes('href')).toBe('/admin/');

    const withAccess = await mountPage(ProductList, '/product', [ONE], '/admin/');
    expect(withAccess.wrapper.text()).toContain('Create the first one');
    expect(withAccess.wrapper.find('ol').exists()).toBe(false);
});

test('searching starts at the first page', async () => {
    const mock = mockApi(list(60, 'Whelk'));
    const { wrapper, router } = await mountPage(ProductList, '/product?page=2');
    expect(wrapper.text()).toContain('Page 2 of 3');

    await wrapper.get('input[type="search"]').setValue(' a&b ');
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(router.currentRoute.value.query).toEqual({ search: 'a&b' });
    expect(mock.mock.lastCall![0]).toBe('/api/v1/product/?page=1&search=a%26b');
});

test('a slow answer does not replace the answer of a newer search', async () => {
    let answerSlow: (response: Response) => void = () => undefined;
    const { wrapper, router } = await (async () => {
        const mock = mockApi(list(1, 'New'));
        mock.mockImplementationOnce(() => new Promise((resolve) => (answerSlow = resolve)));
        return mountPage(ProductList, '/product?search=old');
    })();

    await router.push('/product?search=new');
    await flushPromises();
    answerSlow(Response.json(list(1, 'Old').data));
    await flushPromises();
    expect(wrapper.get('li').text()).toBe('New');
});

test('a page past the end goes back to the first page', async () => {
    mockApi({ status: 404, data: {} }, list(1, 'Whelk'));
    const { wrapper, router } = await mountPage(ProductList, '/product?page=9');
    expect(router.currentRoute.value.query).toEqual({});
    expect(wrapper.get('li').text()).toBe('Whelk');
});

test('the list can be tried again after an error', async () => {
    mockApi({ status: 500 }, list(1, 'Whelk'));
    const { wrapper } = await mountPage(ProductList, '/product');
    await wrapper.get('[role="alert"] button').trigger('click');
    await flushPromises();
    expect(wrapper.get('li').text()).toBe('Whelk');
});

test('creating a product opens it', async () => {
    const mock = mockApi({ status: 201, data: product() });
    const { wrapper, router } = await mountPage(ProductNew, '/product/new', [ONE]);
    await wrapper.get('input[type="text"]').setValue('Whelk');
    await wrapper.get('form').trigger('submit');
    await flushPromises();

    expect(bodyOf(mock, 0)).toEqual({ title: 'Whelk', description: '', group_list: [1] });
    expect(router.currentRoute.value.path).toBe('/product/a');
});

test('with more than one group the user has to choose', async () => {
    const mock = mockApi({ status: 400, data: { group_list: ['This list may not be empty.'] } });
    const { wrapper } = await mountPage(ProductNew, '/product/new', [ONE, TWO]);
    await wrapper.get('input[type="text"]').setValue('Whelk');
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(bodyOf(mock, 0).group_list).toEqual([]);
    expect(wrapper.text()).toContain('This list may not be empty.');

    wrapper.getComponent(WlkMultiSelect).vm.$emit('update:resultsModel', [TWO]);
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(bodyOf(mock, 1).group_list).toEqual([2]);
});

test('a product needs a title', async () => {
    const mock = mockApi({ status: 201, data: product() });
    const { wrapper } = await mountPage(ProductNew, '/product/new', [ONE]);
    for (const title of ['', '   ', 'x'.repeat(256)]) {
        await wrapper.get('input[type="text"]').setValue(title);
        await wrapper.get('form').trigger('submit');
        await flushPromises();
    }
    expect(mock).not.toHaveBeenCalled();
});

test('saving a product shows what the server saved', async () => {
    const mock = mockApi({ status: 200, data: product() }, { status: 200, data: { ...product(), title: 'Limpet' } });
    const { wrapper } = await mountPage(ProductPage, '/product/a');
    await wrapper.get('input[type="text"]').setValue(' Limpet ');
    await wrapper.get('form').trigger('submit');
    await flushPromises();

    expect(mock.mock.calls[1]![1]!.method).toBe('PATCH');
    expect(wrapper.get('h1').text()).toBe('Limpet');
    expect(wrapper.text()).toContain('Changes saved.');
});

test('a failed save keeps what the user typed', async () => {
    mockApi({ status: 200, data: product() }, { status: 500 });
    const { wrapper } = await mountPage(ProductPage, '/product/a');
    await wrapper.get('input[type="text"]').setValue('Limpet');
    await wrapper.get('form').trigger('submit');
    await flushPromises();

    expect(wrapper.text()).toContain('Something went wrong.');
    expect((wrapper.get('input[type="text"]').element as HTMLInputElement).value).toBe('Limpet');
});

test('a user who can only read gets no form', async () => {
    mockApi({ status: 200, data: product(1) });
    const { wrapper } = await mountPage(ProductPage, '/product/a');
    expect(wrapper.find('form').exists()).toBe(false);
    expect(wrapper.text()).toContain('Shell');
});

test.each([403, 404])('a %i does not say whether the product exists', async (status) => {
    mockApi({ status, data: {} });
    const { wrapper } = await mountPage(ProductPage, '/product/a');
    expect(wrapper.text()).toContain('Page not found');
});

test('an expired session goes to the login page', async () => {
    mockApi({ status: 401, data: {} });
    await mountPage(ProductList, '/product');
    await mountPage(ProductPage, '/product/a');
    expect(goToLogin).toHaveBeenCalledTimes(2);
});
