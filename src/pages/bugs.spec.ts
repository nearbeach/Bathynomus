import { flushPromises, type VueWrapper } from '@vue/test-utils';
import { beforeEach, expect, test, vi } from 'vitest';
import { goToLogin } from '@/composables/navigation';
import BugList from '@/pages/BugList.vue';
import BugNew from '@/pages/BugNew.vue';
import BugPage from '@/pages/BugPage.vue';
import RequirementPage from '@/pages/RequirementPage.vue';
import TestRunResult from '@/pages/TestRunResult.vue';
import { mockUrls, mountPage } from '@/testing';

vi.mock('@/composables/navigation', async (original) => ({ ...(await original<object>()), goToLogin: vi.fn() }));
beforeEach(() => vi.mocked(goToLogin).mockClear());

const BUGS = 'product/p/bug/';
const RESULT = 'product/p/test_run/run/test_case_result/res/';
const assignees = [{ id: 5, name: 'Dana' }];
const row = (number: number, data: object = {}) => ({
    id: `b${number}`, product: 'p', number, title: `Bug title ${number}`, status: 0, resolution: null, severity: 2,
    priority: 2, environment: 1, assigned_to: null, assigned_to_name: null, date_created: '2027-01-02T10:00:00Z',
    date_modified: '2027-01-02T10:00:00Z', ...data,
});
const list = (user_level = 4, results: object[] = []) => ({
    status: 200,
    data: { count: results.length, results, product: { id: 'p', title: 'Whelk' }, assignees, user_level },
});
const bug = (user_level = 4, data: object = {}) => ({
    status: 200,
    data: {
        ...row(12, { status: 1, severity: 0, assigned_to: 5, assigned_to_name: 'Dana' }),
        description: '', steps_to_reproduce: '1. Add 50 items\n2. Check out', expected_result: 'The order is placed',
        actual_result: 'Error 500', reproducibility: 0, build_version: '1.2', platform: '', bug_type: 0,
        target_release: '', has_workaround: false, workaround: '', root_cause: '', fix_description: '', fix_link: '',
        duplicate_of: null, resolved_at: null, verified_by: null, verified_at: null, closed_at: null,
        created_by: 'tester', product_title: 'Whelk', assignees,
        test_case_results: [{
            id: 'res', status: 3, executed_at: '2027-01-02T09:00:00Z', test_case: 'tc', title: 'Check out',
            version_number: 2, test_run: { id: 'run', title: 'Sprint 1' },
        }],
        user_level,
        ...data,
    },
});
const result = (data: object = {}) => ({
    status: 200,
    data: {
        id: 'res', test_run: 'run', status: 3, notes: 'Error 500', executed_by: 'tester',
        executed_at: '2027-01-02T09:00:00Z', can_write_notes: true, user_level: 4, bugs: [], bug_level: 4,
        test_case_version: {
            id: 'v', version_number: 2, title: 'Check out', preconditions: 'Log in', priority: 2, automation_status: 1,
            change_note: '', created_by: 'x', date_created: '',
            steps: [{ action: 'Add 50 items', expected_result: '' }, { action: 'Check out', expected_result: 'Paid' }],
        },
        ...data,
    },
});
const testRun = { status: 200, data: { id: 'run', title: 'Sprint 1', results: [{ id: 'res', status: 3 }] } };

const lastBody = (mock: ReturnType<typeof mockUrls>, method: string) =>
    JSON.parse(mock.mock.calls.filter((call) => call[1]?.method === method).at(-1)![1]!.body as string);
const calls = (mock: ReturnType<typeof mockUrls>, method: string) =>
    mock.mock.calls.filter((call) => call[1]?.method === method).length;
async function click(wrapper: VueWrapper, text: string) {
    await wrapper.findAll('button').find((item) => item.text() === text)!.trigger('click');
    await flushPromises();
}
const field = (wrapper: VueWrapper, label: string) => {
    const found = wrapper.findAll('label').find((item) => item.text().startsWith(label));
    if (found === undefined) {
        throw new Error(`No field ${label}`);
    }
    return wrapper.get(`#${found.attributes('for')}`);
};

test('the list shows the bugs with their status, severity and who has them', async () => {
    mockUrls({
        [`GET ${BUGS}`]: list(3, [row(2, { status: 2, severity: 0, assigned_to: 5, assigned_to_name: 'Dana' }), row(1)]),
    });
    const { wrapper } = await mountPage(BugList, '/product/p/bug');
    const rows = wrapper.findAll('tbody tr').map((item) => item.findAll('td').map((cell) => cell.text()));
    expect(rows).toEqual([
        ['2', 'Bug title 2', '…In progress', 'Critical', 'Normal', 'Dana'],
        ['1', 'Bug title 1', '★New', 'Minor', 'Normal', 'Nobody'],
    ]);
    expect(wrapper.findAll('tbody a')[0]!.attributes('href')).toBe('/product/p/bug/b2');
    expect(wrapper.text()).toContain('Report a bug');
});

test('the filters go into the address and the api call', async () => {
    const mock = mockUrls({ [`GET ${BUGS}`]: list(1, [row(1)]) });
    const { wrapper, router } = await mountPage(BugList, '/product/p/bug');
    expect(wrapper.text()).not.toContain('Report a bug');

    const [status, severity, assignedTo] = wrapper.findAll('form select');
    await wrapper.get('input[type="search"]').setValue(' checkout ');
    await status!.setValue('open');
    await severity!.setValue('0');
    await assignedTo!.setValue('5');
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(router.currentRoute.value.query).toEqual({ search: 'checkout', status: 'open', severity: '0', assigned_to: '5' });
    expect(String(mock.mock.calls.at(-1)![0])).toBe(
        '/api/v1/product/p/bug/?page=1&search=checkout&status=open&severity=0&assigned_to=5'
    );
});

test('an empty list explains what to do', async () => {
    mockUrls({ [`GET ${BUGS}`]: list(4) });
    const { wrapper } = await mountPage(BugList, '/product/p/bug');
    expect(wrapper.get('[role="status"]').text()).toBe(
        'There are no bugs yet. Report one when something does not work as expected.'
    );
});

test('a report needs the title, steps, results and environment', async () => {
    const mock = mockUrls({ [`GET ${BUGS}`]: list(), [`POST ${BUGS}`]: { status: 201, data: { id: 'new' } } });
    const { wrapper, router } = await mountPage(BugNew, '/product/p/bug/new');

    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(calls(mock, 'POST')).toBe(0);
    expect(wrapper.findAll('form').at(0)!.text().match(/This is needed to report a bug./g)).toHaveLength(5);
    expect(document.activeElement).toBe(field(wrapper, 'Title').element);

    await field(wrapper, 'Title').setValue('Checkout fails');
    await field(wrapper, 'Steps to reproduce').setValue('1. Check out');
    await field(wrapper, 'Expected result').setValue('Paid');
    await field(wrapper, 'Actual result').setValue('Error 500');
    await field(wrapper, 'Environment').setValue('1');
    await field(wrapper, 'Severity').setValue('0');
    await field(wrapper, 'Assigned to').setValue('5');
    await wrapper.get('form').trigger('submit');
    await flushPromises();

    expect(lastBody(mock, 'POST')).toMatchObject({
        title: 'Checkout fails', steps_to_reproduce: '1. Check out', expected_result: 'Paid',
        actual_result: 'Error 500', environment: 1, severity: 0, priority: 2, assigned_to: 5, test_case_results: [],
    });
    expect(lastBody(mock, 'POST')).not.toHaveProperty('status');
    expect(router.currentRoute.value.params.bugId).toBe('new');
});

test('a bug reported from a failed result starts with the test case', async () => {
    const mock = mockUrls({
        [`GET ${BUGS}`]: list(),
        [`GET ${RESULT}`]: result(),
        [`POST ${BUGS}`]: { status: 201, data: { id: 'new' } },
    });
    const { wrapper } = await mountPage(BugNew, '/product/p/bug/new?run=run&result=res');
    expect(wrapper.text()).toContain('Found while testing Check out:');
    expect((field(wrapper, 'Steps to reproduce').element as HTMLTextAreaElement).value).toBe(
        'Log in\n\n1. Add 50 items\n2. Check out'
    );
    expect((field(wrapper, 'Expected result').element as HTMLTextAreaElement).value).toBe('2. Paid');
    expect((field(wrapper, 'Actual result').element as HTMLTextAreaElement).value).toBe('Error 500');

    await field(wrapper, 'Title').setValue('Checkout fails');
    await field(wrapper, 'Environment').setValue('3');
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(lastBody(mock, 'POST')).toMatchObject({ environment: 3, test_case_results: ['res'] });
});

test('a read only user can not report a bug', async () => {
    mockUrls({ [`GET ${BUGS}`]: list(2) });
    const { wrapper } = await mountPage(BugNew, '/product/p/bug/new');
    expect(wrapper.find('form').exists()).toBe(false);
    expect(wrapper.text()).toContain("You don't have permission to report bugs here.");
});

test('the page shows the bug and where it was found', async () => {
    mockUrls({ [`GET ${BUGS}b12/`]: bug() });
    const { wrapper } = await mountPage(BugPage, '/product/p/bug/b12');
    expect(wrapper.get('h1').text()).toBe('Bug 12: Bug title 12');
    const details = wrapper.get('.details').text();
    for (const text of ['Triaged', 'Critical', 'Dana', 'Staging', 'Always', '1.2']) {
        expect(details).toContain(text);
    }
    expect(wrapper.text()).toContain('Error 500');
    const found = wrapper.findAll('tbody tr')[0]!;
    expect(found.findAll('td').map((cell) => cell.text())).toEqual(['Check out', '✕Failed', 'Sprint 1']);
    expect(found.get('a').attributes('href')).toBe('/product/p/test_run/run/result/res');
});

test.each([
    [1, [], false],
    [2, ['Edit details'], true],
    [4, ['Edit details', 'Delete'], true],
])('a bug at level %i', async (level, buttons, hasWorkflow) => {
    mockUrls({ [`GET ${BUGS}b12/`]: bug(level) });
    const { wrapper } = await mountPage(BugPage, '/product/p/bug/b12');
    expect(wrapper.findAll('button.text-button').map((item) => item.text())).toEqual(buttons);
    expect(wrapper.find('section form').exists()).toBe(hasWorkflow);
});

test('editing the details never sends the status', async () => {
    const mock = mockUrls({ [`GET ${BUGS}b12/`]: bug(), [`PATCH ${BUGS}b12/`]: bug(4, { title: 'Renamed' }) });
    const { wrapper } = await mountPage(BugPage, '/product/p/bug/b12');
    await click(wrapper, 'Edit details');
    await field(wrapper, 'Title').setValue('Renamed');
    await wrapper.get('form').trigger('submit');
    await flushPromises();

    const body = lastBody(mock, 'PATCH');
    expect(body).toMatchObject({ title: 'Renamed', assigned_to: 5, environment: 1 });
    for (const key of ['status', 'resolution', 'id', 'number', 'test_case_results']) {
        expect(body).not.toHaveProperty(key);
    }
    expect(wrapper.get('h1').text()).toBe('Bug 12: Renamed');
    expect(wrapper.text()).toContain('Your changes are saved.');
});

test('resolving a bug as a duplicate', async () => {
    const mock = mockUrls({
        [`GET ${BUGS}b12/`]: bug(),
        [`PATCH ${BUGS}b12/`]: bug(4, {
            status: 4, resolution: 1, duplicate_of: { id: 'b3', number: 3, title: 'Original' },
            resolved_at: '2027-01-02T11:00:00Z',
        }),
    });
    const { wrapper } = await mountPage(BugPage, '/product/p/bug/b12');
    expect(wrapper.find('section').text()).not.toContain('Resolution');

    await field(wrapper, 'Status').setValue('4');
    await field(wrapper, 'Resolution').setValue('1');
    await field(wrapper, 'Number of the original bug').setValue('3');
    await wrapper.get('section form').trigger('submit');
    await flushPromises();

    expect(lastBody(mock, 'PATCH')).toEqual({ status: 4, expected_status: 1, resolution: 1, duplicate_of: 3 });
    expect(wrapper.get('.details').text()).toContain('Bug 3: Original');
    expect(wrapper.text()).toContain('Resolved on');
});

test('a status somebody else changed first is explained', async () => {
    let saved = bug();
    mockUrls({
        [`GET ${BUGS}b12/`]: () => saved,
        [`PATCH ${BUGS}b12/`]: () => {
            saved = bug(4, { status: 2 });
            return { status: 409, data: { detail: 'changed' } };
        },
    });
    const { wrapper } = await mountPage(BugPage, '/product/p/bug/b12');
    await field(wrapper, 'Status').setValue('3');
    await wrapper.get('section form').trigger('submit');
    await flushPromises();

    expect(wrapper.get('[role="alert"]').text()).toContain('Somebody else changed the status of this bug.');
    expect(wrapper.get('.details').text()).toContain('In progress');
    expect((field(wrapper, 'Status').element as HTMLSelectElement).value).toBe('2');
});

test('delete a bug', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    mockUrls({ [`GET ${BUGS}b12/`]: bug(), [`DELETE ${BUGS}b12/`]: { status: 204 } });
    const { wrapper, router } = await mountPage(BugPage, '/product/p/bug/b12');
    await click(wrapper, 'Delete');
    expect(router.currentRoute.value.name).toBe('bugs');
});

test.each([
    [3, 4, true],
    [3, 2, false],
    [2, 4, false],
])('a result with status %i, for bug level %i, offers to report a bug: %s', async (status, bugLevel, offered) => {
    // The longer url first, as the answers are found by how the url starts
    mockUrls({ [`GET ${RESULT}`]: result({ status, bug_level: bugLevel }), 'GET product/p/test_run/run/': testRun });
    const { wrapper } = await mountPage(TestRunResult, '/product/p/test_run/run/result/res');
    const link = wrapper.findAll('a').find((item) => item.text() === 'Report a bug');
    expect(link?.attributes('href')).toBe(offered ? '/product/p/bug/new?run=run&result=res' : undefined);
});

test('a result lists its bugs', async () => {
    mockUrls({
        [`GET ${RESULT}`]: result({ bugs: [{ id: 'b12', product: 'p', number: 12, title: 'Checkout', status: 4, severity: 0 }] }),
        'GET product/p/test_run/run/': testRun,
    });
    const { wrapper } = await mountPage(TestRunResult, '/product/p/test_run/run/result/res');
    const item = wrapper.get('.bugs li');
    expect(item.text()).toBe('Bug 12: Checkout✓Resolved');
    expect(item.get('a').attributes('href')).toBe('/product/p/bug/b12');
});

test('a requirement lists the bugs of its test cases', async () => {
    mockUrls({
        'GET product/p/requirement/a/': {
            status: 200,
            data: {
                id: 'a', product: 'p', title: 'Pay', description: '', priority: 2, status: 2, created_by: 'tester',
                date_created: '2027-01-02T10:00:00Z', date_modified: '2027-01-02T10:00:00Z', product_title: 'Whelk',
                user_level: 1, coverage: { counts: {}, total: 0, finished: 0, progress: null, pass_rate: null },
                test_cases: [], bugs: [{ id: 'b12', product: 'p', number: 12, title: 'Checkout', status: 0, severity: 1 }],
            },
        },
    });
    const { wrapper } = await mountPage(RequirementPage, '/product/p/requirement/a');
    const rows = wrapper.findAll('tbody tr').map((item) => item.findAll('td').map((cell) => cell.text()));
    expect(rows).toEqual([['Bug 12: Checkout', '★New', 'Major']]);
});

test.each([403, 404])('a bug answering %i', async (status) => {
    mockUrls({ [`GET ${BUGS}b12/`]: { status } });
    const { wrapper } = await mountPage(BugPage, '/product/p/bug/b12');
    expect(wrapper.text()).toContain('Page not found');
});

test('logged out users go to the login page', async () => {
    mockUrls({ [`GET ${BUGS}`]: { status: 401 } });
    await mountPage(BugList, '/product/p/bug');
    expect(goToLogin).toHaveBeenCalled();
});
