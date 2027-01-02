import { flushPromises, type VueWrapper } from '@vue/test-utils';
import { beforeEach, expect, test, vi } from 'vitest';
import { goToLogin } from '@/composables/navigation';
import RequirementList from '@/pages/RequirementList.vue';
import RequirementNew from '@/pages/RequirementNew.vue';
import RequirementPage from '@/pages/RequirementPage.vue';
import { mockUrls, mountPage } from '@/testing';

vi.mock('@/composables/navigation', async (original) => ({ ...(await original<object>()), goToLogin: vi.fn() }));
beforeEach(() => vi.mocked(goToLogin).mockClear());

const REQUIREMENTS = 'product/p/requirement/';
const coverage = (counts: Record<string, number>, total: number, finished: number) => ({
    counts,
    total,
    finished,
    progress: total ? (finished * 100) / total : null,
    pass_rate: finished ? ((counts[2] ?? 0) * 100) / finished : null,
});
const row = (id: string, data: object = {}) => ({
    id, product: 'p', title: `Requirement ${id}`, description: '', priority: 2, status: 0, created_by: 'tester',
    date_created: '2026-12-31T10:00:00Z', date_modified: '2026-12-31T10:00:00Z', coverage: coverage({}, 0, 0),
    ...data,
});
const list = (user_level = 4, results: object[] = []) => ({
    status: 200,
    data: { count: results.length, results, product: { id: 'p', title: 'Whelk' }, user_level },
});
const requirement = (user_level = 4, data: object = {}) => ({
    status: 200,
    data: {
        ...row('a', { description: 'Users log in with a password', status: 2 }),
        product_title: 'Whelk',
        user_level,
        coverage: coverage({ 0: 1, 3: 1 }, 2, 1),
        bugs: [],
        test_cases: [
            {
                id: 't1', title: 'Log in', priority: 1, automation_status: 1, version_number: 3,
                last_result: {
                    id: 'res', status: 3, executed_by: 'tester', executed_at: '2026-12-31T11:00:00Z', version_number: 3,
                    test_run: { id: 'run', product: 'p', title: 'Sprint 1' },
                },
            },
            { id: 't2', title: 'Log out', priority: 2, automation_status: 1, version_number: 1, last_result: null },
        ],
        ...data,
    },
});
const folder = (id: string) => ({ id, folder_name: id, parent_folder: null, product: 'p' });
const testCase = (id: string) => ({ id, title: `Case ${id}`, folder: 'A' });
const pickerUrls = {
    'GET folder/?product=p': { status: 200, data: { product: {}, user_level: 1, results: [folder('A')] } },
    'GET test_case/?product=p': { status: 200, data: { count: 2, results: [testCase('t1'), testCase('t3')] } },
};

const lastBody = (mock: ReturnType<typeof mockUrls>, method: string) =>
    JSON.parse(mock.mock.calls.filter((call) => call[1]?.method === method).at(-1)![1]!.body as string);
async function click(wrapper: VueWrapper, text: string) {
    await wrapper.findAll('button').find((item) => item.text() === text)!.trigger('click');
    await flushPromises();
}

test('the list shows the status and coverage of each requirement', async () => {
    mockUrls({
        [`GET ${REQUIREMENTS}`]: list(3, [
            row('a', { status: 2, coverage: coverage({ 2: 1, 0: 1 }, 2, 1) }),
            row('b'),
        ]),
    });
    const { wrapper } = await mountPage(RequirementList, '/product/p/requirement');
    const rows = wrapper.findAll('tbody tr').map((item) => item.findAll('td').map((cell) => cell.text()));
    expect(rows.map((cells) => cells.slice(0, 3))).toEqual([
        ['Requirement a', 'Approved', 'Normal'],
        ['Requirement b', 'Draft', 'Normal'],
    ]);
    expect(rows.map((cells) => cells[3])).toEqual(['1 of 2 finished (50%)', 'No test cases']);
    expect(wrapper.text()).toContain('New requirement');
});

test('search and status go into the address and the api call', async () => {
    const mock = mockUrls({ [`GET ${REQUIREMENTS}`]: list(1, [row('a')]) });
    const { wrapper, router } = await mountPage(RequirementList, '/product/p/requirement');
    expect(wrapper.text()).not.toContain('New requirement');

    await wrapper.get('input[type="search"]').setValue(' login ');
    await wrapper.get('form select').setValue('2');
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(router.currentRoute.value.query).toEqual({ search: 'login', status: '2' });
    expect(String(mock.mock.calls.at(-1)![0])).toBe('/api/v1/product/p/requirement/?page=1&search=login&status=2');
});

test('an empty list explains what to do', async () => {
    mockUrls({ [`GET ${REQUIREMENTS}`]: list(4) });
    const { wrapper } = await mountPage(RequirementList, '/product/p/requirement');
    expect(wrapper.get('[role="status"]').text()).toBe(
        'There are no requirements yet. Create one to say what this product has to do.'
    );
    expect(wrapper.find('form').exists()).toBe(false);
});

test('create a requirement with the test cases that cover it', async () => {
    const mock = mockUrls({
        [`GET ${REQUIREMENTS}`]: list(),
        ...pickerUrls,
        [`POST ${REQUIREMENTS}`]: { status: 201, data: { id: 'new' } },
    });
    const { wrapper, router } = await mountPage(RequirementNew, '/product/p/requirement/new');
    // Only the test cases of this product can cover it, so there is no list of products
    expect(mock.mock.calls.some((call) => String(call[0]).includes('/api/v1/product/?'))).toBe(false);
    expect(wrapper.text()).toContain('Pick the test cases of this product');

    await wrapper.get('form').trigger('submit');
    expect(mock.mock.calls.some((call) => call[1]?.method === 'POST')).toBe(false);

    await wrapper.get('input[type="text"]').setValue('Log in');
    await wrapper.findAll('select')[0]!.setValue('1');
    await wrapper.get('textarea').setValue('With a password');
    const box = wrapper.findAll('fieldset label').find((item) => item.text() === 'Case t3')!.get('input');
    await box.setValue(true);
    await wrapper.get('form').trigger('submit');
    await flushPromises();

    expect(lastBody(mock, 'POST')).toEqual({
        title: 'Log in', description: 'With a password', priority: 2, status: 1, test_cases: ['t3'],
    });
    expect(router.currentRoute.value.params.requirementId).toBe('new');
});

test('a read only user can not create a requirement', async () => {
    mockUrls({ [`GET ${REQUIREMENTS}`]: list(1) });
    const { wrapper } = await mountPage(RequirementNew, '/product/p/requirement/new');
    expect(wrapper.find('form').exists()).toBe(false);
    expect(wrapper.text()).toContain("You don't have permission to create requirements here.");
});

test('the page shows the last result of each test case', async () => {
    mockUrls({ [`GET ${REQUIREMENTS}a/`]: requirement() });
    const { wrapper } = await mountPage(RequirementPage, '/product/p/requirement/a');
    expect(wrapper.get('h1').text()).toBe('Requirement a');
    expect(wrapper.get('.details').text()).toContain('Approved');

    const rows = wrapper.findAll('tbody tr');
    expect(rows.map((item) => item.findAll('td').slice(0, 2).map((cell) => cell.text()))).toEqual([
        ['Log in', '✕Failed'],
        ['Log out', '○Not run'],
    ]);
    expect(rows[0]!.findAll('a')[1]!.attributes('href')).toBe('/product/p/test_run/run/result/res');
    expect(wrapper.get('.summary .finished').text()).toBe('1 of 2 finished (50%)');
});

test.each([
    [1, []],
    [2, ['Edit details', 'Change test cases']],
    [4, ['Edit details', 'Delete', 'Change test cases']],
])('a requirement at level %i', async (level, buttons) => {
    mockUrls({ [`GET ${REQUIREMENTS}a/`]: requirement(level) });
    const { wrapper } = await mountPage(RequirementPage, '/product/p/requirement/a');
    expect(wrapper.findAll('button.text-button').map((item) => item.text())).toEqual(buttons);
});

test('change the details and the coverage', async () => {
    const mock = mockUrls({
        [`GET ${REQUIREMENTS}a/`]: requirement(),
        ...pickerUrls,
        [`PATCH ${REQUIREMENTS}a/`]: requirement(4, { title: 'Renamed' }),
    });
    const { wrapper } = await mountPage(RequirementPage, '/product/p/requirement/a');

    await click(wrapper, 'Edit details');
    await wrapper.get('input[type="text"]').setValue('Renamed');
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(lastBody(mock, 'PATCH')).toEqual({
        title: 'Renamed', description: 'Users log in with a password', priority: 2, status: 2,
    });
    expect(wrapper.get('h1').text()).toBe('Renamed');
    expect(wrapper.text()).toContain('Your changes are saved.');

    await click(wrapper, 'Change test cases');
    // What covers it now is already picked
    expect(wrapper.text()).toContain('2 selected');
    const box = wrapper.findAll('fieldset label').find((item) => item.text() === 'Case t1')!.get('input');
    await box.setValue(false);
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(lastBody(mock, 'PATCH')).toEqual({ test_cases: ['t2'] });
});

test('a test case that is gone is explained', async () => {
    mockUrls({
        [`GET ${REQUIREMENTS}a/`]: requirement(),
        ...pickerUrls,
        [`PATCH ${REQUIREMENTS}a/`]: { status: 400, data: { test_cases: ['gone'] } },
    });
    const { wrapper } = await mountPage(RequirementPage, '/product/p/requirement/a');
    await click(wrapper, 'Change test cases');
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(wrapper.text()).toContain('One or more of the test cases you picked were deleted');
});

test('delete a requirement', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    mockUrls({ [`GET ${REQUIREMENTS}a/`]: requirement(), [`DELETE ${REQUIREMENTS}a/`]: { status: 204 } });
    const { wrapper, router } = await mountPage(RequirementPage, '/product/p/requirement/a');
    await click(wrapper, 'Delete');
    expect(router.currentRoute.value.name).toBe('requirements');
});

test.each([
    [403, 'Page not found'],
    [404, 'Page not found'],
])('a requirement answering %i', async (status, text) => {
    mockUrls({ [`GET ${REQUIREMENTS}a/`]: { status } });
    const { wrapper } = await mountPage(RequirementPage, '/product/p/requirement/a');
    expect(wrapper.text()).toContain(text);
});

test('logged out users go to the login page', async () => {
    mockUrls({ [`GET ${REQUIREMENTS}`]: { status: 401 } });
    await mountPage(RequirementList, '/product/p/requirement');
    expect(goToLogin).toHaveBeenCalled();
});
