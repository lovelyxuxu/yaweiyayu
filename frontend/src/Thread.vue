<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, displayTime, errorText, type Post, type Reply } from './api'
import Composer from './Composer.vue'
import MediaList from './MediaList.vue'

interface ThreadPage { post: Post; replies: Reply[]; page: number; pages: number }

const route = useRoute()
const router = useRouter()
const thread = ref<ThreadPage>()
const loading = ref(true)
const busy = ref(false)
const error = ref('')
const postError = ref('')
const composer = ref<InstanceType<typeof Composer>>()
const replyHeading = ref<HTMLElement>()
const id = computed(() => String(route.params.id))
const page = computed(() => Math.max(1, Math.min(100000, parseInt(String(route.query.page), 10) || 1)))
let latest = 0

async function load(showLoading = true) {
  const request = ++latest
  if (showLoading) loading.value = true
  error.value = ''
  try {
    const result = await api<ThreadPage>(`/posts/${encodeURIComponent(id.value)}?page=${page.value}`)
    if (request === latest) thread.value = result
  } catch (failure) {
    if (request === latest) error.value = errorText(failure)
  } finally {
    if (request === latest) loading.value = false
  }
}

function toPage(next: number) {
  return router.replace({ name: 'thread', params: { id: id.value }, query: { page: next > 1 ? String(next) : undefined } })
}

async function submit(body: FormData) {
  busy.value = true
  postError.value = ''
  try {
    const result = await api<{ id: number; page: number }>(`/posts/${id.value}/replies`, { method: 'POST', body })
    composer.value?.clear()
    if (result.page !== page.value) await toPage(result.page)
    await load(false)
    await nextTick()
    const reply = document.getElementById(`reply-${result.id}`)
    ;(reply ?? replyHeading.value)?.scrollIntoView({ block: 'nearest', behavior: 'instant' })
  } catch (failure) {
    postError.value = errorText(failure)
  } finally {
    busy.value = false
  }
}

watch([id, page], () => load(), { immediate: true })
</script>

<template>
  <section class="detail-container">
    <RouterLink class="back-link" to="/forum">‹ 返回帖子</RouterLink>
    <div v-if="error" class="surface empty-card status-card" role="status">
      <h1>{{ error }}</h1><button class="secondary-button" type="button" @click="load()">重试</button>
    </div>
    <div v-else-if="loading && !thread" class="surface empty-card status-card" role="status">正在加载帖子…</div>
    <template v-else-if="thread">
      <article class="surface post-content">
        <div class="post-author">
          <span class="author-avatar" aria-hidden="true">{{ thread.post.author.slice(0, 1) }}</span>
          <div><strong>{{ thread.post.author }}</strong>
            <time :datetime="thread.post.created_at">{{ displayTime(thread.post.created_at) }}</time>
          </div>
        </div>
        <p v-if="thread.post.body" class="entry-body">{{ thread.post.body }}</p>
        <MediaList :items="thread.post.attachments" />
      </article>
      <section class="replies-section" aria-labelledby="reply-heading">
        <div class="stream-heading">
          <h1 id="reply-heading" ref="replyHeading">回复 <span class="reply-total">{{ thread.post.reply_count }}</span></h1>
          <a class="secondary-button" href="#reply-box">写回复</a>
        </div>
        <p v-if="!thread.replies.length" class="no-replies">还没有回复。</p>
        <div v-else class="surface reply-list" :aria-busy="loading">
          <article v-for="(reply, index) in thread.replies" :id="`reply-${reply.id}`" :key="reply.id" class="reply-entry">
            <div class="post-author">
              <span class="author-avatar reply-avatar" aria-hidden="true">{{ reply.author.slice(0, 1) }}</span>
              <div><strong>{{ reply.author }}</strong><span v-if="reply.is_owner && reply.author !== '楼主'" class="owner-mark">楼主</span>
                <time :datetime="reply.created_at">{{ displayTime(reply.created_at) }}</time>
              </div>
              <span class="floor-number">{{ (thread.page - 1) * 50 + index + 1 }} 楼</span>
            </div>
            <p v-if="reply.body" class="entry-body">{{ reply.body }}</p>
            <MediaList :items="reply.attachments" />
          </article>
        </div>
        <nav v-if="thread.pages > 1" class="pagination" aria-label="回复分页">
          <button class="secondary-button" type="button" :disabled="thread.page <= 1 || loading" @click="toPage(thread.page - 1)">上一页</button>
          <span>{{ thread.page }} / {{ thread.pages }}</span>
          <button class="secondary-button" type="button" :disabled="thread.page >= thread.pages || loading" @click="toPage(thread.page + 1)">下一页</button>
        </nav>
      </section>
      <div id="reply-box">
        <Composer ref="composer" title="写回复" submit-label="发布回复" :busy="busy" :error="postError" @submit="submit" />
      </div>
    </template>
  </section>
</template>
