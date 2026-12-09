<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { api, errorText, type Counts } from './api'
import BossFace from './BossFace.vue'

const counts = ref<Counts>()
const animation = ref<keyof Counts>()
const pending = ref(false)
const error = ref('')
let clear: ReturnType<typeof setTimeout> | undefined

async function loadCounts() {
  error.value = ''
  try { counts.value = await api<Counts>('/counter') }
  catch (failure) { error.value = errorText(failure) }
}

async function tap(action: keyof Counts) {
  if (pending.value || animation.value) return
  pending.value = true
  error.value = ''
  try {
    counts.value = await api<Counts>(`/counter/${action}`, { method: 'POST' })
    animation.value = action
    clear = setTimeout(() => { animation.value = undefined }, 440)
  } catch (failure) {
    error.value = errorText(failure)
  } finally {
    pending.value = false
  }
}

onMounted(loadCounts)
onBeforeUnmount(() => { if (clear) clearTimeout(clear) })
</script>

<template>
  <aside class="egg-card" aria-labelledby="egg-title">
    <div class="egg-copy">
      <h2 id="egg-title">亚子彩蛋</h2>
      <p>点一下脑袋试试看。</p>
    </div>
    <div class="egg-stage" :data-animation="animation">
      <span class="egg-spark spark-one" aria-hidden="true">✦</span>
      <span class="egg-spark spark-two" aria-hidden="true">✧</span>
      <button class="egg-boss" type="button" aria-label="踢一脚" :disabled="pending || !!animation" @click="tap('kicks')"><BossFace /></button>
      <span class="egg-shadow" aria-hidden="true"></span>
    </div>
    <div v-if="counts" class="egg-actions">
      <button type="button" :disabled="pending || !!animation" @click="tap('kicks')">
        <span>踢一脚</span><strong>{{ counts.kicks }}</strong>
      </button>
      <button type="button" :disabled="pending || !!animation" @click="tap('stomps')">
        <span>踩一下</span><strong>{{ counts.stomps }}</strong>
      </button>
    </div>
    <p v-if="error" class="inline-error" role="status">{{ error }}</p>
  </aside>
</template>
