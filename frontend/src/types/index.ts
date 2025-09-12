// User and authentication types
export interface User {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  organization?: string;
  is_active: boolean;
  created_at: string;
  last_login?: string;
  avatar_url?: string;
}

export type UserRole = 'user' | 'admin' | 'institution';

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  name: string;
  role?: UserRole;
  organization?: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

// Certificate types
export interface Certificate {
  id: string;
  certificate_number: string;
  student_name: string;
  course_name: string;
  institution_name: string;
  issue_date: string;
  completion_date?: string;
  status: CertificateStatus;
  verification_status: VerificationStatus;
  file_url?: string;
  extra_data?: Record<string, any>;
  created_at: string;
  updated_at: string;
  verified_at?: string;
  issuer_id?: string;
}

export type CertificateStatus = 'active' | 'revoked' | 'expired';
export type VerificationStatus = 'verified' | 'pending' | 'invalid' | 'fraud_detected';

export interface CertificateUploadRequest {
  certificate_number: string;
  student_name: string;
  course_name: string;
  institution_name: string;
  issue_date: string;
  completion_date?: string;
  extra_data?: Record<string, any>;
}

export interface CertificateVerifyRequest {
  certificate_number: string;
}

export interface CertificateVerifyResponse {
  certificate: Certificate | null;
  is_valid: boolean;
  verification_status: VerificationStatus;
  message: string;
  verification_details?: {
    verified_at: string;
    verification_method: string;
    confidence_score?: number;
  };
}

export interface CertificateSearchParams {
  query?: string;
  status?: CertificateStatus;
  verification_status?: VerificationStatus;
  institution?: string;
  date_from?: string;
  date_to?: string;
  page?: number;
  limit?: number;
}

// Fraud detection types
export interface FraudDetection {
  id: string;
  certificate_id: string;
  fraud_type: FraudType;
  confidence_score: number;
  detection_method: string;
  details: Record<string, any>;
  status: FraudStatus;
  reviewed_by?: string;
  reviewed_at?: string;
  notes?: string;
  created_at: string;
}

export type FraudType = 
  | 'duplicate_certificate' 
  | 'invalid_institution' 
  | 'suspicious_pattern' 
  | 'forged_document' 
  | 'other';

export type FraudStatus = 'detected' | 'confirmed' | 'false_positive' | 'under_review';

// AI and OCR types
export interface OCRRequest {
  file: File;
}

export interface OCRResponse {
  extracted_text: string;
  confidence_score: number;
  processing_time: number;
  detected_fields?: Record<string, string>;
}

export interface FraudAnalysisRequest {
  certificate_data: Partial<Certificate>;
  image_data?: string;
}

export interface FraudAnalysisResponse {
  fraud_probability: number;
  risk_factors: string[];
  recommendations: string[];
  analysis_details: Record<string, any>;
}

// Organization types
export interface Organization {
  id: string;
  name: string;
  type: OrganizationType;
  status: OrganizationStatus;
  contact_email: string;
  website?: string;
  verified: boolean;
  created_at: string;
  updated_at: string;
}

export type OrganizationType = 'university' | 'college' | 'institute' | 'school' | 'training_center' | 'other';
export type OrganizationStatus = 'active' | 'suspended' | 'pending';

// Analytics and statistics types
export interface DashboardStats {
  total_certificates: number;
  verified_certificates: number;
  pending_verification: number;
  fraud_detected: number;
  active_users: number;
  verified_institutions: number;
  recent_activity: ActivityItem[];
}

export interface ActivityItem {
  id: string;
  type: ActivityType;
  description: string;
  user_id?: string;
  certificate_id?: string;
  timestamp: string;
  metadata?: Record<string, any>;
}

export type ActivityType = 
  | 'certificate_uploaded' 
  | 'certificate_verified' 
  | 'fraud_detected' 
  | 'user_registered' 
  | 'organization_verified';

export interface AnalyticsData {
  period: string;
  certificates_issued: number;
  verification_requests: number;
  fraud_detection_rate: number;
  top_institutions: Array<{
    name: string;
    count: number;
  }>;
  verification_trends: Array<{
    date: string;
    verifications: number;
    fraud_detected: number;
  }>;
}

// API response types
export interface ApiResponse<T = any> {
  data: T;
  message?: string;
  success: boolean;
}

export interface PaginatedResponse<T = any> {
  data: T[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    pages: number;
    has_next: boolean;
    has_prev: boolean;
  };
}

export interface ApiError {
  message: string;
  code?: string;
  details?: Record<string, any>;
}

// Form types
export interface FormField {
  name: string;
  label: string;
  type: 'text' | 'email' | 'password' | 'select' | 'textarea' | 'file' | 'date';
  required?: boolean;
  placeholder?: string;
  options?: Array<{ value: string; label: string }>;
  validation?: {
    pattern?: string;
    min?: number;
    max?: number;
    minLength?: number;
    maxLength?: number;
  };
}

// UI state types
export interface LoadingState {
  isLoading: boolean;
  operation?: string;
  progress?: number;
}

export interface NotificationState {
  type: 'success' | 'error' | 'warning' | 'info';
  title: string;
  message: string;
  duration?: number;
}

// Search and filter types
export interface SearchFilters {
  query?: string;
  category?: string;
  status?: string;
  dateRange?: {
    from: string;
    to: string;
  };
  sortBy?: string;
  sortOrder?: 'asc' | 'desc';
}

export interface TableColumn<T = any> {
  key: keyof T;
  label: string;
  sortable?: boolean;
  filterable?: boolean;
  render?: (value: any, record: T) => React.ReactNode;
}

// Export all types as a namespace
export * from './auth';
export * from './api';
