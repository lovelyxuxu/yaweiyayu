<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, displayTime, errorText, type Post } from './api'
import EasterEgg from './EasterEgg.vue'

const route = useRoute()
const router = useRouter()
const posts = ref<Post[]>([])
const more = ref(false)
const busy = ref(true)
const error = ref('')
const keyword = computed(() => typeof route.query.q === 'string' ? route.query.q : '')
const order = computed(() => route.query.order === 'new' ? 'new' : 'active')
const page = computed(() => Math.max(1, Math.min(10000, Number.parseInt(String(route.query.page), 10) || 1)))
let latest = 0
const mediaLabels = { image: '图片', audio: '音频', video: '视频' }

async function load() {
  const request = ++latest
  busy.value = true
  error.value = ''
  const params = new URLSearchParams({ q: keyword.value, order: order.value, page: String(page.value) })
  try {
    const result = await api<{ posts: Post[]; has_more: boolean }>(`/posts?${params}`)
    if (request !== latest) return
    posts.value = result.posts
    more.value = result.has_more
  } catch (failure) {
    if (request === latest) error.value = errorText(failure)
  } finally {
    if (request === latest) busy.value = false
  }
}

function change(nextOrder: string, nextPage = 1) {
  void router.push({ name: 'forum', query: {
    q: keyword.value || undefined,
    order: nextOrder === 'new' ? 'new' : undefined,
    page: nextPage === 1 ? undefined : String(nextPage),
  } })
}

watch([keyword, order, page], load, { immediate: true })
</script>

<template>
  <div class="forum-grid">
    <section class="forum-stream" aria-labelledby="post-list-heading">
      <div class="stream-heading">
        <h1 id="post-list-heading">{{ keyword ? '搜索结果' : '帖子' }}</h1>
        <div class="segmented" aria-label="排序">
          <button type="button" :aria-pressed="order === 'active'" @click="change('active')">最新回复</button>
          <button type="button" :aria-pressed="order === 'new'" @click="change('new')">最新发布</button>
        </div>
      </div>
      <p v-if="keyword" class="search-keyword">关键词「{{ keyword }}」</p>
      <div v-if="error" class="surface empty-card status-card" role="status">
        <h2>{{ error }}</h2><button class="secondary-button" type="button" @click="load">重试</button>
      </div>
      <div v-else-if="busy" class="surface empty-card status-card" role="status">正在加载帖子…</div>
      <div v-else-if="!posts.length" class="surface empty-card">
        <span class="empty-icon" aria-hidden="true">“</span>
        <h2>{{ keyword ? '没有找到相关帖子' : '还没有帖子' }}</h2>
        <RouterLink v-if="keyword" class="secondary-button" to="/forum">查看全部帖子</RouterLink>
        <RouterLink v-else class="primary-button" to="/posts/new">发第一帖</RouterLink>
      </div>
      <div v-else class="surface thread-list">
        <RouterLink v-for="post in posts" :key="post.id" :to="`/posts/${post.id}`" class="thread-row">
          <span class="author-avatar" aria-hidden="true">{{ post.author.slice(0, 1) }}</span>
          <div class="thread-summary">
            <p class="thread-subject">{{ post.body || post.attachments.map((item) => mediaLabels[item.kind]).join(' · ') }}</p>
            <div class="entry-meta">
              <span>{{ post.author }}</span>
              <template v-if="post.body">
                <span v-for="kind in new Set(post.attachments.map((item) => item.kind))" :key="kind" class="media-type">
                  {{ mediaLabels[kind] }}
                </span>
              </template>
            </div>
          </div>
          <div class="thread-activity">
            <strong>{{ post.reply_count }} 回复</strong>
            <time :datetime="post.active_at">{{ displayTime(post.active_at) }}</time>
          </div>
        </RouterLink>
      </div>
      <nav v-if="!busy && (page > 1 || more)" class="pagination" aria-label="帖子分页">
        <button class="secondary-button" type="button" :disabled="page === 1" @click="change(order, page - 1)">上一页</button>
        <span>第 {{ page }} 页</span>
        <button class="secondary-button" type="button" :disabled="!more" @click="change(order, page + 1)">下一页</button>
      </nav>
    </section>
    <EasterEgg />
  </div>
</template>
