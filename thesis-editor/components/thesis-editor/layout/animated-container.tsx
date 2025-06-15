"use client"

import { AnimatePresence, motion } from "framer-motion"

interface AnimatedContainerProps {
  children: React.ReactNode
  animationKey: string
  className?: string
}

export const AnimatedContainer = ({
  children,
  animationKey,
  className,
}: AnimatedContainerProps) => (
  <AnimatePresence mode="wait">
    <motion.div
      key={animationKey}
      animate={{ opacity: 1, y: 0 }}
      className={className}
      exit={{ opacity: 0, y: -10 }}
      initial={{ opacity: 0, y: 10 }}
      transition={{ duration: 0.3 }}
    >
      {children}
    </motion.div>
  </AnimatePresence>
)
