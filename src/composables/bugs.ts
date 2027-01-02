import { callApi, type Page } from '@/composables/api';

/** The numbers are the enums in bug_enum.py of the backend */
export const BUG_STATUSES = [0, 1, 2, 3, 4, 5, 6];
export const TRIAGED = 1;
/** From this status on, a bug needs a resolution */
export const RESOLVED = 4;
export const RESOLUTIONS = [0, 1, 2, 3, 4];
export const DUPLICATE = 1;
export const SEVERITIES = [0, 1, 2, 3];
export const REPRODUCIBILITIES = [0, 1, 2, 3];
export const ENVIRONMENTS = [0, 1, 2, 3, 4];
export const BUG_TYPES = [0, 1, 2, 3, 4, 5];

export interface Assignee {
    id: number;
    name: string;
}

/** What the user fills in when reporting a bug, and changes with "Edit details" */
export interface BugContent {
    title: string;
    description: string;
    steps_to_reproduce: string;
    expected_result: string;
    actual_result: string;
    reproducibility: number;
    /** Empty until the user picks one, as there is no sensible default */
    environment: number | '';
    build_version: string;
    platform: string;
    bug_type: number;
    severity: number;
    priority: number;
    assigned_to: number | null;
    target_release: string;
    has_workaround: boolean;
    workaround: string;
}

/** What the user changes with "Change status" */
export interface BugWorkflow {
    status: number;
    resolution: number | null;
    /** The number of the bug this one is a duplicate of */
    duplicate_of: number | null;
    root_cause: string;
    fix_description: string;
    fix_link: string;
}

export interface BugRow {
    id: string;
    product: string;
    number: number;
    title: string;
    status: number;
    resolution: number | null;
    severity: number;
    priority: number;
    environment: number;
    assigned_to: number | null;
    assigned_to_name: string | null;
    date_created: string;
    date_modified: string;
}

export interface BugList extends Page<BugRow> {
    product: { id: string; title: string };
    assignees: Assignee[];
    user_level: number;
}

export interface FoundIn {
    id: string;
    status: number;
    executed_at: string | null;
    test_case: string;
    title: string;
    version_number: number;
    test_run: { id: string; title: string };
}

export interface Bug extends BugContent, Omit<BugWorkflow, 'duplicate_of'> {
    id: string;
    product: string;
    number: number;
    environment: number;
    assigned_to_name: string | null;
    duplicate_of: { id: string; number: number; title: string } | null;
    resolved_at: string | null;
    verified_by: string | null;
    verified_at: string | null;
    closed_at: string | null;
    created_by: string;
    date_created: string;
    date_modified: string;
    product_title: string;
    assignees: Assignee[];
    test_case_results: FoundIn[];
    user_level: number;
}

/** A bug as a requirement or a result shows it */
export interface BugLink {
    id: string;
    product: string;
    number: number;
    title: string;
    status: number;
    severity: number;
}

export const EMPTY_BUG: BugContent = {
    title: '',
    description: '',
    steps_to_reproduce: '',
    expected_result: '',
    actual_result: '',
    reproducibility: 3,
    environment: '',
    build_version: '',
    platform: '',
    bug_type: 0,
    severity: 2,
    priority: 2,
    assigned_to: null,
    target_release: '',
    has_workaround: false,
    workaround: '',
};

export function getBugsUrl(productId: string): string {
    return `product/${encodeURIComponent(productId)}/bug/`;
}

export function getBugUrl(productId: string, bugId: string): string {
    return `${getBugsUrl(productId)}${encodeURIComponent(bugId)}/`;
}

export interface BugFilters {
    search: string;
    status: string;
    severity: string;
    assigned_to: string;
}

export function getBugs(productId: string, filters: BugFilters, page: number) {
    const query = new URLSearchParams({ page: String(page) });
    for (const [key, value] of Object.entries(filters)) {
        if (value !== '') {
            query.set(key, value);
        }
    }
    return callApi<BugList>(`${getBugsUrl(productId)}?${query}`);
}
