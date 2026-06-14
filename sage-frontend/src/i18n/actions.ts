"use server"

import { cookies } from "next/headers"

import { isLocale, LOCALE_COOKIE } from "./config"

import type { Locale } from "./config"

export async function setUserLocale(locale: Locale) {
  if (!isLocale(locale)) {
    return
  }
  const store = await cookies()
  store.set(LOCALE_COOKIE, locale, { maxAge: 60 * 60 * 24 * 365, path: "/" })
}
