<script setup lang="ts">
import { computed, ref } from 'vue'

const props = defineProps<{ title: string; submitLabel: string; busy?: boolean; error?: string }>()
const emit = defineEmits<{ submit: [payload: FormData] }>()
const body = ref('')
const nickname = ref(localStorage.getItem('forum-display-name')?.slice(0, 24) ?? '')
const files = ref<File[]>([])
const fileError = ref('')
const upload = ref<HTMLInputElement>()
const canSubmit = computed(() => !!body.value.trim() || files.value.length > 0)

function attach(event: Event) {
  const input = event.target as HTMLInputElement
  fileError.value = ''
  for (const file of Array.from(input.files ?? [])) {
    if (files.value.some((item) => item.name === file.name && item.size === file.size && item.lastModified === file.lastModified)) continue
    if (files.value.length >= 3) {
      fileError.value = '最多上传 3 个附件。'
      break
    }
    if (!/\.(png|jpe?g|gif|webp|mp3|wav|ogg|m4a|mp4|webm)$/i.test(file.name) || !file.size || file.size > 24 * 1024 * 1024) {
      fileError.value = '请选择支持的文件格式，每个文件不超过 24 MB。'
      continue
    }
    files.value.push(file)
  }
  input.value = ''
}

function submit() {
  if (!canSubmit.value || props.busy) return
  const data = new FormData()
  data.append('body', body.value.trim())
  data.append('nickname', nickname.value.trim())
  files.value.forEach((file) => data.append('files', file))
  emit('submit', data)
}

function clear() {
  localStorage.setItem('forum-display-name', nickname.value.trim())
  body.value = ''
  files.value = []
  fileError.value = ''
}

defineExpose({ clear })
</script>

<template>
  <form class="surface composer" @submit.prevent="submit">
    <label class="composer-label">
      <span>{{ title }}</span>
      <textarea v-model="body" maxlength="6000" rows="5" placeholder="写点什么…" :disabled="busy"></textarea>
    </label>
    <div class="attachment-menu">
      <button type="button" class="secondary-button attach-button" :disabled="busy" @click="upload?.click()">
        <span aria-hidden="true">＋</span> 添加附件
      </button>
      <input ref="upload" hidden type="file" aria-label="添加附件" multiple
        accept=".png,.jpg,.jpeg,.gif,.webp,.mp3,.wav,.ogg,.m4a,.mp4,.webm" @change="attach">
      <span class="attachment-hint">图片、音频、视频 · 最多 3 个 · 单个 24 MB</span>
    </div>
    <ul v-if="files.length" class="pending-files">
      <li v-for="(file, index) in files" :key="index">
        <span>{{ file.name }}</span>
        <button type="button" class="remove-file" :disabled="busy"
          :aria-label="`移除 ${file.name}`" @click="files.splice(index, 1)">×</button>
      </li>
    </ul>
    <p v-if="fileError || error" class="inline-error" role="alert">{{ error || fileError }}</p>
    <div class="composer-footer">
      <label class="nickname-field"><span>昵称</span>
        <input v-model="nickname" maxlength="24" placeholder="留空即匿名" :disabled="busy">
      </label>
      <button class="primary-button" type="submit" :disabled="!canSubmit || busy">{{ busy ? '发布中…' : submitLabel }}</button>
    </div>
  </form>
</template>
