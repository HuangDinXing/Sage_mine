import type { Query, RagQueryResponse } from '@/models/rag';
import apiClient from './api';
import axios from 'axios'; // Keep for isAxiosError

const RAG_QUERY_URL = '/rag/query';

export async function query(query: Query): Promise<string> {
  console.log(`Calling RAG API for user ${query.user_id}`);

  const formData = new FormData();
  formData.append('text', query.text);
  formData.append('user_id', query.user_id);
  if (query.file) {
    formData.append('file', query.file);
  }

  try {
    const response = await apiClient.post<RagQueryResponse>(RAG_QUERY_URL, formData, {
      headers: {
        // Override Content-Type for FormData
        'Content-Type': 'multipart/form-data',
      },
    });

    if (response.data?.answer) {
      return response.data.answer;
    } else {
      console.error('Invalid RAG API response format:', response.data);
      return 'Received an invalid response format from the server.';
    }
  } catch (error) {
    console.error('Error calling RAG API:', error);
    let errorMessage = 'Failed to get response from the server.';
    if (axios.isAxiosError(error)) {
      // Try to get message from response data, fallback to axios error message
      errorMessage = (error.response?.data as any)?.message || error.message || errorMessage;
    } else if (error instanceof Error) {
      errorMessage = error.message;
    }
    return `Sorry, an error occurred: ${errorMessage}`;
  }
}
