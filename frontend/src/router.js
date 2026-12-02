import { createRouter, createWebHistory } from 'vue-router'

let appInstance = null

export function setAppInstance(app) {
  appInstance = app
}

const router = createRouter({
  history: createWebHistory(),
  scrollBehavior(to, from, saved) {
    return saved || { top: 0 }
  },
  routes: [
    { path: '/', component: () => import('./views/DiscoverView.vue'), meta: { title: '发现附近' } },
    { path: '/wallet', component: () => import('./views/WalletView.vue'), meta: { title: '我的券包' } },
    { path: '/coupons/:id', component: () => import('./views/CouponDetailView.vue'), meta: { title: '优惠券详情' } },
    {
      path: '/admin',
      component: () => import('./components/AdminLayout.vue'),
      beforeEnter: async () => {
        if (appInstance) {
          const { installAdminUI } = await import('./admin-ui')
          installAdminUI(appInstance)
        }
      },
      children: [
        { path: '', component: () => import('./views/admin/OverviewView.vue'), meta: { title: '管理概览' } },
        { path: 'coupons', component: () => import('./views/admin/CouponsView.vue'), meta: { title: '优惠券管理' } },
        { path: 'stores', component: () => import('./views/admin/StoresView.vue'), meta: { title: '门店管理' } },
        { path: 'products', component: () => import('./views/admin/ProductsView.vue'), meta: { title: '商品管理' } },
        { path: 'claims', component: () => import('./views/admin/ClaimsView.vue'), meta: { title: '领取记录' } },
      ],
    },
    { path: '/:pathMatch(.*)*', component: () => import('./views/NotFoundView.vue'), meta: { title: '页面未找到' } },
  ],
})

router.afterEach((to) => {
  document.title = `${to.meta.title || '好生活就在附近'} · 邻惠 Nearby Deals`
})

export default router
