"use client"

import { ThemeProvider as NextThemesProvider } from "next-themes"

import type { ThemeProviderProps } from "next-themes"

export const ThemeProvider = ({ children, ...props }: ThemeProviderProps) => (
    <NextThemesProvider
      disableTransitionOnChange
      enableSystem
      attribute="class"
      defaultTheme="system"
      {...props}
    >
      {children}
    </NextThemesProvider>
  );
