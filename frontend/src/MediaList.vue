<script setup lang="ts">
import { ref } from 'vue'
import { webPath, type Attachment } from './api'

defineProps<{ items: Attachment[] }>()
const lightbox = ref<HTMLDialogElement>()
const selected = ref<Attachment>()
const source = (asset: Attachment) => webPath(`api/media/${asset.id}`)

function enlarge(asset: Attachment) {
  selected.value = asset
  lightbox.value?.showModal()
}
</script>

<template>
  <div v-if="items.length" class="media-list">
    <div v-for="asset in items" :key="asset.id" class="media-item" :data-kind="asset.kind">
      <button v-if="asset.kind === 'image'" type="button" class="media-image"
        :aria-label="`查看大图 ${asset.name}`" @click="enlarge(asset)">
        <img :src="source(asset)" :alt="asset.name" loading="lazy">
      </button>
      <template v-else>
        <span class="media-name">{{ asset.name }}</span>
        <audio v-if="asset.kind === 'audio'" :src="source(asset)" preload="none" controls></audio>
        <video v-else :src="source(asset)" preload="metadata" controls playsinline></video>
        <a :href="source(asset)" target="_blank" rel="noopener" class="media-open">打开附件</a>
      </template>
    </div>
    <dialog ref="lightbox" class="lightbox" aria-label="图片预览" @click.self="lightbox?.close()">
      <div v-if="selected" class="lightbox-content">
        <button class="lightbox-close" type="button" aria-label="关闭预览" autofocus @click="lightbox?.close()">×</button>
        <img :src="source(selected)" :alt="selected.name">
      </div>
    </dialog>
  </div>
</template>
