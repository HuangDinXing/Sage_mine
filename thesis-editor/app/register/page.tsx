"use client"

import { useEffect, useState } from "react"

import { motion } from "framer-motion"
import { Loader2 } from "lucide-react"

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
import { useAuth } from "@/hooks/use-auth"
import { validateEmail, validatePassword } from "@/lib/validation-utils"

export default function RegisterPage() {
  const [username, setUsername] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [confirmPassword, setConfirmPassword] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const [errors, setErrors] = useState({
    username: "",
    email: "",
    password: "",
    confirmPassword: "",
  })
  const router = useRouter()
  const { register, isAuthenticated, isLoading: authIsLoading } = useAuth()

  useEffect(() => {
    if (!authIsLoading && isAuthenticated) {
      router.push("/")
    }
  }, [isAuthenticated, authIsLoading, router])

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
      newErrors.username = "Username is required"
      hasErrors = true
    }

    // 驗證 email 格式
    if (!validateEmail(email)) {
      newErrors.email = "Please enter a valid email address"
      hasErrors = true
    }

    // 驗證密碼強度
    const passwordValidation = validatePassword(password)
    if (!passwordValidation.isValid) {
      newErrors.password = passwordValidation.errors.join(". ")
      hasErrors = true
    }

    // 驗證密碼確認
    if (password !== confirmPassword) {
      newErrors.confirmPassword = "Passwords do not match"
      hasErrors = true
    }

    if (hasErrors) {
      setErrors(newErrors)
      return
    }

    setIsLoading(true)
    console.log("Registering with:", {
      username,
      email,
      password,
      confirmPassword,
    })
    const success = await register(email, password, username)
    console.log("Register success:", success)
    if (success) {
      console.log("Registration successful, redirecting to home")
      router.push("/login")
      console.log("Redirected to login page")
    }

    setIsLoading(false)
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
            <CardTitle className="text-2xl">Create Account</CardTitle>
            <CardDescription>Enter your details to create a new account</CardDescription>
          </CardHeader>
          <form onSubmit={handleRegister}>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="username">Username</Label>
                <Input
                  className={errors.username ? "border-destructive" : ""}
                  id="username"
                  placeholder="Your username"
                  type="text"
                  value={username}
                  onChange={e => setUsername(e.target.value)}
                />
                {errors.username ? (
                  <p className="text-sm text-destructive">{errors.username}</p>
                ) : null}
              </div>
              <div className="space-y-2">
                <Label htmlFor="email">Email</Label>
                <Input
                  required
                  className={errors.email ? "border-destructive" : ""}
                  id="email"
                  placeholder="your.email@example.com"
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
                  id="password"
                  placeholder="Enter password (min. 8 characters)"
                  type="password"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                />
                {errors.password ? (
                  <p className="text-sm text-destructive">{errors.password}</p>
                ) : null}
              </div>
              <div className="space-y-2">
                <Label htmlFor="confirmPassword">Confirm Password</Label>
                <Input
                  required
                  className={errors.confirmPassword ? "border-destructive" : ""}
                  id="confirmPassword"
                  placeholder="Confirm your password"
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
                    Creating Account...
                  </>
                ) : (
                  "Create Account"
                )}
              </Button>
              <div className="text-center text-sm">
                <span className="text-muted-foreground">Already have an account?</span>{" "}
                <Button
                  className="h-auto p-0"
                  size="sm"
                  type="button"
                  variant="link"
                  onClick={() => router.push("/login")}
                >
                  Sign In
                </Button>
              </div>
            </CardFooter>
          </form>
        </Card>
      </motion.div>
    </div>
  )
}
