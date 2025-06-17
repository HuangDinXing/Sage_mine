"use client"

import type { FormEvent } from "react"
import { useState } from "react"

import { motion } from "framer-motion"
import { Loader2 } from "lucide-react"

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
import { validateEmail } from "@/lib/validation-utils"

export default function LoginPage() {
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [errors, setErrors] = useState({
    email: "",
    password: "",
  })

  const { login, isLoading } = useAuth()

  const handleLogin = async (e: FormEvent) => {
    e.preventDefault()

    // 清除之前的錯誤
    setErrors({
      email: "",
      password: "",
    })

    let hasErrors = false
    const newErrors = {
      email: "",
      password: "",
    }

    // 驗證 email 格式
    if (!validateEmail(email)) {
      newErrors.email = "Please enter a valid email address"
      hasErrors = true
    }

    // 驗證密碼不為空
    if (!password.trim()) {
      newErrors.password = "Password is required"
      hasErrors = true
    }

    if (hasErrors) {
      setErrors(newErrors)
      return
    }

    await login(email, password)
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-muted/30">
      <motion.div
        animate={{ opacity: 1, y: 0 }}
        initial={{ opacity: 0, y: 20 }}
        transition={{ duration: 0.5 }}
      >
        <Card className="w-[350px] shadow-lg">
          <CardHeader>
            <CardTitle>Login</CardTitle>
            <CardDescription>Enter your credentials to access your account.</CardDescription>
          </CardHeader>
          <form onSubmit={handleLogin}>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="email">Email</Label>
                <Input
                  required
                  className={errors.email ? "border-destructive" : ""}
                  disabled={isLoading}
                  id="email"
                  placeholder="example@example.com"
                  type="email"
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                />
                {errors.email ? <p className="text-sm text-destructive">{errors.email}</p> : null}
              </div>
              <div className="space-y-2">
                <Label htmlFor="password">Password</Label>
                <Input
                  required
                  className={errors.password ? "border-destructive" : ""}
                  disabled={isLoading}
                  id="password"
                  type="password"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                />
                {errors.password ? (
                  <p className="text-sm text-destructive">{errors.password}</p>
                ) : null}
              </div>
            </CardContent>
            <CardFooter className="flex flex-col">
              <Button className="w-full" disabled={isLoading} type="submit">
                {isLoading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : "Login"}
              </Button>
              <p className="mt-4 text-center text-sm text-muted-foreground">
                Don&apos;t have an account?{" "}
                <a className="underline" href="/register">
                  Register
                </a>
              </p>
            </CardFooter>
          </form>
        </Card>
      </motion.div>
    </div>
  )
}
