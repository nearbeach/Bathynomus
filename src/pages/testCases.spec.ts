import { flushPromises, type VueWrapper } from '@vue/test-utils';
import { beforeEach, expect, test, vi } from 'vitest';
import { goToLogin } from '@/composables/navigation';
import TestCaseList from '@/pages/TestCaseList.vue';
import TestCaseNew from '@/pages/TestCaseNew.vue';
import TestCasePage from '@/pages/TestCasePage.vue';
import { mountPage } from '@/testing';

vi.mock('@/composables/navigation', async (original) => ({ ...(await original<object>()), goToLogin: vi.fn() }));
beforeEach(() => vi.mocked(goToLogin).mockClear());

type Answer = { status: number; data?: unknown };

/** Answer by url, as these pages make more than one call at the same time */
function mockUrls(answers: Record<string, Answer | (() => Answer)>) {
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

const FOLDERS = [
    { id: 'f1', product: 'p', folder_name: 'Login', parent_folder: null },
    { id: 'f2', product: 'p', folder_name: 'Errors', parent_folder: 'f1' },
];
const folders = (user_level = 4, results = FOLDERS) => ({
    status: 200,
    data: { product: { id: 'p', title: 'Whelk' }, user_level, results },
});
const list = (...titles: string[]) => ({
    status: 200,
    data: {
        count: titles.length,
        results: titles.map((title) => ({
            id: title, title, folder: 'f2', priority: 0, automation_status: 1, version_number: 3,
        })),
    },
});
const testCase = (version_number = 1, title = 'Log in', user_level = 4) => ({
    status: 200,
    data: {
        id: 't', product: 'p', folder: 'f1', user_level,
        current_version: {
            id: `v${version_number}`, version_number, title, preconditions: '', priority: 2, automation_status: 1,
            change_note: '', created_by: 'tester', date_created: '2026-12-31T10:00:00Z',
            steps: [
                { action: 'one', expected_result: '' },
                { action: 'two', expected_result: 'opens' },
            ],
        },
    },
});
const history = { status: 200, data: { results: [testCase().data.current_version] } };

const bodyOf = (mock: ReturnType<typeof mockUrls>, method: string) =>
    JSON.parse(mock.mock.calls.find((call) => call[1]?.method === method)![1]!.body as string);
const button = (wrapper: VueWrapper, text: string) => wrapper.findAll('button').find((item) => item.text() === text);
async function click(wrapper: VueWrapper, text: string) {
    await button(wrapper, text)!.trigger('click');
    await flushPromises();
}
async function submit(wrapper: VueWrapper) {
    await wrapper.get('form.panel').trigger('submit');
    await flushPromises();
}

test('the list shows where a test case is, unless a folder is open', async () => {
    mockUrls({ 'GET folder/': folders(), 'GET test_case/': list('Log in') });
    const { wrapper, router } = await mountPage(TestCaseList, '/product/p/test_case');
    expect(wrapper.get('tbody').text()).toContain('Login / Errors');
    expect(wrapper.get('tbody').text()).toContain('Highest');

    await router.push('/product/p/test_case?folder=f2');
    await flushPromises();
    expect(wrapper.get('tbody').text()).not.toContain('Login / Errors');
    expect(wrapper.get('[aria-current="page"][aria-label]').text()).toBe('Errors');
});

test('a search looks through the whole product', async () => {
    const mock = mockUrls({ 'GET folder/': folders(), 'GET test_case/': list('Log in') });
    const { wrapper } = await mountPage(TestCaseList, '/product/p/test_case?folder=f2');
    await wrapper.get('input[type="search"]').setValue('log');
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(mock.mock.lastCall![0]).toBe('/api/v1/test_case/?product=p&page=1&search=log');
});

test.each([
    [1, []],
    [2, ['Edit folder']],
    [3, ['New folder', 'Edit folder']],
    [4, ['New folder', 'Edit folder', 'Delete folder']],
])('level %i can use %j', async (level, expected) => {
    mockUrls({ 'GET folder/': folders(level), 'GET test_case/': list('Log in') });
    const { wrapper } = await mountPage(TestCaseList, '/product/p/test_case?folder=f1');
    expect(wrapper.findAll('section button').map((item) => item.text())).toEqual(expected);
    expect(wrapper.text().includes('New test case')).toBe(level >= 3);
});

test('a new folder goes inside the open one, and is opened', async () => {
    const mock = mockUrls({
        'GET folder/': folders(),
        'GET test_case/': list(),
        'POST folder/': { status: 201, data: { id: 'f3' } },
    });
    const { wrapper, router } = await mountPage(TestCaseList, '/product/p/test_case?folder=f1');
    await click(wrapper, 'New folder');
    await wrapper.get('section input').setValue('Roles');
    await wrapper.get('section form').trigger('submit');
    await flushPromises();
    expect(bodyOf(mock, 'POST')).toEqual({ product: 'p', folder_name: 'Roles', parent_folder: 'f1' });
    expect(router.currentRoute.value.query).toEqual({ folder: 'f3' });
});

test('a folder that is not empty stays, and says why', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    mockUrls({ 'GET folder/': folders(), 'GET test_case/': list(), 'DELETE folder/f1/': { status: 409, data: {} } });
    const { wrapper, router } = await mountPage(TestCaseList, '/product/p/test_case?folder=f1');
    await click(wrapper, 'Delete folder');
    expect(wrapper.text()).toContain('Only an empty folder can be deleted.');
    expect(router.currentRoute.value.query).toEqual({ folder: 'f1' });
});

test('a new test case leaves out empty steps, but not a step with only an expected result', async () => {
    const mock = mockUrls({ 'GET folder/': folders(), 'POST test_case/': testCase() });
    const { wrapper } = await mountPage(TestCaseNew, '/product/p/test_case/new?folder=f2');
    await wrapper.get('input[type="text"]').setValue('Log in');
    await click(wrapper, 'Add step');
    const areas = () => wrapper.findAll('.step textarea');
    await areas()[3]!.setValue('opens');
    await submit(wrapper);
    expect(wrapper.text()).toContain('Every step needs an action.');
    expect(mock.mock.calls.some((call) => call[1]?.method === 'POST')).toBe(false);

    await areas()[2]!.setValue('click');
    await submit(wrapper);
    expect(bodyOf(mock, 'POST')).toEqual({
        folder: 'f2', title: 'Log in', preconditions: '', priority: 2, automation_status: 1,
        steps: [{ action: 'click', expected_result: 'opens' }],
    });
});

test('steps can be moved and removed', async () => {
    const mock = mockUrls({
        'GET test_case/t/test_case_version/': history,
        'GET test_case/t/': testCase(),
        'GET folder/': folders(),
        'PATCH test_case/t/': testCase(2),
    });
    const { wrapper } = await mountPage(TestCasePage, '/test_case/t');
    await click(wrapper, 'Edit');
    expect(button(wrapper, 'Move step 1 up')!.attributes('disabled')).toBeDefined();
    await click(wrapper, 'Move step 2 up');
    await submit(wrapper);
    expect(bodyOf(mock, 'PATCH').steps.map((step: { action: string }) => step.action)).toEqual(['two', 'one']);

    mock.mockClear();
    await click(wrapper, 'Edit');
    await click(wrapper, 'Remove step 1');
    await submit(wrapper);
    expect(bodyOf(mock, 'PATCH').steps).toEqual([{ action: 'two', expected_result: 'opens' }]);
});

test('saving says which version was made', async () => {
    let saved = testCase(2, 'Sign in');
    const mock = mockUrls({
        'GET test_case/t/test_case_version/': history,
        'GET test_case/t/': testCase(),
        'GET folder/': folders(),
        'PATCH test_case/t/': () => saved,
    });
    const { wrapper } = await mountPage(TestCasePage, '/test_case/t');
    await click(wrapper, 'Edit');
    await submit(wrapper);
    expect(bodyOf(mock, 'PATCH').version_number).toBe(1);
    expect(wrapper.get('h1').text()).toBe('Sign in');
    expect(wrapper.text()).toContain('Saved as version 2.');

    saved = testCase(2, 'Sign in');
    await click(wrapper, 'Edit');
    await submit(wrapper);
    expect(wrapper.text()).toContain('still version 2');
});

test('when somebody else was first, the user keeps what they typed', async () => {
    mockUrls({
        'GET test_case/t/test_case_version/': history,
        'GET test_case/t/': testCase(),
        'GET folder/': folders(),
        'PATCH test_case/t/': { status: 409, data: {} },
    });
    const { wrapper } = await mountPage(TestCasePage, '/test_case/t');
    await click(wrapper, 'Edit');
    await wrapper.get('input[type="text"]').setValue('My title');
    await submit(wrapper);
    expect(wrapper.text()).toContain('Somebody else has changed this test case');
    expect((wrapper.get('input[type="text"]').element as HTMLInputElement).value).toBe('My title');

    await click(wrapper, 'Load the latest version');
    expect(wrapper.find('form').exists()).toBe(false);
    expect(wrapper.text()).not.toContain('Somebody else');
});

test('cancelling does not change anything', async () => {
    const mock = mockUrls({
        'GET test_case/t/test_case_version/': history,
        'GET test_case/t/': testCase(),
        'GET folder/': folders(),
    });
    const { wrapper } = await mountPage(TestCasePage, '/test_case/t');
    await click(wrapper, 'Edit');
    await wrapper.get('.step textarea').setValue('changed');
    await click(wrapper, 'Cancel');
    expect(wrapper.text()).toContain('one');
    expect(wrapper.text()).not.toContain('changed');
    expect(mock.mock.calls.every((call) => call[1]?.method === 'GET')).toBe(true);
});

test.each([
    [1, false, false],
    [2, true, false],
    [4, true, true],
])('level %i: edit %s, delete %s', async (level, canEdit, canDelete) => {
    mockUrls({
        'GET test_case/t/test_case_version/': history,
        'GET test_case/t/': testCase(1, 'Log in', level),
        'GET folder/': folders(level),
    });
    const { wrapper } = await mountPage(TestCasePage, '/test_case/t');
    expect([button(wrapper, 'Edit') !== undefined, button(wrapper, 'Delete') !== undefined]).toEqual([canEdit, canDelete]);
});

test('no access and an expired session', async () => {
    mockUrls({ GET: { status: 403, data: {} } });
    for (const [page, url] of [[TestCaseList, '/product/p/test_case'], [TestCasePage, '/test_case/t']] as const) {
        const { wrapper } = await mountPage(page, url);
        expect(wrapper.text()).toContain('Page not found');
    }
    mockUrls({ GET: { status: 401, data: {} } });
    await mountPage(TestCasePage, '/test_case/t');
    expect(goToLogin).toHaveBeenCalled();
});
