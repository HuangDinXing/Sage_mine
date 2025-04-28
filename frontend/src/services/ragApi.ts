import type {
  Query,
  RagQueryResponse,
  Conversation,
  ConversationDetail,
  UpdateConversationPayload,
} from '@/models/rag';
import apiClient from './api';
import axios from 'axios';

const RAG_QUERY_URL = '/rag/query';
const CONVERSATIONS_URL = '/conversations';
const CONVERSATION_DETAIL_URL = (id: string) => `/conversations/${id}`;

/**
 * Queries the RAG API with the given query parameters.
 * @param query - The query parameters.
 * @returns The response from the RAG API.
 */
export async function query(query: Query): Promise<RagQueryResponse> {
  console.log(`Calling RAG API for conversation ${query.conversation_id ?? 'new'}`);

  const formData = new FormData();
  formData.append('text', query.text);
  if (query.conversation_id) {
    formData.append('conversation_id', query.conversation_id);
  }
  if (query.file) {
    formData.append('file', query.file);
  }

  try {
    const response = await apiClient.post<RagQueryResponse>(RAG_QUERY_URL, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });

    // Check if the necessary data is present
    if (response.data?.answer && response.data?.conversation?.id) {
      return response.data; // Return the full response object
    } else {
      console.error('Invalid RAG API response format:', response.data);
      // Throw an error for invalid format
      throw new Error('Received an invalid response format from the server.');
    }
  } catch (error) {
    console.error('Error calling RAG API:', error);
    let errorMessage = 'Failed to get response from the server.';
    if (axios.isAxiosError(error)) {
      errorMessage = (error.response?.data as any)?.message || error.message || errorMessage;
    } else if (error instanceof Error) {
      // Use the message from the caught error if it's an Error instance
      errorMessage = error.message;
    }
    // Throw a new error encapsulating the original issue
    throw new Error(`Sorry, an error occurred: ${errorMessage}`);
  }
}

// --- Conversation API Functions ---

/**
 * Fetches all conversations.
 */
export async function getAllConversations(): Promise<Conversation[]> {
  try {
    const response = await apiClient.get<Conversation[]>(CONVERSATIONS_URL);
    return response.data;
  } catch (error) {
    console.error('Error fetching conversations:', error);
    // Throw a more specific error or return empty array
    throw new Error('Failed to fetch conversations.');
  }
}

/**
 * Fetches the details (including messages) for a specific conversation.
 */
export async function getConversationDetail(id: string): Promise<ConversationDetail> {
  try {
    const response = await apiClient.get<ConversationDetail>(CONVERSATION_DETAIL_URL(id));
    // Basic validation
    if (response.data?.id && Array.isArray(response.data.messages)) {
      return response.data;
    } else {
      console.error('Invalid conversation detail response format:', response.data);
      throw new Error('Received invalid conversation detail format.');
    }
  } catch (error) {
    console.error(`Error fetching conversation detail for ID ${id}:`, error);
    throw new Error(`Failed to fetch details for conversation ${id}.`);
  }
}

/**
 * Updates a conversation (e.g., rename).
 */
export async function updateConversation(
  id: string,
  payload: UpdateConversationPayload
): Promise<Conversation> {
  try {
    const response = await apiClient.put<Conversation>(CONVERSATION_DETAIL_URL(id), payload);
    return response.data;
  } catch (error) {
    console.error(`Error updating conversation ID ${id}:`, error);
    throw new Error(`Failed to update conversation ${id}.`);
  }
}

/**
 * Deletes a conversation.
 */
export async function deleteConversation(id: string): Promise<void> {
  try {
    await apiClient.delete(CONVERSATION_DETAIL_URL(id));
  } catch (error) {
    console.error(`Error deleting conversation ID ${id}:`, error);
    throw new Error(`Failed to delete conversation ${id}.`);
  }
}
