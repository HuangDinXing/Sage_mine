"use client"

import { useEffect, useState } from "react"

import { markdownToHtml } from "@/lib/markdown"
import { cn } from "@/lib/utils"
import "highlight.js/styles/github.css"
import "katex/dist/katex.min.css"

interface MessageProps {
  content: string
  type: "user" | "assistant"
  className?: string
}

const DEBOUNCE_DELAY = 200

export const Message = ({ content, type, className }: MessageProps) => {
  const [html, setHtml] = useState<string>("")
  const [loading, setLoading] = useState<boolean>(false)

  useEffect(() => {
    const convertMarkdown = async () => {
      if (!content) {
        setHtml("")
        return
      }

      setLoading(true)

      try {
        const convertedHtml = await markdownToHtml(content)
        setHtml(convertedHtml)
      } catch (err) {
        console.error("Error converting markdown to HTML:", err)
        setHtml(`<p>${content}</p>`) // 如果轉換失敗，顯示原始文字
      } finally {
        setLoading(false)
      }
    }

    // 添加防抖機制，避免頻繁更新
    const timer = setTimeout(convertMarkdown, DEBOUNCE_DELAY)
    return () => clearTimeout(timer)
  }, [content])

  return (
    <div
      className={cn(
        "flex w-full min-w-0",
        type === "user" ? "justify-end" : "justify-start",
        className
      )}
    >
      <div
        className={cn(
          "rounded-lg px-4 py-2 text-sm max-w-full min-w-0",
          type === "user" ? "bg-muted" : "bg-inherit"
        )}
      >
        {loading ? (
          <span className="text-muted-foreground">...</span>
        ) : (
          <div
            // eslint-disable-next-line react/no-danger
            dangerouslySetInnerHTML={{ __html: html }}
            className={cn(
              "prose prose-sm dark:prose-invert message-content break-words overflow-hidden max-w-none",
              // 統一字體大小 - 所有元素都使用相同的字體大小
              "[&_*]:!text-[13px] [&_*]:!leading-[2]",
              // 標題樣式 - 保持語義但統一大小
              "[&_h1]:!text-[18px] [&_h1]:!font-semibold [&_h1]:!my-2",
              "[&_h2]:!text-[16px] [&_h2]:!font-semibold [&_h2]:!my-2",
              "[&_h3]:!text-[14px] [&_h3]:!font-semibold [&_h3]:!my-2",
              "[&_h4]:!text-[13px] [&_h4]:!font-semibold [&_h4]:!my-2",
              "[&_h5]:!text-[13px] [&_h5]:!font-semibold [&_h5]:!my-2",
              "[&_h6]:!text-[13px] [&_h6]:!font-semibold [&_h6]:!my-2",
              // 段落樣式
              "[&_p]:!text-[13px] [&_p]:!my-1 [&_p]:break-words",
              // Code block 樣式 - 加上邊框和統一字體，文字換行
              "[&_pre]:!text-[13px] [&_pre]:!bg-transparent [&_pre]:!border [&_pre]:!border-gray-300 [&_pre]:!dark:border-gray-600",
              "[&_pre]:!rounded [&_pre]:!p-2 [&_pre]:!my-2 [&_pre]:!overflow-hidden [&_pre]:!whitespace-pre-wrap [&_pre]:!break-words",
              "[&_pre_code]:!text-[13px] [&_pre_code]:!bg-transparent [&_pre_code]:!p-0 [&_pre_code]:!whitespace-pre-wrap [&_pre_code]:!break-words",
              // Inline code 樣式
              "[&_code]:!text-[13px] [&_code]:!bg-gray-100 [&_code]:!dark:bg-gray-800",
              "[&_code]:!px-1 [&_code]:!rounded [&_code]:!border-none",
              // 列表樣式
              "[&_ul]:!my-1 [&_ol]:!my-1",
              "[&_li]:!text-[13px] [&_li]:break-words [&_li]:!my-0",
              // 表格樣式
              "[&_table]:!w-full [&_table]:!table-fixed [&_table]:!text-[13px]",
              "[&_td]:!text-[13px] [&_td]:break-words [&_th]:!text-[13px] [&_th]:break-words",
              // 連結樣式
              "[&_a]:!text-[13px] [&_a]:break-words [&_a]:break-all",
              // 其他元素
              "[&_blockquote]:!text-[13px] [&_blockquote]:!my-2",
              "[&_strong]:!text-[13px] [&_em]:!text-[13px]"
            )}
            style={{
              fontSize: "13px",
              fontFamily:
                "'Monaco', 'Menlo', 'Ubuntu Mono', 'Consolas', 'source-code-pro', monospace",
              lineHeight: "2",
              wordBreak: "break-word",
              overflowWrap: "break-word",
            }}
          />
        )}
      </div>
    </div>
  )
}
