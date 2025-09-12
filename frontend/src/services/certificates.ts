import apiService from './api';
import {
  Certificate,
  CertificateUploadRequest,
  CertificateVerifyRequest,
  CertificateVerifyResponse,
  CertificateSearchParams,
  PaginatedResponse,
  OCRRequest,
  OCRResponse,
  FraudAnalysisRequest,
  FraudAnalysisResponse,
} from '@/types';

export class CertificateService {
  /**
   * Get list of certificates with pagination and filters
   */
  async getCertificates(params: CertificateSearchParams = {}): Promise<PaginatedResponse<Certificate>> {
    const response = await apiService.get<PaginatedResponse<Certificate>>('/certificates', params);
    return response.data;
  }

  /**
   * Get certificate by ID
   */
  async getCertificateById(id: string): Promise<Certificate> {
    const url = apiService.buildUrl('/certificates/{id}', { id });
    const response = await apiService.get<Certificate>(url);
    return response.data;
  }

  /**
   * Upload/create new certificate
   */
  async uploadCertificate(certificateData: CertificateUploadRequest): Promise<Certificate> {
    const response = await apiService.post<Certificate>('/certificates', certificateData);
    return response.data;
  }

  /**
   * Upload certificate file
   */
  async uploadCertificateFile(file: File, additionalData?: Record<string, any>): Promise<Certificate> {
    const response = await apiService.uploadFile<Certificate>('/certificates/upload', file, additionalData);
    return response.data;
  }

  /**
   * Batch upload certificates
   */
  async batchUploadCertificates(file: File): Promise<{ successful: Certificate[]; failed: any[] }> {
    const response = await apiService.uploadFile<{ successful: Certificate[]; failed: any[] }>(
      '/certificates/batch',
      file
    );
    return response.data;
  }

  /**
   * Update certificate
   */
  async updateCertificate(id: string, updates: Partial<Certificate>): Promise<Certificate> {
    const url = apiService.buildUrl('/certificates/{id}', { id });
    const response = await apiService.put<Certificate>(url, updates);
    return response.data;
  }

  /**
   * Delete certificate
   */
  async deleteCertificate(id: string): Promise<void> {
    const url = apiService.buildUrl('/certificates/{id}', { id });
    await apiService.delete(url);
  }

  /**
   * Verify certificate by number
   */
  async verifyCertificate(request: CertificateVerifyRequest): Promise<CertificateVerifyResponse> {
    const response = await apiService.post<CertificateVerifyResponse>('/certificates/verify', request);
    return response.data;
  }

  /**
   * Public certificate verification (no auth required)
   */
  async publicVerifyCertificate(certificateNumber: string): Promise<CertificateVerifyResponse> {
    const response = await apiService.post<CertificateVerifyResponse>('/public/verify', {
      certificate_number: certificateNumber,
    });
    return response.data;
  }

  /**
   * Search certificates publicly
   */
  async publicSearchCertificates(query: string, filters?: Record<string, any>): Promise<Certificate[]> {
    const params = { query, ...filters };
    const response = await apiService.get<Certificate[]>('/public/search', params);
    return response.data;
  }

  /**
   * Get public certificate details
   */
  async getPublicCertificate(id: string): Promise<Certificate> {
    const url = apiService.buildUrl('/public/certificate/{id}', { id });
    const response = await apiService.get<Certificate>(url);
    return response.data;
  }

  /**
   * Get certificate analytics
   */
  async getCertificateAnalytics(period?: string): Promise<any> {
    const params = period ? { period } : {};
    const response = await apiService.get('/certificates/analytics', params);
    return response.data;
  }

  /**
   * Update certificate status (admin only)
   */
  async updateCertificateStatus(
    id: string,
    status: 'active' | 'revoked' | 'expired',
    reason?: string
  ): Promise<Certificate> {
    const url = apiService.buildUrl('/certificates/{id}/status', { id });
    const response = await apiService.patch<Certificate>(url, { status, reason });
    return response.data;
  }

  /**
   * OCR text extraction from certificate image
   */
  async extractTextFromImage(file: File): Promise<OCRResponse> {
    const response = await apiService.uploadFile<OCRResponse>('/ai/ocr', file);
    return response.data;
  }

  /**
   * Fraud detection analysis
   */
  async analyzeFraud(request: FraudAnalysisRequest): Promise<FraudAnalysisResponse> {
    const response = await apiService.post<FraudAnalysisResponse>('/ai/fraud-detect', request);
    return response.data;
  }

  /**
   * Batch process certificates for fraud detection
   */
  async batchProcessCertificates(certificateIds: string[]): Promise<{ processed: string[]; failed: string[] }> {
    const response = await apiService.post<{ processed: string[]; failed: string[] }>(
      '/ai/batch-process',
      { certificate_ids: certificateIds }
    );
    return response.data;
  }

  /**
   * Get AI processing status
   */
  async getAIStatus(): Promise<{ status: string; queue_size: number; processing_time: number }> {
    const response = await apiService.get<{ status: string; queue_size: number; processing_time: number }>(
      '/ai/status'
    );
    return response.data;
  }

  /**
   * Download certificate as PDF
   */
  async downloadCertificate(id: string): Promise<Blob> {
    const url = apiService.buildUrl('/certificates/{id}/download', { id });
    const response = await apiService.get(url, { responseType: 'blob' });
    return response.data;
  }

  /**
   * Generate certificate share link
   */
  async generateShareLink(id: string, expiresIn?: number): Promise<{ share_url: string; expires_at: string }> {
    const url = apiService.buildUrl('/certificates/{id}/share', { id });
    const data = expiresIn ? { expires_in: expiresIn } : {};
    const response = await apiService.post<{ share_url: string; expires_at: string }>(url, data);
    return response.data;
  }

  /**
   * Get certificate by share token
   */
  async getCertificateByShareToken(token: string): Promise<Certificate> {
    const response = await apiService.get<Certificate>(`/public/shared/${token}`);
    return response.data;
  }

  /**
   * Report fraudulent certificate
   */
  async reportFraud(certificateId: string, reason: string, evidence?: File[]): Promise<void> {
    const formData = new FormData();
    formData.append('certificate_id', certificateId);
    formData.append('reason', reason);
    
    if (evidence) {
      evidence.forEach((file, index) => {
        formData.append(`evidence_${index}`, file);
      });
    }

    await apiService.post('/certificates/report-fraud', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  }

  /**
   * Get certificate verification history
   */
  async getVerificationHistory(certificateId: string): Promise<any[]> {
    const url = apiService.buildUrl('/certificates/{id}/verification-history', { id: certificateId });
    const response = await apiService.get<any[]>(url);
    return response.data;
  }

  /**
   * Bulk verify certificates
   */
  async bulkVerifyCertificates(certificateNumbers: string[]): Promise<CertificateVerifyResponse[]> {
    const response = await apiService.post<CertificateVerifyResponse[]>('/certificates/bulk-verify', {
      certificate_numbers: certificateNumbers,
    });
    return response.data;
  }
}

// Create and export singleton instance
export const certificateService = new CertificateService();
export default certificateService;
