import { useCallback, useEffect, useRef } from "react"

interface UseAutoScrollOptions {
  threshold?: number // 多接近底部才算是在底部（像素）
  behavior?: ScrollBehavior
}

interface UseAutoScrollReturn {
  scrollToBottom: (force?: boolean) => void
  isNearBottom: () => boolean
  checkAndScrollOnNewMessage: () => void
}

const SCROLL_STOP_TIMEOUT = 500

export function useAutoScroll(
  scrollContainerRef: React.RefObject<HTMLElement | null>,
  options: UseAutoScrollOptions = {}
): UseAutoScrollReturn {
  const { threshold = 100, behavior = "auto" } = options
  const shouldScrollRef = useRef(true)
  const isUserScrollingRef = useRef(false)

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

  const isNearBottom = useCallback((): boolean => {
    const container = getScrollContainer()
    if (container === null) return false

    const { scrollTop, scrollHeight, clientHeight } = container
    return scrollHeight - scrollTop - clientHeight <= threshold
  }, [getScrollContainer, threshold])

  const scrollToBottom = useCallback(
    (force = false) => {
      const container = getScrollContainer()
      if (container === null) return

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

  useEffect(() => {
    const container = getScrollContainer()
    if (container === null) return

    let scrollTimeout: NodeJS.Timeout

    const handleScroll = () => {
      isUserScrollingRef.current = true

      clearTimeout(scrollTimeout)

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
