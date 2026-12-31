/** Full page loads, for moving between the login page and the application */
export function goTo(url: string): void {
    window.location.assign(url);
}

/** Send the user to the login page, and bring them back here afterwards */
export function goToLogin(): void {
    const { pathname, search } = window.location;
    goTo(`/login/?next=${encodeURIComponent(pathname + search)}`);
}

/**
 * Where to go after logging in. "next" comes from the address bar, so it could be another site, a "javascript:"
 * address, or something like "/\t/example.com" that browsers read as "//example.com". Only paths on this site are
 * used.
 */
export function getSafeNextUrl(next: string | null): string {
    if (!next?.startsWith('/')) {
        return '/';
    }

    try {
        const url = new URL(next, window.location.origin);
        return url.origin === window.location.origin ? url.pathname + url.search + url.hash : '/';
    } catch {
        return '/';
    }
}
