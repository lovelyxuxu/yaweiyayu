<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const query = ref('')
watch(() => route.query.q, (value) => { query.value = typeof value === 'string' ? value : '' }, { immediate: true })

function search() {
  const keyword = query.value.trim()
  void router.push({ name: 'forum', query: keyword ? { q: keyword } : {} })
}
</script>

<template>
  <div class="forum-shell">
    <header class="site-header">
      <div class="site-header-content">
        <RouterLink class="wordmark" to="/forum" aria-label="亚为亚语首页">
          <span class="wordmark-icon" aria-hidden="true">“</span>
          <span>亚为亚语</span>
        </RouterLink>
        <form class="search-form" role="search" @submit.prevent="search">
          <span class="search-icon" aria-hidden="true"></span>
          <input v-model="query" type="search" maxlength="100" aria-label="搜索帖子和回复" placeholder="搜索帖子和回复">
          <button v-if="query.trim()" class="search-submit" type="submit">搜索</button>
        </form>
        <RouterLink class="primary-button nav-create" to="/posts/new"><span aria-hidden="true">＋</span> 发帖</RouterLink>
      </div>
    </header>
    <main class="forum-container">
      <RouterView />
    </main>
  </div>
</template>
