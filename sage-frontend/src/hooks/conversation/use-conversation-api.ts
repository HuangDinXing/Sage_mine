"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { sendApiRequest } from "@/lib/api/client"
import type {
  ChatRequest,
  ChatResponse,
  Conversation,
  ConversationCreate,
  Message,
} from "@/types/models"

const BASE_URL = "/conversations"

export function useConversationApi() {
  const queryClient = useQueryClient()

  // Query for thesis conversations
  const useGetThesisConversations = (thesisId: string) =>
    useQuery({
      queryKey: ["conversations", "thesis", thesisId],
      queryFn: async () =>
        await sendApiRequest<Conversation[]>(`${BASE_URL}/thesis/${thesisId}`, {
          method: "GET",
        }),
      enabled: Boolean(thesisId),
      gcTime: 0,
    })

  // Query for conversation history
  const useGetConversationHistory = (conversationId: string) =>
    useQuery({
      queryKey: ["conversation", conversationId, "history"],
      queryFn: async () =>
        await sendApiRequest<Message[]>(`${BASE_URL}/${conversationId}/history`, {
          method: "GET",
        }),
      enabled: Boolean(conversationId) && conversationId.trim() !== "",
      gcTime: 0,
    })

  // Create conversation mutation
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
      // Invalidate both thesis and conversations queries
      queryClient.invalidateQueries({ queryKey: ["thesis", thesis_id] })
      queryClient.invalidateQueries({ queryKey: ["conversations", "thesis", thesis_id] })
    },
  })

  // Chat with agent mutation
  const chatMutation = useMutation({
    mutationFn: async ({
      conversationId,
      chatData,
    }: {
      conversationId: string
      chatData: ChatRequest
    }) =>
      await sendApiRequest<ChatResponse>(
        `${BASE_URL}/${conversationId}/chat`,
        {
          method: "POST",
          data: chatData,
        },
        true
      ),
    onSuccess: (data, _) => {
      queryClient.invalidateQueries({
        queryKey: ["conversation", data.conversation.id, "history"],
      })
    },
  })

  // Delete conversation mutation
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
      // Remove the deleted conversation's history from cache immediately
      queryClient.removeQueries({ queryKey: ["conversation", conversationId, "history"] })
      // Invalidate conversation history and all conversations lists
      queryClient.invalidateQueries({ queryKey: ["conversations", "thesis"] })
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
    },
  })

  // Helper methods
  const createConversation = async (
    conversationData: ConversationCreate
  ): Promise<Conversation | null> => {
    try {
      return await createConversationMutation.mutateAsync(conversationData)
    } catch {
      return null
    }
  }

  const sendMessage = async (
    conversationId: string,
    chatData: ChatRequest
  ): Promise<ChatResponse | null> => {
    try {
      return await chatMutation.mutateAsync({
        conversationId,
        chatData,
      })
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
    // Data queries
    useGetThesisConversations,
    useGetConversationHistory,

    // Loading states
    isLoading:
      chatMutation.isPending ||
      deleteConversationMutation.isPending ||
      createConversationMutation.isPending,
    isChatLoading: chatMutation.isPending,
    isDeleteLoading: deleteConversationMutation.isPending,
    isCreateLoading: createConversationMutation.isPending,

    // Methods
    createConversation,
    sendMessage,
    deleteConversation,

    // Raw mutations (for advanced usage)
    createConversationMutation,
    chatMutation,
    deleteConversationMutation,
  }
}
