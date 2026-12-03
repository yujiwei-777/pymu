import { createRouter, createWebHashHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const Login = () => import('@/pages/auth/login.vue')
const MainLayout = () => import('@/layouts/main-layout.vue')
const Dashboard = () => import('@/pages/dashboard/index.vue')

// Users
const UserList = () => import('@/pages/users/user-list.vue')
const UserForm = () => import('@/pages/users/user-form.vue')
const UserDetail = () => import('@/pages/users/user-detail.vue')

// Categories
const CategoryList = () => import('@/pages/categories/category-list.vue')
const CategoryForm = () => import('@/pages/categories/category-form.vue')

// Items
const ItemList = () => import('@/pages/items/item-list.vue')
const ItemForm = () => import('@/pages/items/item-form.vue')
const ItemDetail = () => import('@/pages/items/item-detail.vue')

// Comments
const CommentList = () => import('@/pages/comments/comment-list.vue')
const CommentDetail = () => import('@/pages/comments/comment-detail.vue')

// Forum
const ForumPosts = () => import('@/pages/forum/post-list.vue')
const ForumPostDetail = () => import('@/pages/forum/post-detail.vue')

// Banners
const BannerList = () => import('@/pages/banners/banner-list.vue')
const BannerForm = () => import('@/pages/banners/banner-form.vue')

// System Configs
const ConfigList = () => import('@/pages/configs/config-list.vue')
const ConfigForm = () => import('@/pages/configs/config-form.vue')

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', redirect: '/login' },
    { path: '/login', name: 'login', component: Login },
    {
      path: '/app',
      component: MainLayout,
      meta: { requiresAuth: true },
      children: [
        { path: '', redirect: '/app/dashboard' },
        { path: 'dashboard', name: 'dashboard', component: Dashboard, meta: { requiresAuth: true } },
        // users
        { path: 'users', name: 'users', component: UserList, meta: { requiresAuth: true } },
        { path: 'users/create', name: 'user-create', component: UserForm, meta: { requiresAuth: true } },
        { path: 'users/:id', name: 'user-detail', component: UserDetail, meta: { requiresAuth: true } },
        { path: 'users/:id/edit', name: 'user-edit', component: UserForm, meta: { requiresAuth: true } },
        // categories
        { path: 'categories', name: 'categories', component: CategoryList, meta: { requiresAuth: true } },
        { path: 'categories/create', name: 'category-create', component: CategoryForm, meta: { requiresAuth: true } },
        { path: 'categories/:id/edit', name: 'category-edit', component: CategoryForm, meta: { requiresAuth: true } },
        // items
        { path: 'items', name: 'items', component: ItemList, meta: { requiresAuth: true } },
        { path: 'items/create', name: 'item-create', component: ItemForm, meta: { requiresAuth: true } },
        { path: 'items/:id', name: 'item-detail', component: ItemDetail, meta: { requiresAuth: true } },
        { path: 'items/:id/edit', name: 'item-edit', component: ItemForm, meta: { requiresAuth: true } },
        // comments
        { path: 'comments', name: 'comments', component: CommentList, meta: { requiresAuth: true } },
        { path: 'comments/:id', name: 'comment-detail', component: CommentDetail, meta: { requiresAuth: true } },
        // forum
        { path: 'forum/posts', name: 'forum-posts', component: ForumPosts, meta: { requiresAuth: true } },
        { path: 'forum/posts/:id', name: 'forum-post-detail', component: ForumPostDetail, meta: { requiresAuth: true } },
        // banners
        { path: 'banners', name: 'banners', component: BannerList, meta: { requiresAuth: true } },
        { path: 'banners/create', name: 'banner-create', component: BannerForm, meta: { requiresAuth: true } },
        { path: 'banners/:id/edit', name: 'banner-edit', component: BannerForm, meta: { requiresAuth: true } },
        // system configs
        { path: 'configs', name: 'configs', component: ConfigList, meta: { requiresAuth: true } },
        { path: 'configs/create', name: 'config-create', component: ConfigForm, meta: { requiresAuth: true } },
        { path: 'configs/:id/edit', name: 'config-edit', component: ConfigForm, meta: { requiresAuth: true } },
      ]
    },
    { path: '/:pathMatch(.*)*', redirect: '/login' },
  ]
})

router.beforeEach((to, from, next) => {
  const auth = useAuthStore()
  if (to.matched.some(r => r.meta.requiresAuth)) {
    if (!auth.token) {
      next({ name: 'login', query: { redirect: to.fullPath } })
    } else {
      next()
    }
  } else {
    if (to.name === 'login' && auth.token) {
      next({ path: '/app/dashboard' })
    } else {
      next()
    }
  }
})

export default router

