/**
 * Credify API Client for Frontend Integration
 * Smart India Hackathon 2025 - Team GenuineGurus
 * 
 * This file provides easy integration with the Credify backend API
 * for web applications, mobile apps, and other frontend clients.
 */

class CredifyAPIClient {
    constructor(baseURL = 'http://localhost:8000', apiKey = null) {
        this.baseURL = baseURL;
        this.apiKey = apiKey;
        this.authToken = null;
    }

    /**
     * Set authentication token
     */
    setAuthToken(token) {
        this.authToken = token;
    }

    /**
     * Make authenticated API request
     */
    async makeRequest(endpoint, method = 'GET', data = null) {
        const headers = {
            'Content-Type': 'application/json',
        };

        if (this.authToken) {
            headers['Authorization'] = `Bearer ${this.authToken}`;
        }

        if (this.apiKey) {
            headers['X-API-Key'] = this.apiKey;
        }

        const config = {
            method,
            headers,
        };

        if (data && (method === 'POST' || method === 'PUT' || method === 'PATCH')) {
            config.body = JSON.stringify(data);
        }

        try {
            const response = await fetch(`${this.baseURL}${endpoint}`, config);
            
            if (!response.ok) {
                throw new Error(`API Error: ${response.status} ${response.statusText}`);
            }

            return await response.json();
        } catch (error) {
            console.error('API Request Failed:', error);
            throw error;
        }
    }

    // Authentication Methods
    async login(email, password) {
        const response = await this.makeRequest('/api/auth/login', 'POST', {
            email,
            password
        });
        
        if (response.access_token) {
            this.setAuthToken(response.access_token);
        }
        
        return response;
    }

    async register(userData) {
        return await this.makeRequest('/api/auth/register', 'POST', userData);
    }

    async logout() {
        const response = await this.makeRequest('/api/auth/logout', 'POST');
        this.authToken = null;
        return response;
    }

    // Certificate Verification Methods
    async verifyCertificate(certificateData) {
        return await this.makeRequest('/api/certificates/verify', 'POST', certificateData);
    }

    async uploadCertificate(formData) {
        // For file uploads, we need to handle FormData differently
        const headers = {};
        
        if (this.authToken) {
            headers['Authorization'] = `Bearer ${this.authToken}`;
        }

        const response = await fetch(`${this.baseURL}/api/certificates/upload`, {
            method: 'POST',
            headers,
            body: formData // FormData object
        });

        if (!response.ok) {
            throw new Error(`Upload Error: ${response.status} ${response.statusText}`);
        }

        return await response.json();
    }

    async getCertificateStatus(certificateId) {
        return await this.makeRequest(`/api/certificates/${certificateId}/status`);
    }

    async getCertificateHistory(certificateId) {
        return await this.makeRequest(`/api/certificates/${certificateId}/history`);
    }

    // SIH Demo Methods for Judges
    async getDemoOverview() {
        return await this.makeRequest('/api/sih-demo/');
    }

    async getLiveStats() {
        return await this.makeRequest('/api/sih-demo/live-stats');
    }

    async runFraudSimulation(scenario, parameters = {}) {
        return await this.makeRequest('/api/sih-demo/fraud-simulation', 'POST', {
            scenario,
            parameters
        });
    }

    async calculateImpact(days = 30, includeProjections = true) {
        return await this.makeRequest('/api/sih-demo/impact-calculator', 'POST', {
            time_period_days: days,
            include_projections: includeProjections
        });
    }

    async startJudgeChallenge(judgeInfo) {
        return await this.makeRequest('/api/sih-demo/judge-challenge/start', 'POST', judgeInfo);
    }

    async submitChallengeAnswer(challengeId, certificateData) {
        return await this.makeRequest('/api/sih-demo/judge-challenge/submit', 'POST', {
            challenge_id: challengeId,
            ...certificateData
        });
    }

    // Admin Methods
    async getSystemHealth() {
        return await this.makeRequest('/health');
    }

    async getAnalytics(period = '30d') {
        return await this.makeRequest(`/api/admin/analytics?period=${period}`);
    }

    async getUserStats() {
        return await this.makeRequest('/api/admin/users/stats');
    }

    async getOrganizations() {
        return await this.makeRequest('/api/admin/organizations');
    }

    // AI Services
    async extractTextFromCertificate(fileData, language = 'en') {
        const formData = new FormData();
        formData.append('file', fileData);
        formData.append('language', language);

        const headers = {};
        if (this.authToken) {
            headers['Authorization'] = `Bearer ${this.authToken}`;
        }

        const response = await fetch(`${this.baseURL}/api/ai/ocr/extract`, {
            method: 'POST',
            headers,
            body: formData
        });

        if (!response.ok) {
            throw new Error(`OCR Error: ${response.status} ${response.statusText}`);
        }

        return await response.json();
    }

    async analyzeFraud(certificateId, detectionTypes = ['tampering', 'duplicate']) {
        return await this.makeRequest('/api/ai/fraud-detection/analyze', 'POST', {
            certificate_id: certificateId,
            detection_types: detectionTypes
        });
    }

    // Utility Methods
    isAuthenticated() {
        return this.authToken !== null;
    }

    clearAuth() {
        this.authToken = null;
    }
}

// Export for different module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CredifyAPIClient;
}

if (typeof window !== 'undefined') {
    window.CredifyAPIClient = CredifyAPIClient;
}

// Usage Examples:
/*
// Initialize client
const client = new CredifyAPIClient('http://localhost:8000');

// Login
await client.login('admin@credify.gov.in', 'admin123');

// Verify certificate
const result = await client.verifyCertificate({
    certificate_number: 'CERT123456',
    student_name: 'John Doe',
    institution: 'IIT Bombay'
});

// Upload certificate file
const fileInput = document.getElementById('certificateFile');
const formData = new FormData();
formData.append('certificate', fileInput.files[0]);
const uploadResult = await client.uploadCertificate(formData);

// Run SIH Demo
const liveStats = await client.getLiveStats();
const fraudDemo = await client.runFraudSimulation('fake_certificate');
const impact = await client.calculateImpact(30);
*/
