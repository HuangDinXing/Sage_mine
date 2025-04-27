import axios, { type AxiosInstance, type AxiosError } from 'axios';

const API_URL = import.meta.env.VITE_API_URL;

const apiClient: AxiosInstance = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
  // timeout: 10000, // Optional timeout
});

// Request Interceptor
apiClient.interceptors.request.use(
  config => {
    console.log('Starting Request:', config.method?.toUpperCase(), config.url); // Removed data logging for brevity
    return config;
  },
  error => {
    console.error('Request Error Interceptor:', error);
    return Promise.reject(error);
  }
);

// Response Interceptor
apiClient.interceptors.response.use(
  response => {
    console.log('Response Status:', response.status);
    return response;
  },
  (error: AxiosError) => {
    console.error('Response Error Interceptor:', error.response?.status, error.message);
    if (error.response) {
      console.error('Response Data:', error.response.data);
      // TODO: Add global error handling like 401 redirect if needed
    } else if (error.request) {
      console.error('No response received:', error.request);
    } else {
      console.error('Axios config error:', error.message);
    }
    return Promise.reject(error);
  }
);

export default apiClient;
