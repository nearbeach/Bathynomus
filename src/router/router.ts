import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router';
import AccountPage from '@/pages/AccountPage.vue';
import BugList from '@/pages/BugList.vue';
import BugNew from '@/pages/BugNew.vue';
import BugPage from '@/pages/BugPage.vue';
import NotFound from '@/pages/NotFound.vue';
import ProductList from '@/pages/ProductList.vue';
import ProductNew from '@/pages/ProductNew.vue';
import ProductPage from '@/pages/ProductPage.vue';
import RequirementList from '@/pages/RequirementList.vue';
import RequirementNew from '@/pages/RequirementNew.vue';
import RequirementPage from '@/pages/RequirementPage.vue';
import TestCaseList from '@/pages/TestCaseList.vue';
import TestCaseNew from '@/pages/TestCaseNew.vue';
import TestCasePage from '@/pages/TestCasePage.vue';
import TestCaseVersion from '@/pages/TestCaseVersion.vue';
import TestRunList from '@/pages/TestRunList.vue';
import TestRunNew from '@/pages/TestRunNew.vue';
import TestRunPage from '@/pages/TestRunPage.vue';
import TestRunReport from '@/pages/TestRunReport.vue';
import TestRunResult from '@/pages/TestRunResult.vue';

export const routes: RouteRecordRaw[] = [
    { path: '/', redirect: { name: 'products' } },
    { path: '/account', name: 'account', component: AccountPage },
    { path: '/product', name: 'products', component: ProductList },
    { path: '/product/new', name: 'new-product', component: ProductNew },
    { path: '/product/:id', name: 'product', component: ProductPage, props: true },
    { path: '/product/:id/requirement', name: 'requirements', component: RequirementList, props: true },
    { path: '/product/:id/requirement/new', name: 'new-requirement', component: RequirementNew, props: true },
    {
        path: '/product/:id/requirement/:requirementId',
        name: 'requirement',
        component: RequirementPage,
        props: true,
    },
    { path: '/product/:id/bug', name: 'bugs', component: BugList, props: true },
    { path: '/product/:id/bug/new', name: 'new-bug', component: BugNew, props: true },
    { path: '/product/:id/bug/:bugId', name: 'bug', component: BugPage, props: true },
    { path: '/product/:id/test_case', name: 'test-cases', component: TestCaseList, props: true },
    { path: '/product/:id/test_case/new', name: 'new-test-case', component: TestCaseNew, props: true },
    { path: '/test_case/:id', name: 'test-case', component: TestCasePage, props: true },
    {
        path: '/test_case/:id/version/:versionId',
        name: 'test-case-version',
        component: TestCaseVersion,
        props: true,
    },
    { path: '/product/:id/test_run', name: 'test-runs', component: TestRunList, props: true },
    { path: '/product/:id/test_run/new', name: 'new-test-run', component: TestRunNew, props: true },
    { path: '/product/:id/test_run/:runId', name: 'test-run', component: TestRunPage, props: true },
    { path: '/product/:id/test_run/:runId/report', name: 'test-run-report', component: TestRunReport, props: true },
    {
        path: '/product/:id/test_run/:runId/result/:resultId',
        name: 'test-run-result',
        component: TestRunResult,
        props: true,
    },
    { path: '/:path(.*)*', name: 'not-found', component: NotFound },
];

export default createRouter({
    history: createWebHistory(),
    routes,
    // A new page starts at the top, and going back returns to where the user was
    scrollBehavior: (to, from, savedPosition) => savedPosition ?? (to.path === from.path ? false : { top: 0 }),
});
