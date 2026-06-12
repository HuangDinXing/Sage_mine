"use client"

import { getUserInitials, UserMenuContent } from "@/components/layout/user-menu-content"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { Button } from "@/components/ui/button"
import { DropdownMenu, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { useAuth } from "@/hooks/auth/use-auth"

// Compact avatar trigger for pages without the sidebar (e.g. the thesis
// editor toolbar); opens the same user menu as the sidebar NavUser.
export const UserMenuButton = () => {
  const { isAuthenticated, user, logout } = useAuth()

  if (!isAuthenticated || !user) {
    return null
  }

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button className="h-8 w-8 rounded-lg p-0" size="icon" variant="ghost">
          <Avatar className="h-8 w-8 rounded-lg">
            <AvatarFallback className="rounded-lg">{getUserInitials(user.username)}</AvatarFallback>
          </Avatar>
        </Button>
      </DropdownMenuTrigger>
      <UserMenuContent logout={logout} side="bottom" user={user} />
    </DropdownMenu>
  )
}
