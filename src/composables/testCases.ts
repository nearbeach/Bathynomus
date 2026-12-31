import { callApi, type Page } from '@/composables/api';

export interface Folder {
    id: string;
    product: string;
    folder_name: string;
    parent_folder: string | null;
}

export interface FolderList {
    product: { id: string; title: string };
    user_level: number;
    results: Folder[];
}

/** A folder in the order of the tree, with how deep it is and its full name, e.g. "Login / Errors" */
export interface FolderRow extends Folder {
    depth: number;
    path: string;
}

export interface Step {
    action: string;
    expected_result: string;
}

/** What the user fills in for a test case */
export interface TestCaseContent {
    title: string;
    preconditions: string;
    priority: number;
    automation_status: number;
    steps: Step[];
}

export interface VersionSummary {
    id: string;
    version_number: number;
    title: string;
    change_note: string;
    created_by: string;
    date_created: string;
}

export type Version = VersionSummary & TestCaseContent;

export interface TestCase {
    id: string;
    product: string;
    folder: string;
    current_version: Version;
    user_level: number;
}

export interface TestCaseRow {
    id: string;
    folder: string;
    title: string;
    priority: number;
    automation_status: number;
    version_number: number;
}

export const PRIORITIES = [0, 1, 2, 3, 4];
export const AUTOMATION_STATUSES = [0, 1];

export function getFolders(productId: string) {
    return callApi<FolderList>(`folder/?${new URLSearchParams({ product: productId })}`);
}

export function getTestCases(productId: string, folder: string, search: string, page: number) {
    const query = new URLSearchParams({ product: productId, page: String(page) });
    if (folder !== '') {
        query.set('folder', folder);
    }
    if (search !== '') {
        query.set('search', search);
    }
    return callApi<Page<TestCaseRow>>(`test_case/?${query}`);
}

export function getTestCaseUrl(id: string): string {
    return `test_case/${encodeURIComponent(id)}/`;
}

/** Put the folders in the order of the tree. The api sorts them by name already. */
export function sortFolders(folders: Folder[]): FolderRow[] {
    const addChildren = (parent: string | null, depth: number, path: string): FolderRow[] =>
        folders
            .filter((folder) => folder.parent_folder === parent)
            .flatMap((folder) => {
                const row = { ...folder, depth, path: path + folder.folder_name };
                return [row, ...addChildren(folder.id, depth + 1, `${row.path} / `)];
            });

    return addChildren(null, 0, '');
}

/** The folders that a folder can be moved into, which is everything but itself and what is inside it */
export function getPossibleParents(rows: FolderRow[], id: string): FolderRow[] {
    const start = rows.findIndex((row) => row.id === id);
    if (start === -1) {
        return rows;
    }

    const next = rows.findIndex((row, index) => index > start && row.depth <= rows[start]!.depth);
    return [...rows.slice(0, start), ...(next === -1 ? [] : rows.slice(next))];
}
