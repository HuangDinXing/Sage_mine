import type { NextRequest } from "next/server"
import { NextResponse } from "next/server"

export function middleware(request: NextRequest) {
  const authToken = request.cookies.get("auth-token")?.value ?? null
  const isLoginPage = request.nextUrl.pathname === "/login"
  const isRegisterPage = request.nextUrl.pathname === "/register"
  const isAuthPage = isLoginPage || isRegisterPage
  const isApiRoute = request.nextUrl.pathname.startsWith("/api/")

  // Skip middleware for API routes (they handle auth internally)
  if (isApiRoute) {
    return NextResponse.next()
  }

  if (isAuthPage && authToken) {
    return NextResponse.redirect(new URL("/", request.url))
  }

  // If user has no token and not on auth pages, redirect to login
  if (authToken == null && !isAuthPage) {
    return NextResponse.redirect(new URL("/login", request.url))
  }

  return NextResponse.next()
}

// Specify which paths should be handled by middleware
export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|public).*)"],
}
