import * as React from "react"

import { cn } from "@/lib/utils"

const Textarea = React.forwardRef<HTMLTextAreaElement, React.ComponentProps<"textarea">>(
  ({ className, value, onChange, onCompositionStart, onCompositionEnd, ...props }, ref) => {
    // See Input: keep an internal mirror during IME composition so 注音 etc.
    // stays visible while assembling, and only push the value upstream once
    // composition ends.
    const composingRef = React.useRef(false)
    const [innerValue, setInnerValue] = React.useState(value)

    React.useEffect(() => {
      if (!composingRef.current) setInnerValue(value)
    }, [value])

    const handleChange = (event: React.ChangeEvent<HTMLTextAreaElement>) => {
      setInnerValue(event.target.value)
      if (!composingRef.current) onChange?.(event)
    }

    const handleCompositionStart = (event: React.CompositionEvent<HTMLTextAreaElement>) => {
      composingRef.current = true
      onCompositionStart?.(event)
    }

    const handleCompositionEnd = (event: React.CompositionEvent<HTMLTextAreaElement>) => {
      composingRef.current = false
      setInnerValue(event.currentTarget.value)
      // eslint-disable-next-line @typescript-eslint/no-unsafe-type-assertion -- composition end forwards the native event as a change event
      onChange?.(event as unknown as React.ChangeEvent<HTMLTextAreaElement>)
      onCompositionEnd?.(event)
    }

    return (
      <textarea
        ref={ref}
        value={value === undefined ? undefined : innerValue}
        className={cn(
          "flex min-h-[80px] w-full rounded-md border border-input bg-background px-3 py-2 text-base ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 md:text-sm",
          className
        )}
        onChange={handleChange}
        onCompositionEnd={handleCompositionEnd}
        onCompositionStart={handleCompositionStart}
        {...props}
      />
    )
  }
)
Textarea.displayName = "Textarea"

export { Textarea }
