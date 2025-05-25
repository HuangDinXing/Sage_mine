import { cookies } from "next/headers"
import { NextResponse } from "next/server"

export async function GET() {
  try {
    const authToken = cookies().get("auth-token")

    if (authToken) {
      // 在實際應用中，您應該驗證token的有效性
      return NextResponse.json({ isAuthenticated: true })
    }

    return NextResponse.json({ isAuthenticated: false })
  } catch (error) {
    console.error("Auth check error:", error)
    return NextResponse.json(
      { isAuthenticated: false, error: "An error occurred" },
      { status: 500 }
    )
  }
}
