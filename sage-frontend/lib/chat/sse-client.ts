/**
 * Chat SSE Client
 * 透過 POST + Server-Sent Events 串流接收 agent 回應
 */

export enum TaskStatus {
  PENDING = "pending",
  RUNNING = "running",
  COMPLETED = "completed",
  FAILED = "failed",
}

export interface ChatStreamEvent {
  event: string
  data: unknown
}

export interface ChatStreamRequest {
  url: string
  token: string
  body: {
    message: string
    conversation_id: string
    thesis_id: string
  }
  onEvent: (event: ChatStreamEvent) => void
  signal?: AbortSignal
}

const parseEventBlock = (block: string): ChatStreamEvent | null => {
  let eventName = "message"
  const dataLines: string[] = []

  for (const line of block.split("\n")) {
    if (line.startsWith("event:")) {
      eventName = line.slice("event:".length).trim()
    } else if (line.startsWith("data:")) {
      dataLines.push(line.slice("data:".length).trimStart())
    }
  }

  if (dataLines.length === 0) {
    return null
  }

  try {
    return { event: eventName, data: JSON.parse(dataLines.join("\n")) }
  } catch {
    console.error("Failed to parse SSE data:", dataLines.join("\n"))
    return null
  }
}

const extractEvents = (buffer: string): { events: ChatStreamEvent[]; rest: string } => {
  const events: ChatStreamEvent[] = []
  let rest = buffer

  let separatorIndex = rest.indexOf("\n\n")
  while (separatorIndex !== -1) {
    const event = parseEventBlock(rest.slice(0, separatorIndex))
    if (event !== null) {
      events.push(event)
    }
    rest = rest.slice(separatorIndex + 2)
    separatorIndex = rest.indexOf("\n\n")
  }

  return { events, rest }
}

/**
 * 發送聊天訊息並逐一處理 SSE 事件，直到伺服器送出 `done` 或串流結束。
 */
export const streamChat = async ({
  url,
  token,
  body,
  onEvent,
  signal,
}: ChatStreamRequest): Promise<void> => {
  const response = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(body),
    signal,
  })

  if (!response.ok || response.body === null) {
    throw new Error(`Chat request failed with status ${response.status}`)
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ""

  try {
    for (;;) {
      const { done, value } = await reader.read()
      if (done) {
        return
      }

      const { events, rest } = extractEvents(buffer + decoder.decode(value, { stream: true }))
      buffer = rest

      for (const event of events) {
        onEvent(event)
        if (event.event === "done") {
          return
        }
      }
    }
  } finally {
    reader.releaseLock()
  }
}
