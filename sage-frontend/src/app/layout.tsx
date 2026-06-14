import type React from "react"

import "@/app/globals.css"
import "@/app/markdown.css"
import mermaid from "mermaid"
import { NextIntlClientProvider } from "next-intl"
import { getLocale, getTranslations } from "next-intl/server"
import NextTopLoader from "nextjs-toploader"
import { NuqsAdapter } from "nuqs/adapters/next/app"

import "highlight.js/styles/github.css"
import "katex/dist/katex.min.css"
import { Inter } from "next/font/google"

import "react-medium-image-zoom/dist/styles.css"

import { AuthProvider } from "@/components/auth/auth-provider"
import { ThemeProvider } from "@/components/theme/theme-provider"
import { Toaster } from "@/components/ui/toaster"
import { TooltipProvider } from "@/components/ui/tooltip"
import { ReactQueryProvider } from "@/lib/react-query/provider"

import type { Metadata, Viewport } from "next"

const inter = Inter({ subsets: ["latin"], variable: "--font-inter", display: "swap" })

export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations("common")
  return {
    title: t("appTitle"),
    description: "",
    generator: "",
  }
}

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
}

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  mermaid.initialize({ suppressErrorRendering: true })
  const locale = await getLocale()

  return (
    <html suppressHydrationWarning lang={locale}>
      <body className={`${inter.variable} font-sans`}>
        <NuqsAdapter>
          <NextIntlClientProvider>
            <ReactQueryProvider>
              <ThemeProvider enableSystem attribute="class" defaultTheme="light">
                <NextTopLoader />
                <AuthProvider>
                  <TooltipProvider>{children}</TooltipProvider>
                </AuthProvider>
                <Toaster />
              </ThemeProvider>
            </ReactQueryProvider>
          </NextIntlClientProvider>
        </NuqsAdapter>
      </body>
    </html>
  )
}
