import { createRouter, createWebHashHistory } from 'vue-router'
import { useUserStore } from '../store/user'

// 新增：导入音频分离页面组件（和AI音频分析页面保持一致的懒加载写法）
const AudioSeparate = () => import('../views/audio-separate.vue')
// 新增：导入AI音频分析页面组件
const AiAudioAnalysis = () => import('../views/AiAudioAnalysis.vue')
const Login = () => import('../views/login.vue')
const Register = () => import('../views/register.vue')
const Home = () => import('../views/home.vue')
const Items = () => import('../views/items.vue')
const ItemDetail = () => import('../views/item-detail.vue')
const Recommend = () => import('../views/recommend.vue')
const Forum = () => import('../views/forum.vue')
const ForumDetail = () => import('../views/forum-detail.vue')
const Collections = () => import('../views/collections.vue')
const Profile = () => import('../views/profile.vue')
const About = () => import('../views/about.vue')

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', name: 'home', component: Home }, // 首页：无需登录
    { path: '/login', name: 'login', component: Login, meta: { guestOnly: true } }, // 登录页：仅未登录可访问
    { path: '/register', name: 'register', component: Register, meta: { guestOnly: true } }, // 注册页：仅未登录可访问
    // 以下所有非首页的普通页面，均添加 requiresAuth: true
    { path: '/items', name: 'items', component: Items, meta: { requiresAuth: true } },
    { path: '/items/:id', name: 'item-detail', component: ItemDetail, props: true, meta: { requiresAuth: true } },
    { path: '/recommend', name: 'recommend', component: Recommend, meta: { requiresAuth: true } },
    { path: '/forum', name: 'forum', component: Forum, meta: { requiresAuth: true } },
    { path: '/forum/:id', name: 'forum-detail', component: ForumDetail, props: true, meta: { requiresAuth: true } },
    { path: '/collections', name: 'collections', component: Collections, meta: { requiresAuth: true } },
    { path: '/profile', name: 'profile', component: Profile, meta: { requiresAuth: true } },
    { path: '/about', name: 'about', component: About, meta: { requiresAuth: true } },
    // 新增：AI音频分析页面路由 → 移除 requiresAuth: true，改为无需登录
    { 
      path: '/ai-audio-analysis', 
      name: 'ai-audio-analysis', 
      component: AiAudioAnalysis 
      // 移除了 meta: { requiresAuth: true }，默认无需登录
    },
    // 新增：音频分离页面路由 → 移除 requiresAuth: true，改为无需登录
    { 
      path: '/audio-separate', 
      name: 'audio-separate', 
      component: AudioSeparate 
      // 移除了 meta: { requiresAuth: true }，默认无需登录
    },
    // 404重定向：放到最后，避免覆盖其他路由
    { path: '/:pathMatch(.*)*', redirect: '/' }
  ],
  scrollBehavior() { return { top: 0 } }
})

router.beforeEach((to, from, next) => {
  const user = useUserStore()
  if (to.meta.requiresAuth && !user.isAuthed) {
    // 未登录访问需授权页面 → 跳登录页，并记录原目标页
    next({ name: 'login', query: { redirect: to.fullPath } })
  } else if (to.meta.guestOnly && user.isAuthed) {
    // 已登录访问登录/注册页 → 跳首页
    next({ name: 'home' })
  } else {
    // 其他情况（首页/无需登录的页面/已登录访问授权页）→ 正常放行
    next()
  }
})

export default router