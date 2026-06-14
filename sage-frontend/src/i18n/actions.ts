"use server"

import { cookies } from "next/headers"

import { isLocale, LOCALE_COOKIE } from "./config"

import type { Locale } from "./config"

const ONE_YEAR_IN_SECONDS = 31536000

export async function setUserLocale(locale: Locale) {
  if (!isLocale(locale)) {
    return
  }
  const store = await cookies()
  store.set(LOCALE_COOKIE, locale, { maxAge: ONE_YEAR_IN_SECONDS, path: "/" })
}
