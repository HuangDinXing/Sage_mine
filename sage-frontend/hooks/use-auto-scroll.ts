import { useCallback, useEffect, useRef } from "react"

interface UseAutoScrollOptions {
  threshold?: number // 多接近底部才算是在底部（像素）
  behavior?: ScrollBehavior // 滾動行為：'auto' | 'smooth'
}

interface UseAutoScrollReturn {
  scrollToBottom: (force?: boolean) => void
  isNearBottom: () => boolean
  checkAndScrollOnNewMessage: () => void
}

// Constants
const SCROLL_STOP_TIMEOUT = 500

export function useAutoScroll(
  scrollContainerRef: React.RefObject<HTMLElement | null>,
  options: UseAutoScrollOptions = {}
): UseAutoScrollReturn {
  const { threshold = 100, behavior = "auto" } = options
  const shouldScrollRef = useRef(true) // 追蹤是否應該自動滾動
  const isUserScrollingRef = useRef(false) // 追蹤用戶是否正在手動滾動

  // 獲取實際的滾動容器
  const getScrollContainer = useCallback((): HTMLElement | null => {
    const { current } = scrollContainerRef
    if (current === null) return null

    // 對於 Radix ScrollArea，需要找到實際的滾動容器
    const viewport = current.querySelector("[data-radix-scroll-area-viewport]")
    if (viewport !== null && viewport instanceof HTMLElement) {
      return viewport
    }
    return current
  }, [scrollContainerRef])

  // 檢查是否接近底部
  const isNearBottom = useCallback((): boolean => {
    const container = getScrollContainer()
    if (container === null) return false

    const { scrollTop, scrollHeight, clientHeight } = container
    return scrollHeight - scrollTop - clientHeight <= threshold
  }, [getScrollContainer, threshold])

  // 滾動到底部
  const scrollToBottom = useCallback(
    (force = false) => {
      const container = getScrollContainer()
      if (container === null) return

      // 如果是強制滾動或者應該自動滾動
      if (force || shouldScrollRef.current) {
        requestAnimationFrame(() => {
          container.scrollTo({
            top: container.scrollHeight,
            behavior,
          })
        })
      }
    },
    [getScrollContainer, behavior]
  )

  // 檢查並在新訊息時滾動（只有在用戶位於底部時）
  const checkAndScrollOnNewMessage = useCallback(() => {
    if (isNearBottom()) {
      shouldScrollRef.current = true
      scrollToBottom()
    }
  }, [isNearBottom, scrollToBottom])

  // 監聽用戶滾動行為
  useEffect(() => {
    const container = getScrollContainer()
    if (container === null) return

    let scrollTimeout: NodeJS.Timeout

    const handleScroll = () => {
      isUserScrollingRef.current = true

      // 清除之前的超時
      clearTimeout(scrollTimeout)

      // 檢查用戶是否滾動到底部附近
      shouldScrollRef.current = isNearBottom()

      // 設定超時後認為用戶停止滾動
      scrollTimeout = setTimeout(() => {
        isUserScrollingRef.current = false
      }, SCROLL_STOP_TIMEOUT)
    }

    container.addEventListener("scroll", handleScroll, { passive: true })

    return () => {
      container.removeEventListener("scroll", handleScroll)
      clearTimeout(scrollTimeout)
    }
  }, [getScrollContainer, isNearBottom])

  return {
    scrollToBottom,
    isNearBottom,
    checkAndScrollOnNewMessage,
  }
}
