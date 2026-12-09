<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, errorText, ForumError, webPath, type Sticker } from './api'
import BossFace from './BossFace.vue'
import backdrop from '../../设计素材/连连看背景-卡通草地.png'

const names: Record<string, string> = {
  'red-apple': '苹果', banana: '香蕉', airplane: '飞机', chair: '椅子',
  backpack: '书包', 'alarm-clock': '闹钟', umbrella: '雨伞', 'soccer-ball': '足球',
  'soft-ice-cream': '冰淇淋', strawberry: '草莓', 'shaved-ice': '刨冰',
  balloon: '气球', 'birthday-cake': '生日蛋糕', 'beach-with-umbrella': '沙滩伞',
  rocket: '火箭', 'teddy-bear': '小熊玩偶',
  rainbow: '彩虹', 'lady-beetle': '瓢虫', pencil: '铅笔', crayon: '蜡笔',
  watermelon: '西瓜', carrot: '胡萝卜', bicycle: '自行车', snail: '蜗牛',
  sun: '太阳', kite: '风筝', mushroom: '蘑菇', candy: '糖果', duck: '小鸭',
  'artist-palette': '调色盘', 'sport-utility-vehicle': '小汽车',
  'dog-face': '小狗', boss: '卡通头像',
}

interface Point { x: number; y: number }
interface PlacedSticker extends Sticker, Point { size: number; angle: number }
type Status = 'loading' | 'ready' | 'checking' | 'wrong' | 'matched' | 'retry'

const route = useRoute()
const router = useRouter()
const field = ref<HTMLElement>()
const stickers = ref<Sticker[]>([])
const placed = ref<PlacedSticker[]>([])
const picks = ref<string[]>([])
const status = ref<Status>('loading')
const prompt = ref('')
let resize: ResizeObserver | undefined
let timer: ReturnType<typeof setTimeout> | undefined
let alive = true

const wire = computed(() => {
  const a = placed.value.find((item) => item.token === picks.value[0])
  const b = placed.value.find((item) => item.token === picks.value[1])
  if (!a || !b) return
  return {
    left: `${a.x}px`, top: `${a.y}px`, width: `${Math.hypot(b.x - a.x, b.y - a.y)}px`,
    transform: `rotate(${Math.atan2(b.y - a.y, b.x - a.x)}rad)`,
  }
})

function spread() {
  const container = field.value
  const count = stickers.value.length
  if (!container || !count) return
  const { clientWidth: width, clientHeight: height } = container
  const size = Math.min(83, Math.max(44, Math.sqrt(width * height / count) * 0.58))
  const margin = size / 2 + 8
  const availableWidth = Math.max(0, width - margin * 2)
  const availableHeight = Math.max(0, height - margin * 2)
  const points: Point[] = []

  // Pick the point with the most space around it from random samples.
  for (let index = 0; index < count; index++) {
    let best: Point = { x: width / 2, y: height / 2 }
    let bestDistance = -1
    for (let trial = 0; trial < 65; trial++) {
      const point = { x: margin + Math.random() * availableWidth, y: margin + Math.random() * availableHeight }
      const distance = Math.min(...points.map(({ x, y }) => Math.hypot(point.x - x, point.y - y)))
      if (distance > bestDistance) {
        best = point
        bestDistance = distance
      }
    }
    points.push(best)
  }
  placed.value = stickers.value.map((item, index) => {
    const center = points[index]
    const spacing = Math.min(...points.map((point) => (
      point === center ? Infinity : Math.hypot(center.x - point.x, center.y - point.y)
    )))
    return {
      ...item, ...center,
      size: Math.max(44, Math.min(size * (0.84 + Math.random() * 0.26), spacing - 8)),
      angle: Math.round((Math.random() - 0.5) * 29),
    }
  })
}

function destination() {
  const next = typeof route.query.next === 'string' ? route.query.next : ''
  return /^\/(forum|posts\/([a-f0-9]{32}|new))([?#]|$)/.test(next) ? next : '/forum'
}

async function reset() {
  if (timer) clearTimeout(timer)
  picks.value = []
  status.value = 'loading'
  prompt.value = ''
  const width = field.value?.clientWidth ?? window.innerWidth
  const compact = window.innerHeight < 550
  const count = width < 480 ? (compact ? 12 : 16) : width < 840 || compact ? 21 : 28
  try {
    const result = await api<{ stickers: Sticker[] }>(`/puzzle?size=${count}`)
    if (!alive) return
    stickers.value = result.stickers
    spread()
    status.value = 'ready'
  } catch (error) {
    status.value = 'retry'
    prompt.value = errorText(error)
  }
}

async function choose(token: string) {
  if (status.value !== 'ready') return
  if (picks.value[0] === token) {
    picks.value = []
    return
  }
  picks.value = [...picks.value, token]
  prompt.value = ''
  if (picks.value.length !== 2) return
  status.value = 'checking'
  try {
    const result = await api<{ matched: boolean }>('/puzzle/verify', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ first: picks.value[0], second: picks.value[1] }),
    })
    if (!alive) return
    if (result.matched) {
      status.value = 'matched'
      prompt.value = '连上了！'
      timer = setTimeout(() => void router.replace(destination()), 580)
      return
    }
    status.value = 'wrong'
    prompt.value = '这俩好像不熟，再试试。'
    timer = setTimeout(() => {
      picks.value = []
      status.value = 'ready'
    }, 600)
  } catch (error) {
    picks.value = []
    prompt.value = errorText(error)
    status.value = error instanceof ForumError && error.status === 409 ? 'retry' : 'ready'
  }
}

onMounted(async () => {
  resize = new ResizeObserver(() => spread())
  if (field.value) resize.observe(field.value)
  try {
    const session = await api<{ authorized: boolean }>('/session')
    if (!alive) return
    if (session.authorized) {
      await router.replace(destination())
      return
    }
  } catch {
    // A puzzle retry remains available if the session request failed.
  }
  if (alive) await reset()
})

onBeforeUnmount(() => {
  alive = false
  resize?.disconnect()
  if (timer) clearTimeout(timer)
})
</script>

<template>
  <main class="gate" :style="{ backgroundImage: `url(${backdrop})` }" :data-status="status">
    <div class="gate-decoration" aria-hidden="true">
      <img class="garden-flower" :src="webPath('stickers/sunflower.svg')" alt="">
      <img class="garden-butterfly" :src="webPath('stickers/butterfly.svg')" alt="">
      <span class="garden-spark">✦</span>
    </div>
    <header class="gate-heading">
      <h1>连连看</h1>
      <p>找出图中相关联的两张图</p>
    </header>
    <div ref="field" class="sticker-field" aria-label="连连看贴纸">
      <span v-if="wire" class="puzzle-wire" :style="wire" aria-hidden="true"></span>
      <button v-for="item in placed" :key="item.token" type="button" class="sticker"
        :class="{ 'is-picked': picks.includes(item.token) }"
        :aria-label="names[item.icon] ?? item.icon" :aria-pressed="picks.includes(item.token)"
        :aria-disabled="status !== 'ready'"
        :style="{ left: `${item.x}px`, top: `${item.y}px`, width: `${item.size}px`,
          '--tilt': `${item.angle}deg` }" @click="choose(item.token)">
        <BossFace v-if="item.icon === 'boss'" />
        <img v-else :src="webPath(`stickers/${item.icon}.svg`)" alt="" draggable="false">
      </button>
    </div>
    <footer class="gate-controls">
      <span class="gate-feedback" role="status">
        <span class="pick-dots" aria-hidden="true">
          <i :class="{ filled: picks.length >= 1 }"></i><i :class="{ filled: picks.length >= 2 }"></i>
        </span>
        {{ prompt || (status === 'loading' ? '正在摆放贴纸…' : `已选 ${picks.length} / 2`) }}
      </span>
      <button type="button" class="shuffle" :disabled="['loading', 'checking', 'matched'].includes(status)" @click="reset">
        <span aria-hidden="true">↻</span> 重新摆放
      </button>
    </footer>
  </main>
</template>
