import type { Query, RagQueryResponse } from '@/models/rag';
import apiClient from './api';
import axios from 'axios';

const RAG_QUERY_URL = '/rag/query';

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
