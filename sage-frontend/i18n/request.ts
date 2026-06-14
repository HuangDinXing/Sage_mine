import { getRequestConfig } from "next-intl/server"

import { cookies, headers } from "next/headers"

import { defaultLocale, isLocale, LOCALE_COOKIE, locales } from "./config"

import type { Locale } from "./config"

// Picks the best supported locale from the Accept-Language header,
// honoring the browser's quality-ordered preferences.
const matchAcceptLanguage = (header: string | null): Locale | null => {
  if (!header) {
    return null
  }
  const tags = header
    .split(",")
    .map((part) => {
      const [tag, qPart] = part.trim().split(";q=")
      return { tag: tag.trim().toLowerCase(), q: qPart ? Number.parseFloat(qPart) : 1 }
    })
    .filter(({ tag, q }) => tag && !Number.isNaN(q))
    .sort((a, b) => b.q - a.q)

  for (const { tag } of tags) {
    const exact = locales.find((l) => l.toLowerCase() === tag)
    if (exact) {
      return exact
    }
    if (tag.startsWith("zh")) {
      return "zh-TW"
    }
    if (tag.startsWith("en")) {
      return "en"
    }
  }
  return null
}

export default getRequestConfig(async () => {
  const store = await cookies()
  const candidate = store.get(LOCALE_COOKIE)?.value
  let locale: Locale
  if (isLocale(candidate)) {
    locale = candidate
  } else {
    const headerStore = await headers()
    locale = matchAcceptLanguage(headerStore.get("accept-language")) ?? defaultLocale
  }

  return {
    locale,
    messages: (await import(`../messages/${locale}.json`)).default,
  }
})
