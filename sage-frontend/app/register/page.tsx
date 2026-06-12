"use client"

import { useState } from "react"

import { motion } from "framer-motion"
import { Loader2 } from "lucide-react"
import { useTranslations } from "next-intl"

import { useRouter } from "next/navigation"

import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useAuth } from "@/hooks/auth/use-auth"
import { validateEmail, validatePassword } from "@/lib/validation-utils"

export default function RegisterPage() {
  const t = useTranslations("auth")
  const tValidation = useTranslations("validation")
  const [username, setUsername] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [confirmPassword, setConfirmPassword] = useState("")
  const [errors, setErrors] = useState({
    username: "",
    email: "",
    password: "",
    confirmPassword: "",
  })
  const router = useRouter()
  const { register, isLoading } = useAuth()

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault()

    // 清除之前的錯誤
    setErrors({
      username: "",
      email: "",
      password: "",
      confirmPassword: "",
    })

    let hasErrors = false
    const newErrors = {
      username: "",
      email: "",
      password: "",
      confirmPassword: "",
    }

    // 驗證 username
    if (!username.trim()) {
      newErrors.username = t("usernameRequired")
      hasErrors = true
    }

    // 驗證 email 格式
    if (!validateEmail(email)) {
      newErrors.email = t("invalidEmail")
      hasErrors = true
    }

    // 驗證密碼強度
    const passwordValidation = validatePassword(password)
    if (!passwordValidation.isValid) {
      newErrors.password = passwordValidation.errors
        .map(key => tValidation(key))
        .join(tValidation("listSeparator"))
      hasErrors = true
    }

    // 驗證密碼確認
    if (password.length !== confirmPassword.length || password !== confirmPassword) {
      newErrors.confirmPassword = t("passwordsDoNotMatch")
      hasErrors = true
    }

    if (hasErrors) {
      setErrors(newErrors)
      return
    }

    await register(email, password, username)
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-muted/30">
      <motion.div
        animate={{ opacity: 1, y: 0 }}
        initial={{ opacity: 0, y: 20 }}
        transition={{ duration: 0.5 }}
      >
        <Card className="w-[400px] shadow-lg">
          <CardHeader>
            <CardTitle className="text-2xl">{t("registerTitle")}</CardTitle>
            <CardDescription>{t("registerDescription")}</CardDescription>
          </CardHeader>
          <form onSubmit={handleRegister}>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="username">{t("usernameLabel")}</Label>
                <Input
                  className={errors.username ? "border-destructive" : ""}
                  id="username"
                  placeholder={t("usernamePlaceholder")}
                  type="text"
                  value={username}
                  onChange={e => setUsername(e.target.value)}
                />
                {errors.username ? (
                  <p className="text-sm text-destructive">{errors.username}</p>
                ) : null}
              </div>
              <div className="space-y-2">
                <Label htmlFor="email">{t("emailLabel")}</Label>
                <Input
                  required
                  className={errors.email ? "border-destructive" : ""}
                  id="email"
                  placeholder={t("registerEmailPlaceholder")}
                  type="email"
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                />
                {errors.email ? <p className="text-sm text-destructive">{errors.email}</p> : null}
              </div>
              <div className="space-y-2">
                <Label htmlFor="password">{t("passwordLabel")}</Label>
                <Input
                  required
                  className={errors.password ? "border-destructive" : ""}
                  id="password"
                  placeholder={t("passwordPlaceholder")}
                  type="password"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                />
                {errors.password ? (
                  <p className="text-sm text-destructive">{errors.password}</p>
                ) : null}
              </div>
              <div className="space-y-2">
                <Label htmlFor="confirmPassword">{t("confirmPasswordLabel")}</Label>
                <Input
                  required
                  className={errors.confirmPassword ? "border-destructive" : ""}
                  id="confirmPassword"
                  placeholder={t("confirmPasswordPlaceholder")}
                  type="password"
                  value={confirmPassword}
                  onChange={e => setConfirmPassword(e.target.value)}
                />
                {errors.confirmPassword ? (
                  <p className="text-sm text-destructive">{errors.confirmPassword}</p>
                ) : null}
              </div>
            </CardContent>
            <CardFooter className="flex-col space-y-2">
              <Button className="w-full" disabled={isLoading} type="submit">
                {isLoading ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    {t("creatingAccount")}
                  </>
                ) : (
                  t("createAccountButton")
                )}
              </Button>
              <div className="text-center text-sm">
                <span className="text-muted-foreground">{t("alreadyHaveAccount")}</span>{" "}
                <Button
                  className="h-auto p-0"
                  size="sm"
                  type="button"
                  variant="link"
                  onClick={() => router.push("/login")}
                >
                  {t("signIn")}
                </Button>
              </div>
            </CardFooter>
          </form>
        </Card>
      </motion.div>
    </div>
  )
}
