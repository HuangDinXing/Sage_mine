import type React from "react"

import "@/app/globals.css"
import NextTopLoader from "nextjs-toploader"

import { Inter } from "next/font/google"

import { AuthProvider } from "@/components/auth/auth-provider"
import { ThemeProvider } from "@/components/theme/theme-provider"
import { Toaster } from "@/components/ui/toaster"
import { TooltipProvider } from "@/components/ui/tooltip"
import { ReactQueryProvider } from "@/lib/react-query/provider"

import { WebSocketProvider } from "../hooks/websocket/use-unified-websocket"

import type { Metadata, Viewport } from "next"

const inter = Inter({ subsets: ["latin"] })

export const metadata: Metadata = {
  title: "Thesis Editor",
  description: "",
  generator: "",
}

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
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
