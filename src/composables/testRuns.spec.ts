import { expect, test } from 'vitest';
import { getNextOpen, getTestCaseTree, type ResultRow } from '@/composables/testRuns';
import { mockApi } from '@/testing';

const results = (...statuses: number[]) => statuses.map((status, id) => ({ id: String(id), status }) as ResultRow);

test.each([
    ['the first open one', [2, 0, 0], undefined, '1'],
    ['in progress still needs a result', [2, 1, 0], undefined, '1'],
    ['the one after this', [0, 0, 0], '1', '2'],
    ['back to the top', [0, 3, 2], '2', '0'],
    ['never the same one', [2, 1, 2], '1', undefined],
    ['nothing left', [2, 3, 4, 5], undefined, undefined],
    ['nothing at all', [], undefined, undefined],
])('next test case: %s', (_, statuses, current, expected) => {
    expect(getNextOpen(results(...statuses), current)?.id).toBe(expected);
});

test('every page of test cases is loaded', async () => {
    const folders = { product: {}, user_level: 1, results: [{ id: 'f', folder_name: 'F', parent_folder: null }] };
    const mock = mockApi(
        { status: 200, data: folders },
        { status: 200, data: { count: 3, results: [{ id: 'a', folder: 'f' }, { id: 'b', folder: 'f' }] } },
        { status: 200, data: { count: 3, results: [{ id: 'c', folder: 'f' }] } }
    );
    const tree = await getTestCaseTree('p');
    expect(tree.folders[0]!.testCases.map((testCase) => testCase.id)).toEqual(['a', 'b', 'c']);
    expect(mock).toHaveBeenCalledTimes(3);
});

test('no test cases, and no access', async () => {
    mockApi(
        { status: 200, data: { product: {}, user_level: 1, results: [] } },
        { status: 200, data: { count: 0, results: [] } }
    );
    expect(await getTestCaseTree('p')).toEqual({ status: 200, folders: [] });
    mockApi({ status: 403, data: {} });
    expect(await getTestCaseTree('p')).toEqual({ status: 403, folders: [] });
});
