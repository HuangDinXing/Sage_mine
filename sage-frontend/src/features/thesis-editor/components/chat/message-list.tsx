"use client"

import { Message as MessageComponent } from "@/features/thesis-editor/components/chat/message"
import { PlaceholderMessage } from "@/features/thesis-editor/components/chat/placeholder-message"
import type { TaskStatus } from "@/features/thesis-editor/lib/chat/sse-client"
import type { Message } from "@/types/models"

interface MessageListProps {
  messages: Message[]
  taskStatus: TaskStatus | null
}

const messageRole = (message: Message): "user" | "assistant" =>
  message.type === "human" ? "user" : "assistant"

export const MessageList = ({ messages, taskStatus }: MessageListProps) => (
  <>
    {messages.map((message, index) => (
      // The log is append-only and the streaming reply grows in place, so the
      // index is the stable identity here — a content key would remount the
      // message on every chunk. Messages carry no id of their own.
      // eslint-disable-next-line react/no-array-index-key
      <MessageComponent key={index} content={message.content} type={messageRole(message)} />
    ))}
    <PlaceholderMessage taskStatus={taskStatus} />
  </>
)
