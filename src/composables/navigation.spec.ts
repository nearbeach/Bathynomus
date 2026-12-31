import { expect, test } from 'vitest';
import { getSafeNextUrl } from '@/composables/navigation';

test.each([
    ['/product/1?page=2#top', '/product/1?page=2#top'],
    [null, '/'],
    ['', '/'],
    ['product', '/'],
    ['https://example.com', '/'],
    ['//example.com', '/'],
    ['/\t/example.com', '/'],
    ['/\\example.com', '/'],
    ['javascript:alert(1)', '/'],
])('after logging in, %j goes to %j', (next, expected) => {
    expect(getSafeNextUrl(next)).toBe(expected);
});
