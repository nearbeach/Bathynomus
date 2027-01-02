import { callApi, type Page } from '@/composables/api';
import type { BugLink } from '@/composables/bugs';
import { getFolders, sortFolders, type FolderRow, type TestCaseRow, type Version } from '@/composables/testCases';

/** The numbers are the TestRunStatus of the backend */
export const IN_PROGRESS = 1;
export const FAILED = 3;
export const STATUSES = [0, 1, 2, 3, 4, 5];
/** The order in the progress bar. What has not been run is the empty part of the bar */
export const BAR_STATUSES = [2, 3, 4, 5, 1];

export interface Summary {
    counts: Record<string, number>;
    total: number;
    finished: number;
    /** Percentages, or null when there is nothing to take a percentage of */
    progress: number | null;
    pass_rate: number | null;
}

export interface TestRunRow {
    id: string;
    product: string;
    title: string;
    description: string;
    created_by: string;
    date_created: string;
    summary: Summary;
}

export interface TestRunList extends Page<TestRunRow> {
    product: { id: string; title: string };
    user_level: number;
}

interface Execution {
    status: number;
    notes: string;
    executed_by: string | null;
    executed_at: string | null;
}

export interface ResultRow extends Execution {
    id: string;
    title: string;
    priority: number;
    automation_status: number;
    version_number: number;
}

export interface TestRun extends TestRunRow {
    product_title: string;
    results: ResultRow[];
    user_level: number;
}

export interface Result extends Execution {
    id: string;
    test_run: string;
    test_case_version: Version;
    can_write_notes: boolean;
    /** The bugs found in this result, and what the user can do with bugs in this product */
    bugs: BugLink[];
    bug_level: number;
    user_level: number;
}

export function getTestRunsUrl(productId: string): string {
    return `product/${encodeURIComponent(productId)}/test_run/`;
}

export function getTestRunUrl(productId: string, runId: string): string {
    return `${getTestRunsUrl(productId)}${encodeURIComponent(runId)}/`;
}

export function getResultUrl(productId: string, runId: string, resultId: string): string {
    return `${getTestRunUrl(productId, runId)}test_case_result/${encodeURIComponent(resultId)}/`;
}

export function isFinished(result: { status: number }): boolean {
    return result.status > IN_PROGRESS;
}

/** The first test case after this one that still needs a result, starting over at the top when it gets to the end */
export function getNextOpen(results: ResultRow[], currentId?: string): ResultRow | undefined {
    const start = results.findIndex((result) => result.id === currentId) + 1;
    return [...results.slice(start), ...results.slice(0, start)].find(
        (result) => !isFinished(result) && result.id !== currentId
    );
}

export interface PickerFolder extends FolderRow {
    testCases: TestCaseRow[];
}

/** Get every folder of a product with the test cases inside, to pick from. The api has at most 1000 on a page */
export async function getTestCaseTree(productId: string): Promise<{ status: number; folders: PickerFolder[] }> {
    const { status, data } = await getFolders(productId);
    if (status !== 200 || data === null) {
        return { status, folders: [] };
    }

    const testCases: TestCaseRow[] = [];
    for (let page = 1, count = 1; testCases.length < count; page++) {
        const query = new URLSearchParams({ product: productId, page: String(page), page_size: '1000' });
        const answer = await callApi<Page<TestCaseRow>>(`test_case/?${query}`);
        // The page is past the end, as test cases were deleted in the meantime
        if (answer.status === 404 && page > 1) {
            break;
        }
        if (answer.status !== 200 || answer.data === null) {
            return { status: answer.status, folders: [] };
        }
        testCases.push(...answer.data.results);
        count = answer.data.results.length === 0 ? 0 : answer.data.count;
    }

    return {
        status,
        folders: sortFolders(data.results).map((folder) => ({
            ...folder,
            testCases: testCases.filter((testCase) => testCase.folder === folder.id),
        })),
    };
}
