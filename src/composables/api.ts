/** The answer of the api. The status is 0 when the server could not be reached. */
export interface ApiResponse<T> {
    status: number;
    data: T | null;
}

/** What the api answers with a 400 - the messages for each field */
export type FieldErrors = Record<string, string[]>;

export function getCsrfToken(): string {
    // The name has to be at the start or follow a "; ", otherwise "other_csrftoken=..." would match too
    return document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/)?.[1] ?? '';
}

/** Call the Bathynomus api. This never throws, so the caller only has to look at the status. */
export async function callApi<T>(path: string, method = 'GET', body?: unknown): Promise<ApiResponse<T>> {
    try {
        const response = await fetch(`/api/v1/${path}`, {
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
