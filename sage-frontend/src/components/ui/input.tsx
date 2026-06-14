import * as React from "react"

import { cn } from "@/lib/utils"

const Input = React.forwardRef<HTMLInputElement, React.ComponentProps<"input">>(
  ({ className, type, value, onChange, onCompositionStart, onCompositionEnd, ...props }, ref) => {
    // IME-aware controlled input. During composition (e.g. 注音) onChange keeps
    // updating an internal mirror — so React's controlled-value reconciliation
    // matches the DOM and doesn't wipe the in-progress characters — but the
    // value is only pushed upstream once composition ends.
    const composingRef = React.useRef(false)
    const [innerValue, setInnerValue] = React.useState(value)

    // Stay in sync with the external value except while composing.
    React.useEffect(() => {
      if (!composingRef.current) setInnerValue(value)
    }, [value])

    const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
      setInnerValue(event.target.value)
      if (!composingRef.current) onChange?.(event)
    }

    const handleCompositionStart = (event: React.CompositionEvent<HTMLInputElement>) => {
      composingRef.current = true
      onCompositionStart?.(event)
    }

    const handleCompositionEnd = (event: React.CompositionEvent<HTMLInputElement>) => {
      composingRef.current = false
      setInnerValue(event.currentTarget.value)
      // eslint-disable-next-line @typescript-eslint/no-unsafe-type-assertion -- composition end forwards the native event as a change event
      onChange?.(event as unknown as React.ChangeEvent<HTMLInputElement>)
      onCompositionEnd?.(event)
    }

    return (
      <input
        ref={ref}
        type={type}
        value={value === undefined ? undefined : innerValue}
        className={cn(
          "flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-base ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium file:text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 md:text-sm",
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
Input.displayName = "Input"

export { Input }
