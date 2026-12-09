import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import { api } from './api'
import App from './App.vue'
import Gate from './Gate.vue'
import Forum from './Forum.vue'
import ForumList from './ForumList.vue'
import CreatePost from './CreatePost.vue'
import Thread from './Thread.vue'
import './style.css'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'gate', component: Gate },
    {
      path: '/', component: Forum, meta: { protected: true },
      children: [
        { path: 'forum', name: 'forum', component: ForumList },
        { path: 'posts/new', name: 'create-post', component: CreatePost },
        { path: 'posts/:id', name: 'thread', component: Thread },
      ],
    },
    { path: '/:fallback(.*)', redirect: '/' },
  ],
  scrollBehavior(to, from, saved) {
    if (saved) return saved
    if (to.path !== from.path) return { top: 0 }
  },
})

router.beforeEach(async (to) => {
  if (!to.meta.protected) return true
  try {
    const { authorized } = await api<{ authorized: boolean }>('/session')
    if (authorized) return true
  } catch {
    // The entrance can display a retry action when the backend is unreachable.
  }
  return { name: 'gate', query: { next: to.fullPath } }
})

window.addEventListener('forum-access-expired', () => {
  const current = router.currentRoute.value
  if (current.meta.protected) void router.replace({ name: 'gate', query: { next: current.fullPath } })
})

createApp(App).use(router).mount('#app')
