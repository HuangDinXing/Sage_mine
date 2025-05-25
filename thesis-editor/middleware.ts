import { NextResponse } from "next/server"
import type { NextRequest } from "next/server"

export function middleware(request: NextRequest) {
  const authToken = request.cookies.get("auth-token")
  const isLoginPage = request.nextUrl.pathname === "/login"

  // 如果用戶未登入且不在登入頁面，重定向到登入頁面
  if (!authToken && !isLoginPage) {
    return NextResponse.redirect(new URL("/login", request.url))
  }

  // 如果用戶已登入且在登入頁面，重定向到首頁
  if (authToken && isLoginPage) {
    return NextResponse.redirect(new URL("/", request.url))
  }

  return NextResponse.next()
}

// 指定哪些路徑應該被中間件處理
export const config = {
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico).*)"],
}
