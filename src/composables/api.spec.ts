import { afterEach, expect, test, vi } from 'vitest';
import { callApi, getCsrfToken } from '@/composables/api';
import { mockApi } from '@/testing';

afterEach(() => {
    document.cookie = 'csrftoken=; max-age=0';
    document.cookie = 'other_csrftoken=; max-age=0';
});

test('the csrf token is not mixed up with a cookie that has a similar name', () => {
    document.cookie = 'other_csrftoken=wrong';
    expect(getCsrfToken()).toBe('');
    document.cookie = 'csrftoken=right';
    expect(getCsrfToken()).toBe('right');
});

test('only a call that changes something sends the csrf token', async () => {
    document.cookie = 'csrftoken=token';
    const mock = mockApi({ status: 200, data: { id: 1 } });

    expect(await callApi('product/')).toEqual({ status: 200, data: { id: 1 } });
    expect(mock.mock.calls[0]![1]!.headers).not.toHaveProperty('X-CSRFToken');

    await callApi('product/', 'POST', { title: 'new' });
    expect(mock.mock.calls[1]![0]).toBe('/api/v1/product/');
    expect(mock.mock.calls[1]![1]).toMatchObject({
        method: 'POST',
        headers: { 'X-CSRFToken': 'token' },
        body: '{"title":"new"}',
    });
});

test('a failed connection and an answer that is not json do not throw', async () => {
    const mock = vi.spyOn(globalThis, 'fetch').mockRejectedValueOnce(new TypeError('offline'));
    expect(await callApi('product/')).toEqual({ status: 0, data: null });

    mock.mockResolvedValueOnce(new Response('<h1>Error</h1>', { status: 500, headers: { 'Content-Type': 'text/html' } }));
    expect(await callApi('product/')).toEqual({ status: 500, data: null });
});
