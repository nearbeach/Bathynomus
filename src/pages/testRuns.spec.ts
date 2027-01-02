import { flushPromises, type VueWrapper } from '@vue/test-utils';
import { beforeEach, expect, test, vi } from 'vitest';
import { goToLogin } from '@/composables/navigation';
import TestRunList from '@/pages/TestRunList.vue';
import TestRunNew from '@/pages/TestRunNew.vue';
import TestRunPage from '@/pages/TestRunPage.vue';
import TestRunReport from '@/pages/TestRunReport.vue';
import TestRunResult from '@/pages/TestRunResult.vue';
import { mockUrls, mountPage } from '@/testing';

vi.mock('@/composables/navigation', async (original) => ({ ...(await original<object>()), goToLogin: vi.fn() }));
beforeEach(() => vi.mocked(goToLogin).mockClear());

const RUNS = 'product/p/test_run/';
const summary = (counts: Record<string, number>, total: number, finished: number, progress: number | null, pass_rate: number | null) => ({
    counts, total, finished, progress, pass_rate,
});
const run = (user_level = 4, statuses = [2, 0, 0]) => ({
    status: 200,
    data: {
        id: 'r', product: 'p', product_title: 'Whelk', title: 'Sprint 1', description: '', created_by: 'tester',
        date_created: '2026-12-31T10:00:00Z', user_level,
        summary: summary({ 0: 2, 2: 1 }, 3, statuses.filter((status) => status > 1).length, 33.3, 100),
        results: statuses.map((status, index) => ({
            id: `r${index}`, title: `Case ${index}`, priority: 2, automation_status: 1, version_number: 1, status,
            notes: '', executed_by: null, executed_at: null,
        })),
    },
});
const result = (id: string, data: object = {}) => ({
    status: 200,
    data: {
        id, test_run: 'r', status: 0, notes: 'old', executed_by: null, executed_at: null, can_write_notes: true, user_level: 4,
        bugs: [], bug_level: 0,
        test_case_version: {
            id: 'v', version_number: 7, title: `Case ${id}`, preconditions: '', priority: 2, automation_status: 1,
            change_note: '', created_by: 'x', date_created: '', steps: [{ action: 'open', expected_result: '' }],
        },
        ...data,
    },
});
const list = (user_level = 4, results: object[] = []) => ({
    status: 200,
    data: { count: results.length, results, product: { id: 'p', title: 'Whelk' }, user_level },
});
const folder = (id: string, parent_folder: string | null = null) => ({ id, folder_name: id, parent_folder, product: 'p' });
const row = (id: string, inFolder: string) => ({ id, title: `Case ${id}`, folder: inFolder });

const patchBody = (mock: ReturnType<typeof mockUrls>) =>
    JSON.parse(mock.mock.calls.filter((call) => call[1]?.method === 'PATCH').at(-1)![1]!.body as string);
async function click(wrapper: VueWrapper, text: string) {
    await wrapper.findAll('button').find((item) => item.text() === text)!.trigger('click');
    await flushPromises();
}

test('the list shows how far each test run is', async () => {
    mockUrls({
        [`GET ${RUNS}`]: list(3, [
            { ...run().data, id: 'a' },
            { ...run().data, id: 'b', summary: summary({}, 0, 0, null, null) },
        ]),
    });
    const { wrapper } = await mountPage(TestRunList, '/product/p/test_run');
    expect(wrapper.findAll('li').map((item) => item.get('.finished').text())).toEqual([
        '1 of 3 finished (33.3%)',
        'No test cases',
    ]);
    expect(wrapper.text()).toContain('New test run');
});

test('a read only user can not create a test run', async () => {
    mockUrls({ [`GET ${RUNS}`]: list(1) });
    expect((await mountPage(TestRunList, '/product/p/test_run')).wrapper.text()).not.toContain('New test run');
    const { wrapper } = await mountPage(TestRunNew, '/product/p/test_run/new');
    expect(wrapper.find('form').exists()).toBe(false);
});

test('pick whole folders and single test cases, from more than one product', async () => {
    const mock = mockUrls({
        'GET product/?': { status: 200, data: { count: 2, results: [{ id: 'p', title: 'Whelk' }, { id: 'q', title: 'Other' }] } },
        [`GET ${RUNS}`]: list(),
        'GET folder/?product=p': { status: 200, data: { product: {}, user_level: 1, results: [folder('A'), folder('B', 'A'), folder('Empty')] } },
        'GET folder/?product=q': { status: 200, data: { product: {}, user_level: 1, results: [folder('Q')] } },
        'GET test_case/?product=p': { status: 200, data: { count: 3, results: [row('1', 'A'), row('2', 'B'), row('3', 'B')] } },
        'GET test_case/?product=q': { status: 200, data: { count: 1, results: [row('4', 'Q')] } },
        [`POST ${RUNS}`]: { status: 201, data: { id: 'r' } },
    });
    const { wrapper, router } = await mountPage(TestRunNew, '/product/p/test_run/new');
    const box = (label: string) =>
        wrapper.findAll('fieldset label').find((item) => item.text() === label)!.get<HTMLInputElement>('input');
    expect(wrapper.text()).not.toContain('Empty');

    await wrapper.get('input[type="text"]').setValue('Sprint 1');
    await wrapper.get('form').trigger('submit');
    expect(wrapper.text()).toContain('Pick at least one test case.');

    await box('A (3)').setValue(true);
    expect(wrapper.text()).toContain('3 selected');
    await box('Case 2').setValue(false);
    expect([box('A (3)').element.checked, box('A (3)').element.indeterminate]).toEqual([false, true]);

    // A folder only selects what the filter shows
    await click(wrapper, 'Clear selection');
    await wrapper.get('input[type="search"]').setValue('CASE 3');
    await box('A (1)').setValue(true);
    expect(wrapper.text()).toContain('1 selected');

    await wrapper.get('select').setValue('q');
    await flushPromises();
    await wrapper.get('input[type="search"]').setValue('');
    await box('Case 4').setValue(true);
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    const body = JSON.parse(mock.mock.calls.find((call) => call[1]?.method === 'POST')![1]!.body as string);
    expect(body).toEqual({ title: 'Sprint 1', description: '', test_cases: ['3', '4'] });
    expect(router.currentRoute.value.params.runId).toBe('r');
});

test.each([
    [1, [2, 0, 0], false, []],
    [2, [2, 0, 0], true, ['Edit details']],
    [4, [2, 0, 0], true, ['Edit details', 'Delete']],
    [4, [2, 3, 5], false, ['Edit details', 'Delete']],
])('a test run at level %i with %j', async (level, statuses, canContinue, buttons) => {
    mockUrls({ [`GET ${RUNS}r/`]: run(level, statuses) });
    const { wrapper } = await mountPage(TestRunPage, '/product/p/test_run/r');
    expect(wrapper.find('a.button-link').exists()).toBe(canContinue);
    if (canContinue) {
        expect(wrapper.get('a.button-link').attributes('href')).toBe('/product/p/test_run/r/result/r1');
    }
    expect(wrapper.findAll('.actions button').map((item) => item.text())).toEqual(buttons);
    expect(wrapper.text().includes('Every test case has a result.')).toBe(!statuses.includes(0));
});

test('the report has the figures and only the failures', async () => {
    const data = run(1, [2, 3, 4, 0]).data;
    data.results[1]!.notes = 'It crashed';
    data.results[2]!.notes = 'No server';
    mockUrls({ [`GET ${RUNS}r/`]: { status: 200, data } });
    const { wrapper } = await mountPage(TestRunReport, '/product/p/test_run/r/report');
    expect(wrapper.get('h1').text()).toBe('Report: Sprint 1');
    expect(wrapper.findAll('dl dd:first-of-type').map((item) => item.text())).toEqual(['2', '0', '1', '0', '0', '0', '100%']);
    expect(wrapper.get('ul').text()).toContain('Case 1');
    expect(wrapper.get('ul').text()).toContain('It crashed');
    expect(wrapper.get('ul').text()).not.toContain('Case 2');
    expect(wrapper.get('a[download]').attributes('href')).toBe('/api/v1/product/p/test_run/r/csv/');
});

test.each([
    ['part finished', [2, 0], { finished: 1, total: 2, pass_rate: 100, progress: 50 }, 'have failed so far.', '100%'],
    ['nothing run', [0], { finished: 0, total: 1, pass_rate: null, progress: 0 }, 'have failed so far.', 'No results yet'],
    ['finished', [2], { finished: 1, total: 1, pass_rate: 100, progress: 100 }, 'have failed.', '100%'],
    ['empty', [], { finished: 0, total: 0, pass_rate: null, progress: null }, 'have failed.', 'No results yet'],
])('a report without failures: %s', async (_, statuses, figures, text, passRate) => {
    const { data } = run(1, statuses);
    mockUrls({ [`GET ${RUNS}r/`]: { status: 200, data: { ...data, summary: { counts: {}, ...figures } } } });
    const { wrapper } = await mountPage(TestRunReport, '/product/p/test_run/r/report');
    expect(wrapper.text()).toContain(text);
    expect(wrapper.text()).toContain(passRate);
});

test('save and next goes to the next open test case, and then back to the test run', async () => {
    const mock = mockUrls({
        [`GET ${RUNS}r/test_case_result/r1/`]: result('r1'),
        [`PATCH ${RUNS}r/test_case_result/r1/`]: result('r1', { status: 2 }),
        [`GET ${RUNS}r/test_case_result/r0/`]: result('r0'),
        [`PATCH ${RUNS}r/test_case_result/r0/`]: result('r0', { status: 3 }),
        [`GET ${RUNS}r/`]: () => run(4, [0, 0, 5]),
    });
    const { wrapper, router } = await mountPage(TestRunResult, '/product/p/test_run/r/result/r1');
    expect(wrapper.text()).toContain('Test case 2 of 3, version 7');
    await wrapper.get('input[type="radio"][value="2"]').setValue(true);
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(patchBody(mock)).toEqual({ status: 2 });
    expect(router.currentRoute.value.params.resultId).toBe('r0');
});

test('only what was changed is sent', async () => {
    const mock = mockUrls({
        [`GET ${RUNS}r/test_case_result/r1/`]: result('r1', { status: 2 }),
        [`PATCH ${RUNS}r/test_case_result/r1/`]: result('r1', { status: 2, notes: 'new' }),
        [`GET ${RUNS}r/`]: run(),
    });
    const { wrapper, router } = await mountPage(TestRunResult, '/product/p/test_run/r/result/r1');
    await wrapper.get('textarea').setValue('new');
    await click(wrapper, 'Save');
    expect(patchBody(mock)).toEqual({ notes: 'new' });
    expect(wrapper.text()).toContain('Saved.');
    expect(router.currentRoute.value.params.resultId).toBe('r1');
});

test('a failed save keeps what the user typed', async () => {
    mockUrls({
        [`GET ${RUNS}r/test_case_result/r1/`]: result('r1'),
        [`PATCH ${RUNS}r/test_case_result/r1/`]: { status: 500, data: {} },
        [`GET ${RUNS}r/`]: run(),
    });
    const { wrapper } = await mountPage(TestRunResult, '/product/p/test_run/r/result/r1');
    await wrapper.get('textarea').setValue('It crashed');
    await click(wrapper, 'Save');
    expect(wrapper.find('.failed').exists()).toBe(true);
    expect(wrapper.get('textarea').element.value).toBe('It crashed');
});

test.each([
    ['read only', { user_level: 1, can_write_notes: false }, 0, 0],
    ['notes only', { user_level: 1, can_write_notes: true }, 0, 1],
    ['edit', { user_level: 2, can_write_notes: true }, 6, 1],
])('%s: what can be filled in', async (_, data, radios, textareas) => {
    mockUrls({ [`GET ${RUNS}r/test_case_result/r1/`]: result('r1', data), [`GET ${RUNS}r/`]: run() });
    const { wrapper } = await mountPage(TestRunResult, '/product/p/test_run/r/result/r1');
    expect(wrapper.findAll('input[type="radio"]')).toHaveLength(radios);
    expect(wrapper.findAll('textarea')).toHaveLength(textareas);
    expect(wrapper.text().includes('Save and next')).toBe(radios > 0);
});

test('no access and an expired session', async () => {
    const pages = [
        [TestRunList, '/product/p/test_run'], [TestRunNew, '/product/p/test_run/new'],
        [TestRunPage, '/product/p/test_run/r'], [TestRunReport, '/product/p/test_run/r/report'], [TestRunResult, '/product/p/test_run/r/result/r1'],
    ] as const;
    mockUrls({ GET: { status: 403, data: {} } });
    for (const [page, url] of pages) {
        expect((await mountPage(page, url)).wrapper.text()).toContain('Page not found');
    }
    mockUrls({ GET: { status: 401, data: {} } });
    for (const [page, url] of pages) {
        vi.mocked(goToLogin).mockClear();
        await mountPage(page, url);
        expect(goToLogin).toHaveBeenCalled();
    }
});
