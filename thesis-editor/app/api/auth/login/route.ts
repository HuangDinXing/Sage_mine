import { cookies } from "next/headers"
import { NextResponse } from "next/server"

export async function POST(request: Request) {
  try {
    const { email, password } = await request.json()

    // 簡單的驗證邏輯 (在實際應用中應該更安全)
    if (email && password) {
      // 設置一個簡單的認證cookie
      cookies().set({
        name: "auth-token",
        value: btoa(JSON.stringify({ email, timestamp: Date.now() })),
        httpOnly: true,
        path: "/",
        maxAge: 60 * 60 * 24 * 7, // 1週
      })

      return NextResponse.json({ success: true })
    }

    return NextResponse.json({ success: false, message: "Invalid credentials" }, { status: 401 })
  } catch (error) {
    console.error("Login error:", error)
    return NextResponse.json({ success: false, message: "An error occurred" }, { status: 500 })
  }
}
