export interface Attachment {
  id: string
  name: string
  kind: 'image' | 'audio' | 'video'
}

export interface Post {
  id: string
  body: string
  author: string
  created_at: string
  active_at: string
  reply_count: number
  attachments: Attachment[]
}

export interface Reply {
  id: number
  body: string
  author: string
  created_at: string
  is_owner: boolean
  attachments: Attachment[]
}

export interface Sticker {
  token: string
  icon: string
}

export interface Counts {
  kicks: number
  stomps: number
}

export class ForumError extends Error {
  constructor(public status: number, message: string) {
    super(message)
  }
}

export function webPath(path: string) {
  return import.meta.env.BASE_URL + path
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (init.method === 'POST') headers.set('X-Forum-Request', '1')
  const response = await fetch(webPath('api' + path), { ...init, headers })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    if (response.status === 401) window.dispatchEvent(new Event('forum-access-expired'))
    const message = typeof body.detail === 'string' ? body.detail : '操作没有完成，请检查内容后重试。'
    throw new ForumError(response.status, message)
  }
  return response.json()
}

export function errorText(error: unknown) {
  return error instanceof ForumError ? error.message : '连接失败，请稍后重试。'
}

const formatter = new Intl.DateTimeFormat('zh-CN', {
  month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false,
})

export function displayTime(value: string) {
  const date = new Date(value)
  if (date.getFullYear() !== new Date().getFullYear()) {
    return `${date.getFullYear()}年${formatter.format(date)}`
  }
  return formatter.format(date)
}
