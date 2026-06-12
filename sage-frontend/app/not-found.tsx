import { getTranslations } from "next-intl/server"

import Link from "next/link"

import { Button } from "@/components/ui/button"

export default async function NotFound() {
  const t = await getTranslations("errors")

  return (
    <div className="flex min-h-screen flex-col items-center justify-center">
      <div className="text-center">
        <h1 className="mb-4 text-4xl font-bold text-gray-900 dark:text-gray-100">404</h1>
        <h2 className="mb-4 text-xl font-semibold text-gray-700 dark:text-gray-300">
          {t("notFoundTitle")}
        </h2>
        <p className="mb-8 text-gray-600 dark:text-gray-400">{t("notFoundDescription")}</p>
        <Button asChild>
          <Link href="/">{t("returnHome")}</Link>
        </Button>
      </div>
    </div>
  )
}
