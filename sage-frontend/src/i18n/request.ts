import { getRequestConfig } from "next-intl/server"

import { cookies, headers } from "next/headers"

import { defaultLocale, isLocale, LOCALE_COOKIE, locales } from "./config"

import type { Locale } from "./config"
import type { AbstractIntlMessages } from "next-intl"

// Picks the best supported locale from the Accept-Language header,
// honoring the browser's quality-ordered preferences.
const matchAcceptLanguage = (header: string | null): Locale | null => {
  if (header === null || header === "") {
    return null
  }
  const tags = header
    .split(",")
    .map((part) => {
      const [tag, qPart = "1"] = part.trim().split(";q=")
      return { tag: tag.trim().toLowerCase(), q: Number.parseFloat(qPart) }
    })
    .filter(({ tag, q }) => tag.length > 0 && !Number.isNaN(q))
    .sort((a, b) => b.q - a.q)

  for (const { tag } of tags) {
    const exact = locales.find((l) => l.toLowerCase() === tag)
    if (exact !== undefined) {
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

  // eslint-disable-next-line @typescript-eslint/no-unsafe-type-assertion -- dynamic JSON message bundle is untyped; shape is known to be next-intl messages
  const imported = (await import(`../messages/${locale}.json`)) as {
    default: AbstractIntlMessages
  }

  return {
    locale,
    messages: imported.default,
  }
})
