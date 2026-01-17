import type React from "react"

import "@/app/globals.css"
import "@/app/markdown.css"
import mermaid from "mermaid"
import NextTopLoader from "nextjs-toploader"

import "highlight.js/styles/github.css"
import "katex/dist/katex.min.css"
import { Inter } from "next/font/google"

import "react-medium-image-zoom/dist/styles.css"

import { AuthProvider } from "@/components/auth/auth-provider"
import { ThemeProvider } from "@/components/theme/theme-provider"
import { Toaster } from "@/components/ui/toaster"
import { TooltipProvider } from "@/components/ui/tooltip"
import { ReactQueryProvider } from "@/lib/react-query/provider"

import { WebSocketProvider } from "../hooks/websocket/use-unified-websocket"

import type { Metadata, Viewport } from "next"

const inter = Inter({ subsets: ["latin"] })

export const metadata: Metadata = {
  title: "Sage | Academic AI Agent",
  description: "",
  generator: "",
}

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  mermaid.initialize({ suppressErrorRendering: true })

  return (
    <html suppressHydrationWarning lang="en">
      <body className={inter.className}>
        <ReactQueryProvider>
          <ThemeProvider enableSystem attribute="class" defaultTheme="light">
            <NextTopLoader />
            <AuthProvider>
              <WebSocketProvider>
                <TooltipProvider>{children}</TooltipProvider>
              </WebSocketProvider>
            </AuthProvider>
            <Toaster />
          </ThemeProvider>
        </ReactQueryProvider>
      </body>
    </html>
  )
}
