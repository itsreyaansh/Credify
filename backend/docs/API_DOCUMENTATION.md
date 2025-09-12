# 📚 Credify API Documentation

**Smart India Hackathon 2025 - Team GenuineGurus**  
**Complete API Reference for Certificate Verification Platform**

---

## 🌟 API Overview

The Credify API provides comprehensive certificate verification services with AI-powered fraud detection, multi-language support, and blockchain integration. All endpoints follow RESTful conventions with JSON payloads.

### Base URLs
- **Development**: `http://localhost:8000`
- **Production**: `https://api.credify.gov.in`
- **SIH Demo**: `http://localhost:8000/api/sih-demo`

### Authentication
Most endpoints require JWT authentication. Include the token in the Authorization header:
```http
Authorization: Bearer YOUR_JWT_TOKEN
```

---

## 🔐 Authentication Endpoints

### POST `/api/auth/login`
Authenticate user and receive JWT tokens.

**Request Body:**
```json
{
    "email": "admin@credify.gov.in",
    "password": "admin123"
}
```

**Response:**
```json
{
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
    "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
    "token_type": "bearer",
    "expires_in": 3600,
    "user": {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "email": "admin@credify.gov.in",
        "full_name": "Super Administrator",
        "role": "central_admin",
        "organization": null
    }
}
```

### POST `/api/auth/register`
Register a new user account.

**Request Body:**
```json
{
    "full_name": "John Doe",
    "email": "john.doe@example.com",
    "password": "SecurePassword123",
    "phone": "+91-9876543210",
    "role": "public_user",
    "organization_id": null
}
```

### POST `/api/auth/refresh`
Refresh access token using refresh token.

**Request Body:**
```json
{
    "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

### POST `/api/auth/logout`
Logout and invalidate tokens.

**Headers:** `Authorization: Bearer TOKEN`

---

## 🎓 Certificate Verification Endpoints

### POST `/api/certificates/verify`
Verify certificate authenticity using provided details.

**Headers:** `Authorization: Bearer TOKEN` (Optional for public access)

**Request Body:**
```json
{
    "certificate_number": "CERT123456789",
    "student_name": "Priya Sharma",
    "institution": "IIT Bombay",
    "course": "Bachelor of Technology",
    "graduation_year": 2023,
    "verification_type": "basic"
}
```

**Response:**
```json
{
    "verification_id": "VR-20250912-ABCD123",
    "is_authentic": true,
    "confidence_score": 0.96,
    "verification_status": "VERIFIED",
    "processing_time_ms": 245,
    "details": {
        "certificate_found": true,
        "institution_verified": true,
        "student_match": true,
        "issue_date_valid": true,
        "blockchain_anchored": true
    },
    "fraud_indicators": [],
    "verification_history": {
        "total_verifications": 25,
        "last_verified": "2025-03-15T10:30:00Z",
        "verified_by_states": ["MH", "DL", "KA"]
    },
    "timestamp": "2025-09-12T10:51:00Z"
}
```

### POST `/api/certificates/upload`
Upload certificate image/PDF for OCR and verification.

**Headers:** `Authorization: Bearer TOKEN`  
**Content-Type:** `multipart/form-data`

**Form Data:**
```
certificate: file (PDF, JPG, PNG, WebP up to 10MB)
language: string (optional, default: "en")
confidence_threshold: float (optional, default: 0.8)
```

**Response:**
```json
{
    "upload_id": "UP-20250912-XYZ789",
    "file_info": {
        "filename": "certificate.pdf",
        "size_bytes": 2458624,
        "mime_type": "application/pdf",
        "upload_time": "2025-09-12T10:51:00Z"
    },
    "ocr_results": {
        "extracted_text": "Bachelor of Technology\nIndian Institute of Technology Bombay...",
        "confidence": 0.94,
        "language_detected": "en",
        "fields_extracted": {
            "student_name": "Priya Sharma",
            "certificate_number": "CERT123456789",
            "institution": "IIT Bombay",
            "course": "Bachelor of Technology",
            "issue_date": "2023-05-15"
        }
    },
    "verification_result": {
        "is_authentic": true,
        "confidence_score": 0.92,
        "fraud_indicators": []
    },
    "processing_time_ms": 1847
}
```

### GET `/api/certificates/{certificate_id}/status`
Get verification status and history for a certificate.

**Headers:** `Authorization: Bearer TOKEN`

**Response:**
```json
{
    "certificate_id": "550e8400-e29b-41d4-a716-446655440000",
    "status": "VERIFIED",
    "current_verification": {
        "verified_at": "2025-09-12T10:51:00Z",
        "verified_by": "john.doe@example.com",
        "confidence_score": 0.96,
        "is_authentic": true
    },
    "verification_history": [
        {
            "verification_id": "VR-20250912-ABCD123",
            "verified_at": "2025-09-12T10:51:00Z",
            "verified_by": "admin@credify.gov.in",
            "result": "AUTHENTIC",
            "confidence": 0.96
        }
    ],
    "fraud_alerts": [],
    "blockchain_records": [
        {
            "transaction_hash": "0x1234567890abcdef...",
            "block_number": 12345678,
            "network": "polygon-mumbai"
        }
    ]
}
```

### POST `/api/certificates/batch-verify`
Verify multiple certificates in a single request.

**Headers:** `Authorization: Bearer TOKEN`

**Request Body:**
```json
{
    "certificates": [
        {
            "certificate_number": "CERT123456789",
            "student_name": "Priya Sharma",
            "institution": "IIT Bombay"
        },
        {
            "certificate_number": "CERT987654321",
            "student_name": "Rahul Kumar",
            "institution": "IIT Delhi"
        }
    ],
    "priority": "normal",
    "notification_webhook": "https://your-app.com/webhook/verification"
}
```

**Response:**
```json
{
    "batch_id": "BATCH-20250912-ABC123",
    "total_certificates": 2,
    "status": "processing",
    "estimated_completion": "2025-09-12T10:53:00Z",
    "results": [
        {
            "certificate_number": "CERT123456789",
            "status": "completed",
            "is_authentic": true,
            "confidence_score": 0.96
        },
        {
            "certificate_number": "CERT987654321",
            "status": "processing",
            "estimated_completion": "30 seconds"
        }
    ]
}
```

---

## 🤖 AI Services Endpoints

### POST `/api/ai/ocr/extract`
Extract text from certificate images using advanced OCR.

**Headers:** `Authorization: Bearer TOKEN`  
**Content-Type:** `multipart/form-data`

**Form Data:**
```
file: image/PDF file
language: string (optional: "en", "hi", "bn", "ta", "te")
confidence_threshold: float (default: 0.8)
```

**Response:**
```json
{
    "request_id": "OCR-20250912-DEF456",
    "status": "completed",
    "extracted_data": {
        "raw_text": "Bachelor of Technology\nIndian Institute of Technology Bombay...",
        "structured_fields": {
            "student_name": {
                "value": "Priya Sharma",
                "confidence": 0.98,
                "bounding_box": [123, 456, 234, 478]
            },
            "certificate_number": {
                "value": "CERT123456789",
                "confidence": 0.95,
                "bounding_box": [345, 567, 456, 589]
            },
            "institution": {
                "value": "IIT Bombay",
                "confidence": 0.97,
                "bounding_box": [234, 345, 456, 367]
            }
        }
    },
    "processing_details": {
        "language": "en",
        "confidence_threshold": 0.8,
        "processing_time_ms": 1200,
        "ocr_engine": "Tesseract OCR v5.0"
    }
}
```

### POST `/api/ai/fraud-detection/analyze`
Analyze certificate for fraud using AI models.

**Headers:** `Authorization: Bearer TOKEN`

**Request Body:**
```json
{
    "certificate_id": "550e8400-e29b-41d4-a716-446655440000",
    "detection_types": ["tampering", "duplicate", "format_inconsistency"],
    "sensitivity": "medium"
}
```

**Response:**
```json
{
    "analysis_id": "FA-20250912-GHI789",
    "fraud_detected": false,
    "overall_confidence": 0.96,
    "risk_level": "LOW",
    "analysis_results": {
        "tampering_detection": {
            "detected": false,
            "confidence": 0.98,
            "indicators": []
        },
        "duplicate_detection": {
            "detected": false,
            "confidence": 0.95,
            "similar_certificates": []
        },
        "format_analysis": {
            "valid_format": true,
            "confidence": 0.97,
            "anomalies": []
        }
    },
    "ai_explanation": {
        "decision_factors": [
            "Consistent font usage throughout document",
            "Valid security features detected",
            "Institution seal matches database"
        ],
        "suspicious_elements": [],
        "confidence_breakdown": {
            "visual_analysis": 0.98,
            "text_analysis": 0.95,
            "metadata_analysis": 0.97
        }
    }
}
```

### POST `/api/ai/batch-process`
Process multiple certificates with AI services.

**Headers:** `Authorization: Bearer TOKEN`

**Request Body:**
```json
{
    "certificate_ids": [
        "550e8400-e29b-41d4-a716-446655440000",
        "550e8400-e29b-41d4-a716-446655440001"
    ],
    "operations": ["ocr", "fraud_detection"],
    "priority": "high"
}
```

---

## 🎪 SIH Demo Endpoints

### GET `/api/sih-demo/`
Get overview of SIH demo capabilities and features.

**Response:**
```json
{
    "platform": "Credify Certificate Verification System",
    "team": "GenuineGurus",
    "hackathon": "Smart India Hackathon 2025",
    "problem_statement": "Government of Jharkhand - Authenticity Validator for Academia",
    "demo_features": [
        {
            "name": "Interactive Judge Challenge",
            "description": "Test the system with your own certificates",
            "endpoint": "/judge-challenge/start"
        },
        {
            "name": "Live Fraud Simulation",
            "description": "Watch real-time fraud detection in action",
            "endpoint": "/fraud-simulation"
        }
    ],
    "key_capabilities": [
        "98.4% verification accuracy",
        "Sub-second processing time",
        "Cross-state verification",
        "AI-powered fraud detection"
    ]
}
```

### GET `/api/sih-demo/live-stats`
Get real-time system statistics for live demonstration.

**Response:**
```json
{
    "success": true,
    "data": {
        "verification_speed_ms": 247,
        "confidence_score": 0.96,
        "fraud_indicators": [
            "Document structure analysis",
            "Font consistency check",
            "Security feature validation"
        ],
        "processing_stages": [
            {
                "stage": "OCR Processing",
                "status": "completed",
                "time_ms": 156,
                "confidence": 0.94
            },
            {
                "stage": "Fraud Detection",
                "status": "completed",
                "time_ms": 91,
                "confidence": 0.98
            }
        ],
        "blockchain_hash": "0x1a2b3c4d5e6f7890...",
        "ai_analysis": {
            "models_used": 3,
            "total_parameters": "2.1M",
            "inference_time": 91
        }
    },
    "message": "Live system statistics retrieved successfully",
    "timestamp": "2025-09-12T10:51:07Z"
}
```

### POST `/api/sih-demo/fraud-simulation`
Run interactive fraud detection simulation for presentation.

**Request Body:**
```json
{
    "scenario": "fake_certificate",
    "parameters": {
        "fraud_type": "document_tampering",
        "difficulty": "medium"
    },
    "real_time_updates": true
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "simulation_id": "SIM-20250912-ABC123",
        "scenario": "fake_certificate",
        "results": {
            "fraud_detected": true,
            "confidence": 0.89,
            "detection_time_ms": 234,
            "fraud_type": "document_tampering"
        },
        "ai_explanation": {
            "primary_indicators": [
                "Font inconsistency detected",
                "Invalid security watermark",
                "Suspicious modification patterns"
            ],
            "confidence_breakdown": {
                "visual_analysis": 0.92,
                "text_analysis": 0.85,
                "metadata_analysis": 0.91
            }
        },
        "demo_insights": {
            "processing_stages": 4,
            "ai_models_triggered": ["CNN", "NLP", "Graph Neural Network"],
            "blockchain_verification": false
        }
    },
    "message": "Fraud simulation completed successfully"
}
```

### POST `/api/sih-demo/impact-calculator`
Calculate comprehensive platform impact metrics.

**Request Body:**
```json
{
    "time_period_days": 30,
    "include_projections": true
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "time_period_days": 30,
        "usage_statistics": {
            "total_verifications": 125000,
            "daily_average": 4167,
            "fraud_detected": 18750,
            "fraud_prevented": 18750,
            "accuracy_rate": 98.4,
            "false_positive_rate": 1.2
        },
        "economic_impact": {
            "cost_savings_inr": 62500000,
            "fraud_prevention_value_inr": 468750000,
            "total_economic_benefit_inr": 531250000,
            "cost_per_verification_inr": 15,
            "roi_percentage": 2750.0
        },
        "time_savings": {
            "manual_hours_saved": 312500,
            "equivalent_full_time_positions": 130,
            "average_verification_time_seconds": 3.2,
            "time_efficiency_gain_percentage": 99.8
        },
        "societal_impact": {
            "institutions_protected": 1247,
            "students_verified": 125000,
            "employers_served": 41667,
            "fake_institutions_identified": 938,
            "trust_score_improvement": 95.8,
            "government_efficiency_gain": 87.5
        }
    }
}
```

### POST `/api/sih-demo/judge-challenge/start`
Start interactive judge challenge mode.

**Request Body:**
```json
{
    "judge_name": "Dr. Rajesh Kumar",
    "organization": "Ministry of Education",
    "contact_email": "judge@moe.gov.in",
    "expertise_area": "Educational Technology"
}
```

**Response:**
```json
{
    "success": true,
    "challenge_id": "JUDGE-20250912-XYZ789",
    "welcome_message": "Welcome to Credify Interactive Challenge!",
    "instructions": [
        "Upload any certificate (real or test) for instant analysis",
        "Watch AI-powered fraud detection in real-time",
        "See detailed explanations for every decision",
        "Test cross-state verification capabilities"
    ],
    "demo_certificates": [
        {
            "id": "DEMO-CERT-001",
            "type": "Authentic IIT Certificate",
            "description": "Verified certificate from IIT Bombay"
        },
        {
            "id": "DEMO-CERT-002",
            "type": "Fraudulent Certificate",
            "description": "Example of certificate with tampering"
        }
    ]
}
```

---

## 🛡️ Admin Endpoints

### GET `/api/admin/analytics`
Get comprehensive system analytics (Admin only).

**Headers:** `Authorization: Bearer TOKEN`  
**Query Parameters:**
- `period`: string (30d, 90d, 1y)
- `state`: string (optional state filter)
- `organization`: string (optional organization filter)

**Response:**
```json
{
    "period": "30d",
    "total_verifications": 2547891,
    "fraud_detected": 382184,
    "fraud_rate": 15.0,
    "geographic_breakdown": {
        "Maharashtra": {
            "verifications": 456789,
            "fraud_rate": 14.2,
            "top_institutions": ["IIT Bombay", "University of Mumbai"]
        },
        "Karnataka": {
            "verifications": 398765,
            "fraud_rate": 16.8,
            "top_institutions": ["IISc Bangalore", "IIT Bangalore"]
        }
    },
    "performance_metrics": {
        "average_processing_time": 1.8,
        "system_uptime": 99.97,
        "api_success_rate": 99.8
    }
}
```

### GET `/api/admin/users/stats`
Get user statistics and activity (Admin only).

**Response:**
```json
{
    "total_users": 15847,
    "active_users_30d": 12456,
    "user_types": {
        "public_user": 14230,
        "issuer_admin": 1456,
        "state_admin": 128,
        "central_admin": 33
    },
    "geographic_distribution": {
        "Maharashtra": 2847,
        "Karnataka": 2156,
        "Delhi": 1934
    },
    "recent_registrations": 847
}
```

### POST `/api/admin/organizations/verify`
Verify/approve organization for issuing certificates.

**Request Body:**
```json
{
    "organization_id": "550e8400-e29b-41d4-a716-446655440000",
    "verification_status": "verified",
    "verification_notes": "UGC recognized institution verified",
    "documents_verified": true
}
```

---

## 💊 Health & Monitoring Endpoints

### GET `/health`
Basic health check endpoint.

**Response:**
```json
{
    "status": "healthy",
    "timestamp": "2025-09-12T10:51:07Z",
    "uptime": "operational",
    "services": {
        "database": "connected",
        "redis": "operational", 
        "ai_services": "ready"
    },
    "version": "1.0.0"
}
```

### GET `/api/health/detailed`
Detailed health check with service status.

**Headers:** `Authorization: Bearer TOKEN`

**Response:**
```json
{
    "status": "healthy",
    "components": {
        "database": {
            "status": "healthy",
            "response_time_ms": 12,
            "connections": {
                "active": 15,
                "idle": 85,
                "max": 100
            }
        },
        "redis": {
            "status": "healthy",
            "response_time_ms": 3,
            "memory_usage": "45MB",
            "connected_clients": 12
        },
        "ai_services": {
            "status": "healthy",
            "models_loaded": 5,
            "gpu_usage": "23%",
            "processing_queue": 0
        }
    },
    "performance": {
        "cpu_usage": 45.6,
        "memory_usage": 68.2,
        "disk_usage": 34.1,
        "network_io": {
            "bytes_sent": 1234567890,
            "bytes_received": 9876543210
        }
    }
}
```

---

## 🔧 Error Handling

### Standard Error Response Format

```json
{
    "error": "ERROR_CODE",
    "message": "Human readable error message",
    "details": {
        "field": "specific field that caused error",
        "code": "FIELD_VALIDATION_ERROR"
    },
    "timestamp": "2025-09-12T10:51:07Z",
    "request_id": "REQ-20250912-ABC123"
}
```

### Common Error Codes

| Code | Status | Description |
|------|--------|-------------|
| `INVALID_TOKEN` | 401 | JWT token is invalid or expired |
| `INSUFFICIENT_PERMISSIONS` | 403 | User lacks required permissions |
| `CERTIFICATE_NOT_FOUND` | 404 | Certificate not found in database |
| `VALIDATION_ERROR` | 422 | Request validation failed |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests |
| `INTERNAL_ERROR` | 500 | Internal server error |
| `SERVICE_UNAVAILABLE` | 503 | External service unavailable |

---

## 🚦 Rate Limiting

### Rate Limit Headers

All responses include rate limiting headers:

```http
X-RateLimit-Limit: 120
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1641915600
```

### Rate Limits by User Type

| User Type | Per Minute | Per Hour | Burst Limit |
|-----------|------------|----------|-------------|
| Public | 60 | 1,000 | 10 |
| Authenticated | 120 | 5,000 | 20 |
| Admin | 300 | 10,000 | 50 |
| SIH Demo | 200 | 2,000 | 30 |

---

## 📊 Response Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 422 | Validation Error |
| 429 | Rate Limited |
| 500 | Server Error |
| 503 | Service Unavailable |

---

## 🔗 Webhook Integration

For batch operations and long-running tasks, Credify can send webhooks to your application:

### Webhook Payload Format

```json
{
    "event": "verification.completed",
    "timestamp": "2025-09-12T10:51:07Z",
    "data": {
        "verification_id": "VR-20250912-ABCD123",
        "certificate_id": "550e8400-e29b-41d4-a716-446655440000",
        "result": "AUTHENTIC",
        "confidence_score": 0.96,
        "processing_time_ms": 1847
    },
    "signature": "sha256=1234567890abcdef..."
}
```

---

## 📚 SDK & Libraries

### JavaScript/TypeScript
```bash
npm install @credify/api-client
```

### Python
```bash
pip install credify-python-sdk
```

### Usage Example
```javascript
import { CredifyClient } from '@credify/api-client';

const client = new CredifyClient({
    baseURL: 'https://api.credify.gov.in',
    apiKey: 'your-api-key'
});

const result = await client.certificates.verify({
    certificateNumber: 'CERT123456789',
    studentName: 'Priya Sharma',
    institution: 'IIT Bombay'
});
```

---

## 🎯 SIH Demo Quick Start

For judges and evaluators, here's the fastest way to test the system:

1. **Start Demo Server**: `python start_server.py`
2. **Open Browser**: http://localhost:8000/api/sih-demo
3. **Try Live Demo**: Click "Start Interactive Challenge"
4. **Upload Test Certificate**: Use provided demo certificates
5. **Watch AI Analysis**: Real-time fraud detection in action

### Demo Credentials
- **Admin**: admin@credify.gov.in / admin123
- **Judge**: demo@student.in / demo123

---

**🎪 Ready for SIH 2025 Presentation**  
**🏆 Team GenuineGurus - Building Trust in Education**

For technical support during evaluation:
- **Email**: support@genuinegurus.team
- **Documentation**: Available in `/docs` folder
- **Live Demo**: http://localhost:8000/api/sih-demo
