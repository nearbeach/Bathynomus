/** The answer of the api. The status is 0 when the server could not be reached. */
export interface ApiResponse<T> {
    status: number;
    data: T | null;
}

/** What the api answers with a 400 - the messages for each field */
export type FieldErrors = Record<string, string[]>;

/** One page of a list */
export interface Page<T> {
    count: number;
    results: T[];
}

export const API_URL = '/api/v1/';
export const PAGE_SIZE = 25;

/** The permission levels of Bathynomus */
export const EDIT_LEVEL = 2;
export const ADD_LEVEL = 3;
export const DELETE_LEVEL = 4;

export function getCsrfToken(): string {
    // The name has to be at the start or follow a "; ", otherwise "other_csrftoken=..." would match too
    return document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/)?.[1] ?? '';
}

/** Call the Bathynomus api. This never throws, so the caller only has to look at the status. */
export async function callApi<T>(path: string, method = 'GET', body?: unknown): Promise<ApiResponse<T>> {
    try {
        const response = await fetch(API_URL + path, {
            method,
            headers: {
                Accept: 'application/json',
                ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
                ...(method === 'GET' ? {} : { 'X-CSRFToken': getCsrfToken() }),
            },
            body: body === undefined ? undefined : JSON.stringify(body),
        });

        const isJson = response.headers.get('Content-Type')?.includes('json') ?? false;
        return { status: response.status, data: isJson ? await response.json() : null };
    } catch {
        return { status: 0, data: null };
    }
}
