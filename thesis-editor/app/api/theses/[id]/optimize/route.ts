import { forwardApiRequest } from "@/lib/api/server"

// POST /api/theses/[id]/optimize - 優化論文內容
export async function POST(request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params

  return await forwardApiRequest<string>(`/theses/${id}/optimize`, {
    method: "POST",
  })
}
