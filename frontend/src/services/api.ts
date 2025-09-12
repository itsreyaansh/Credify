import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios';
import { getSession } from 'next-auth/react';
import { ApiConfig, RequestOptions, HttpResponse, HttpError } from '@/types/api';

class ApiService {
  private client: AxiosInstance;
  private config: ApiConfig;

  constructor(config: ApiConfig) {
    this.config = config;
    this.client = axios.create({
      baseURL: config.baseURL,
      timeout: config.timeout || 30000,
      headers: {
        'Content-Type': 'application/json',
        ...config.headers,
      },
    });

    this.setupInterceptors();
  }

  private setupInterceptors() {
    // Request interceptor to add auth token
    this.client.interceptors.request.use(
      async (config) => {
        const session = await getSession();
        if (session?.accessToken) {
          config.headers.Authorization = `Bearer ${session.accessToken}`;
        }
        return config;
      },
      (error) => {
        return Promise.reject(error);
      }
    );

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response: AxiosResponse) => response,
      async (error) => {
        const originalRequest = error.config;

        // Handle 401 unauthorized errors
        if (error.response?.status === 401 && !originalRequest._retry) {
          originalRequest._retry = true;
          
          // Try to refresh token
          try {
            const session = await getSession();
            if (session?.accessToken) {
              originalRequest.headers.Authorization = `Bearer ${session.accessToken}`;
              return this.client(originalRequest);
            }
          } catch (refreshError) {
            // Redirect to login if refresh fails
            if (typeof window !== 'undefined') {
              window.location.href = '/auth/login';
            }
          }
        }

        // Create custom error object
        const customError: HttpError = new Error(
          error.response?.data?.message || 
          error.message || 
          'An error occurred'
        );
        
        customError.response = error.response;
        customError.request = error.request;
        customError.config = error.config;

        return Promise.reject(customError);
      }
    );
  }

  async request<T = any>(
    url: string, 
    options: RequestOptions = {}
  ): Promise<HttpResponse<T>> {
    const config: AxiosRequestConfig = {
      url,
      method: options.method || 'GET',
      headers: options.headers,
      params: options.params,
      data: options.data,
      timeout: options.timeout,
    };

    const response = await this.client.request<T>(config);
    
    return {
      data: response.data,
      status: response.status,
      statusText: response.statusText,
      headers: response.headers,
    };
  }

  async get<T = any>(url: string, params?: Record<string, any>): Promise<HttpResponse<T>> {
    return this.request<T>(url, { method: 'GET', params });
  }

  async post<T = any>(url: string, data?: any): Promise<HttpResponse<T>> {
    return this.request<T>(url, { method: 'POST', data });
  }

  async put<T = any>(url: string, data?: any): Promise<HttpResponse<T>> {
    return this.request<T>(url, { method: 'PUT', data });
  }

  async patch<T = any>(url: string, data?: any): Promise<HttpResponse<T>> {
    return this.request<T>(url, { method: 'PATCH', data });
  }

  async delete<T = any>(url: string): Promise<HttpResponse<T>> {
    return this.request<T>(url, { method: 'DELETE' });
  }

  // File upload method
  async uploadFile<T = any>(
    url: string, 
    file: File, 
    additionalData?: Record<string, any>
  ): Promise<HttpResponse<T>> {
    const formData = new FormData();
    formData.append('file', file);
    
    if (additionalData) {
      Object.keys(additionalData).forEach(key => {
        formData.append(key, additionalData[key]);
      });
    }

    return this.request<T>(url, {
      method: 'POST',
      data: formData,
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  }

  // Batch request method
  async batchRequest<T = any>(requests: Array<{
    url: string;
    options?: RequestOptions;
  }>): Promise<Array<HttpResponse<T>>> {
    const promises = requests.map(({ url, options }) => 
      this.request<T>(url, options)
    );
    
    return Promise.all(promises);
  }

  // Helper method to build URLs with parameters
  buildUrl(template: string, params: Record<string, string | number>): string {
    let url = template;
    Object.entries(params).forEach(([key, value]) => {
      url = url.replace(`{${key}}`, String(value));
    });
    return url;
  }

  // Update base URL
  updateBaseURL(baseURL: string) {
    this.config.baseURL = baseURL;
    this.client.defaults.baseURL = baseURL;
  }

  // Update default headers
  updateHeaders(headers: Record<string, string>) {
    this.config.headers = { ...this.config.headers, ...headers };
    Object.assign(this.client.defaults.headers.common, headers);
  }
}

// Create and export default API instance
const apiConfig: ApiConfig = {
  baseURL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
};

export const apiService = new ApiService(apiConfig);
export default apiService;
