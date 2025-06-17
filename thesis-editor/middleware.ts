import { NextResponse } from "next/server"

export const middleware = () => NextResponse.next()

// Specify which paths should be handled by middleware
export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|public).*)"],
}
