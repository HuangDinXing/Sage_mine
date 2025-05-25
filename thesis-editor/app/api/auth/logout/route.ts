import { cookies } from "next/headers"
import { NextResponse } from "next/server"

export async function POST() {
  try {
    // 刪除認證cookie
    cookies().delete("auth-token")

    return NextResponse.json({ success: true })
  } catch (error) {
    console.error("Logout error:", error)
    return NextResponse.json({ success: false, message: "An error occurred" }, { status: 500 })
  }
}
