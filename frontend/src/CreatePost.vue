<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, errorText } from './api'
import Composer from './Composer.vue'

const router = useRouter()
const composer = ref<InstanceType<typeof Composer>>()
const busy = ref(false)
const error = ref('')

async function submit(body: FormData) {
  busy.value = true
  error.value = ''
  try {
    const { id } = await api<{ id: string }>('/posts', { method: 'POST', body })
    composer.value?.clear()
    await router.replace(`/posts/${id}`)
  } catch (failure) {
    error.value = errorText(failure)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="detail-container">
    <RouterLink class="back-link" to="/forum">‹ 返回帖子</RouterLink>
    <h1 class="page-title">发帖</h1>
    <Composer ref="composer" title="正文" submit-label="发布帖子" :busy="busy" :error="error" @submit="submit" />
  </section>
</template>
