import { callApi } from '@/composables/api';

export interface Product {
    id: string;
    title: string;
    description: string;
    date_created: string;
    date_modified: string;
}

/** A single product also says what the user can do with it */
export interface ProductDetails extends Product {
    user_level: number;
}

export interface ProductList {
    count: number;
    results: Product[];
}

export const EDIT_LEVEL = 2;
export const PAGE_SIZE = 25;

export function getProducts(search: string, page: number) {
    const query = new URLSearchParams({ page: String(page) });
    if (search !== '') {
        query.set('search', search);
    }
    return callApi<ProductList>(`product/?${query}`);
}

export function getProduct(id: string) {
    return callApi<ProductDetails>(`product/${encodeURIComponent(id)}/`);
}
