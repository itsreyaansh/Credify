export interface ApiConfig {
  baseURL: string;
  timeout?: number;
  headers?: Record<string, string>;
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH';
  headers?: Record<string, string>;
  params?: Record<string, any>;
  data?: any;
  timeout?: number;
}

export interface HttpResponse<T = any> {
  data: T;
  status: number;
  statusText: string;
  headers: Record<string, string>;
}

export interface HttpError extends Error {
  response?: {
    data: any;
    status: number;
    statusText: string;
    headers: Record<string, string>;
  };
  request?: any;
  config?: any;
}

// Endpoint configurations
export interface EndpointConfig {
  url: string;
  method: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH';
  auth?: boolean;
  timeout?: number;
  cache?: boolean | number;
}

export const API_ENDPOINTS = {
  // Auth endpoints
  auth: {
    login: { url: '/auth/login', method: 'POST' },
    register: { url: '/auth/register', method: 'POST' },
    refresh: { url: '/auth/refresh', method: 'POST', auth: true },
    logout: { url: '/auth/logout', method: 'POST', auth: true },
    me: { url: '/auth/me', method: 'GET', auth: true },
  },

  // Certificate endpoints
  certificates: {
    list: { url: '/certificates', method: 'GET', auth: true },
    create: { url: '/certificates', method: 'POST', auth: true },
    get: { url: '/certificates/{id}', method: 'GET', auth: true },
    update: { url: '/certificates/{id}', method: 'PUT', auth: true },
    delete: { url: '/certificates/{id}', method: 'DELETE', auth: true },
    verify: { url: '/certificates/verify', method: 'POST' },
    batch_upload: { url: '/certificates/batch', method: 'POST', auth: true },
    analytics: { url: '/certificates/analytics', method: 'GET', auth: true },
  },

  // Public endpoints
  public: {
    verify: { url: '/public/verify', method: 'POST' },
    search: { url: '/public/search', method: 'GET' },
    institutions: { url: '/public/institutions', method: 'GET' },
    stats: { url: '/public/stats', method: 'GET' },
    certificate: { url: '/public/certificate/{id}', method: 'GET' },
    health: { url: '/public/health', method: 'GET' },
  },

  // Admin endpoints
  admin: {
    dashboard: { url: '/admin/dashboard', method: 'GET', auth: true },
    users: { url: '/admin/users', method: 'GET', auth: true },
    createUser: { url: '/admin/users', method: 'POST', auth: true },
    updateUser: { url: '/admin/users/{id}', method: 'PUT', auth: true },
    deleteUser: { url: '/admin/users/{id}', method: 'DELETE', auth: true },
    organizations: { url: '/admin/organizations', method: 'GET', auth: true },
    createOrganization: { url: '/admin/organizations', method: 'POST', auth: true },
    analytics: { url: '/admin/analytics', method: 'GET', auth: true },
    fraud_reports: { url: '/admin/fraud-reports', method: 'GET', auth: true },
    reviewFraud: { url: '/admin/fraud-reports/{id}/review', method: 'POST', auth: true },
    health: { url: '/admin/health', method: 'GET', auth: true },
  },

  // AI endpoints
  ai: {
    ocr: { url: '/ai/ocr', method: 'POST', auth: true },
    fraud_detect: { url: '/ai/fraud-detect', method: 'POST', auth: true },
    status: { url: '/ai/status', method: 'GET', auth: true },
    batch_process: { url: '/ai/batch-process', method: 'POST', auth: true },
    retrain: { url: '/ai/retrain', method: 'POST', auth: true },
    analytics: { url: '/ai/analytics', method: 'GET', auth: true },
  },
} as const;

export type ApiEndpoints = typeof API_ENDPOINTS;
