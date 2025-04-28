import type {
  Query,
  RagQueryResponse,
  Conversation,
  ConversationDetail,
  UpdateConversationPayload,
} from '@/models/rag';
import apiClient from './api';
import axios from 'axios';

// --- RAG Query ---
const RAG_QUERY_URL = '/rag/query';

export async function query(queryData: Query): Promise<RagQueryResponse> {
  console.log(`Calling RAG API query`);

  const formData = new FormData();
  formData.append('text', queryData.text);
  if (queryData.conversation_id) {
    formData.append('conversation_id', queryData.conversation_id);
  }
  if (queryData.file) {
    formData.append('file', queryData.file);
  }

  try {
    const response = await apiClient.post<RagQueryResponse>(RAG_QUERY_URL, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });

    if (response.data?.answer && response.data?.conversation?.id) {
      return response.data;
    } else {
      console.error('Invalid RAG API response format:', response.data);
      throw new Error('Received an invalid response format from the server.');
    }
  } catch (error) {
    console.error('Error calling RAG API query:', error);
    let errorMessage = 'Failed to get response from the server.';
    if (axios.isAxiosError(error)) {
      errorMessage =
        (error.response?.data as any)?.detail ||
        (error.response?.data as any)?.message ||
        error.message ||
        errorMessage;
    } else if (error instanceof Error) {
      errorMessage = error.message;
    }
    throw new Error(`Sorry, an error occurred: ${errorMessage}`);
  }
}

// --- Conversation Management ---
const CONVERSATIONS_URL = '/conversations';

export async function getAllConversations(): Promise<Conversation[]> {
  try {
    const response = await apiClient.get<Conversation[]>(CONVERSATIONS_URL);
    return response.data;
  } catch (error) {
    console.error('Error fetching conversations:', error);
    throw new Error('Failed to load conversation list.');
  }
}

export async function getConversationDetail(id: string): Promise<ConversationDetail> {
  try {
    const response = await apiClient.get<ConversationDetail>(`${CONVERSATIONS_URL}/${id}`);
    return response.data;
  } catch (error) {
    console.error(`Error fetching conversation detail for ${id}:`, error);
    throw new Error('Failed to load conversation details.');
  }
}

export async function updateConversation(
  id: string,
  payload: UpdateConversationPayload
): Promise<Conversation> {
  try {
    const response = await apiClient.put<Conversation>(`${CONVERSATIONS_URL}/${id}`, payload);
    return response.data;
  } catch (error) {
    console.error(`Error updating conversation ${id}:`, error);
    throw new Error('Failed to rename conversation.');
  }
}

export async function deleteConversation(id: string): Promise<void> {
  try {
    await apiClient.delete(`${CONVERSATIONS_URL}/${id}`);
  } catch (error) {
    console.error(`Error deleting conversation ${id}:`, error);
    throw new Error('Failed to delete conversation.');
  }
}
