import { cookies } from "next/headers"

import { AppSidebar } from "@/components/layout/app-sidebar"
import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar"

// The editor reuses the app-wide sidebar so it reads as a contextual extension
// of the home navigation. Its open/collapsed state follows the same
// `sidebar:state` cookie as the rest of the app (no forced collapse). The inset
// is tinted bg-sidebar — the editor's own white workspace panels float on top.
export default async function ThesisEditorLayout({ children }: { children: React.ReactNode }) {
  const cookieStore = await cookies()
  const defaultOpen = cookieStore.get("sidebar:state")?.value !== "false"

  return (
    <SidebarProvider className="h-svh min-h-svh overflow-hidden" defaultOpen={defaultOpen}>
      <AppSidebar />
      <SidebarInset className="min-h-0 overflow-hidden bg-sidebar">{children}</SidebarInset>
    </SidebarProvider>
  )
}
