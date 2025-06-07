import { forwardApiRequest } from "@/lib/api/server"
import type { Thesis } from "@/types/models"

// GET /api/theses - 獲取所有論文列表
export async function GET() {
  return await forwardApiRequest<Thesis[]>("/theses", {
    method: "GET",
  })
}

// POST /api/theses - 創建新論文
export async function POST(request: Request) {
  const data = await request.json()

  return await forwardApiRequest<Thesis>("/theses", {
    method: "POST",
    data,
  })
}
