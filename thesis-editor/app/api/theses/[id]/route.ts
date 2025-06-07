import { forwardApiRequest } from "@/lib/api/server"
import type { Thesis } from "@/types/models"

// GET /api/theses/[id] - 獲取單篇論文
export async function GET(request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params

  return await forwardApiRequest<Thesis>(`/theses/${id}`, {
    method: "GET",
  })
}

// PUT /api/theses/[id] - 更新論文
export async function PUT(request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params

  const data = await request.json()

  return await forwardApiRequest<Thesis>(`/theses/${id}`, {
    method: "PUT",
    data,
  })
}

// DELETE /api/theses/[id] - 刪除論文
export async function DELETE(request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params

  return await forwardApiRequest<null>(`/theses/${id}`, {
    method: "DELETE",
  })
}
