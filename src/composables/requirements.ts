import { callApi, type Page } from '@/composables/api';
import type { BugLink } from '@/composables/bugs';
import type { Summary } from '@/composables/testRuns';

/** The numbers are the RequirementStatus of the backend */
export const REQUIREMENT_STATUSES = [0, 1, 2, 3, 4, 5];

/** What the user fills in for a requirement */
export interface RequirementContent {
    title: string;
    description: string;
    priority: number;
    status: number;
}

export interface RequirementRow extends RequirementContent {
    id: string;
    product: string;
    created_by: string;
    date_created: string;
    date_modified: string;
    /** The last result of each test case that covers the requirement. Not run when there is none */
    coverage: Summary;
}

export interface RequirementList extends Page<RequirementRow> {
    product: { id: string; title: string };
    user_level: number;
}

export interface LastResult {
    id: string;
    status: number;
    executed_by: string | null;
    executed_at: string;
    version_number: number;
    test_run: { id: string; product: string; title: string };
}

export interface CoveringTestCase {
    id: string;
    title: string;
    priority: number;
    automation_status: number;
    version_number: number;
    last_result: LastResult | null;
}

export interface Requirement extends RequirementRow {
    product_title: string;
    test_cases: CoveringTestCase[];
    /** The bugs found in the results of those test cases, from the products where the user can read bugs */
    bugs: BugLink[];
    user_level: number;
}

export function getRequirementsUrl(productId: string): string {
    return `product/${encodeURIComponent(productId)}/requirement/`;
}

export function getRequirementUrl(productId: string, requirementId: string): string {
    return `${getRequirementsUrl(productId)}${encodeURIComponent(requirementId)}/`;
}

export function getRequirements(productId: string, search: string, status: string, page: number) {
    const query = new URLSearchParams({ page: String(page) });
    if (search !== '') {
        query.set('search', search);
    }
    if (status !== '') {
        query.set('status', status);
    }
    return callApi<RequirementList>(`${getRequirementsUrl(productId)}?${query}`);
}
