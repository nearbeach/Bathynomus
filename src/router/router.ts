import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router';
import NotFound from '@/pages/NotFound.vue';
import ProductList from '@/pages/ProductList.vue';
import ProductNew from '@/pages/ProductNew.vue';
import ProductPage from '@/pages/ProductPage.vue';

export const routes: RouteRecordRaw[] = [
    { path: '/', redirect: { name: 'products' } },
    { path: '/product', name: 'products', component: ProductList },
    { path: '/product/new', name: 'new-product', component: ProductNew },
    { path: '/product/:id', name: 'product', component: ProductPage, props: true },
    { path: '/:path(.*)*', name: 'not-found', component: NotFound },
];

export default createRouter({ history: createWebHistory(), routes });
