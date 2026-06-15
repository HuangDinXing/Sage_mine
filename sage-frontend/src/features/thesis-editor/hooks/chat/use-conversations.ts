"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { sendApiRequest } from "@/lib/api/client"
import type { Conversation, ConversationCreate, Message } from "@/types/thesis"

const BASE_URL = "/conversations"

// REST CRUD for chat conversations (list / history / create / delete). The
// actual message streaming runs over SSE in `use-chat`, so there is no chat
// mutation here.
export function useConversations() {
  const queryClient = useQueryClient()

  const useGetThesisConversations = (thesisId: string) =>
    useQuery({
      queryKey: ["conversations", "thesis", thesisId],
      queryFn: async () =>
        await sendApiRequest<Conversation[]>(`${BASE_URL}/thesis/${thesisId}`, {
          method: "GET",
        }),
      enabled: thesisId !== "",
      gcTime: 0,
    })

  const useGetConversationHistory = (conversationId: string) =>
    useQuery({
      queryKey: ["conversation", conversationId, "history"],
      queryFn: async () =>
        await sendApiRequest<Message[]>(`${BASE_URL}/${conversationId}/history`, {
          method: "GET",
        }),
      enabled: conversationId.trim() !== "",
      gcTime: 0,
    })

  const createConversationMutation = useMutation({
    mutationFn: async (conversationData: ConversationCreate) =>
      await sendApiRequest<Conversation>(
        BASE_URL,
        {
          method: "POST",
          data: conversationData,
        },
        true
      ),
    onSuccess: (_, { thesis_id }) => {
      queryClient.invalidateQueries({ queryKey: ["thesis", thesis_id] })
      queryClient.invalidateQueries({ queryKey: ["conversations", "thesis", thesis_id] })
    },
  })

  const deleteConversationMutation = useMutation({
    mutationFn: async (conversationId: string) =>
      await sendApiRequest<null>(
        `${BASE_URL}/${conversationId}`,
        {
          method: "DELETE",
        },
        true
      ),
    onSuccess: (_, conversationId) => {
      // Remove the deleted conversation's history from cache immediately, then
      // refresh the conversation lists and thesis.
      queryClient.removeQueries({ queryKey: ["conversation", conversationId, "history"] })
      queryClient.invalidateQueries({ queryKey: ["conversations", "thesis"] })
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
    },
  })

  const createConversation = async (
    conversationData: ConversationCreate
  ): Promise<Conversation | null> => {
    try {
      return await createConversationMutation.mutateAsync(conversationData)
    } catch {
      return null
    }
  }

  const deleteConversation = async (conversationId: string): Promise<boolean> => {
    try {
      await deleteConversationMutation.mutateAsync(conversationId)
      return true
    } catch {
      return false
    }
  }

  return {
    useGetThesisConversations,
    useGetConversationHistory,
    isLoading: createConversationMutation.isPending || deleteConversationMutation.isPending,
    isDeleteLoading: deleteConversationMutation.isPending,
    isCreateLoading: createConversationMutation.isPending,
    createConversation,
    deleteConversation,
  }
}
