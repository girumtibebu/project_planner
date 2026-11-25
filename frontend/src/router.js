import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'home', component: () => import('./pages/Home.vue') },
  { path: '/library', name: 'library', component: () => import('./pages/Library.vue') },
  { path: '/app-settings', name: 'app-settings', component: () => import('./pages/AppSettings.vue') },
  { path: '/:project', redirect: (to) => ({ name: 'overview', params: to.params }) },
  { path: '/:project/overview', name: 'overview', component: () => import('./pages/Overview.vue') },
  { path: '/:project/items', name: 'items', component: () => import('./pages/WorkItems.vue') },
  { path: '/:project/new-work-item', name: 'new-work-item', component: () => import('./pages/NewWorkItem.vue') },
  { path: '/:project/types/:type', name: 'type', component: () => import('./pages/WorkItems.vue') },
  { path: '/:project/item/:id', name: 'item', component: () => import('./pages/ItemPage.vue') },
  { path: '/:project/pages/:page?', name: 'pages', component: () => import('./pages/Pages.vue') },
  { path: '/:project/settings', name: 'settings', component: () => import('./pages/Settings.vue') },
  { path: '/:project/datasheets/:name?', name: 'datasheets', component: () => import('./pages/Datasheets.vue') },
  { path: '/:project/schedule', name: 'schedule', component: () => import('./pages/Schedule.vue') },
]

export default createRouter({ history: createWebHistory('/project-planner'), routes })
