import { forwardApiRequest } from "@/lib/api/server"
import type { User } from "@/types/auth"

export const POST = async (request: Request) =>
  await forwardApiRequest<User>("/auth/register", {
    method: "POST",
    data: await request.json(),
  })
