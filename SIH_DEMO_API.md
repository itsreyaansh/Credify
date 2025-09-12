# SIH 2025 Demo API Documentation

## Smart India Hackathon Demo APIs
**Team:** GenuineGurus  
**Problem Statement:** Government of Jharkhand - Authenticity Validator for Academia  
**Platform:** Credify Certificate Verification System  

## Overview
The SIH Demo APIs provide interactive demonstration capabilities for judges, evaluators, and stakeholders during the Smart India Hackathon 2025 presentation. These APIs showcase the platform's advanced AI-powered fraud detection, cross-state verification, and impact measurement capabilities.

## Base URL
```
http://localhost:8000/api/sih-demo
```

## Public Demo Endpoints (No Authentication Required)

### 1. Demo Overview
Get comprehensive overview of platform capabilities and demo features.

**Endpoint:** `GET /`
**Response:** Platform information, team details, and available demo features

```json
{
  "platform": "Credify Certificate Verification System",
  "team": "GenuineGurus",
  "hackathon": "Smart India Hackathon 2025",
  "problem_statement": "Government of Jharkhand - Authenticity Validator for Academia",
  "demo_features": [...],
  "key_capabilities": [...],
  "technology_highlights": [...]
}
```

### 2. Live System Statistics
Real-time demonstration of system performance and capabilities.

**Endpoint:** `GET /live-stats`
**Response:** Real-time processing metrics, verification speed, confidence scores

### 3. Fraud Simulation
Interactive fraud detection demonstration with various scenarios.

**Endpoint:** `POST /fraud-simulation`
**Request Body:**
```json
{
  "scenario": "authentic_certificate",
  "parameters": {},
  "real_time_updates": true
}
```

**Available Scenarios:**
- `authentic_certificate` - Verify legitimate certificate
- `fake_certificate` - Detect fraudulent certificate  
- `cross_state_verification` - Multi-state verification demo
- `bulk_fraud_detection` - Process 1000 certificates simultaneously
- `real_time_monitoring` - Live monitoring dashboard
- `ai_fraud_analysis` - Detailed AI analysis with explanations

### 4. Impact Calculator
Calculate societal and economic impact of the platform.

**Endpoint:** `POST /impact-calculator`
**Request Body:**
```json
{
  "time_period_days": 30,
  "include_projections": true
}
```

## Interactive Judge Challenge Endpoints

### 5. Judge Registration
Register for interactive challenge mode.

**Endpoint:** `POST /judge-challenge/start`
**Request Body:**
```json
{
  "judge_name": "Dr. Rajesh Kumar",
  "organization": "Ministry of Education",
  "contact_email": "rajesh.kumar@gov.in",
  "expertise_area": "Educational Technology"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "challenge_id": "CHALLENGE-1234",
    "available_certificates": [...],
    "judge_info": {...}
  },
  "demo_id": "CHALLENGE-1234"
}
```

### 6. Certificate Challenge Submission
Submit certificate for AI-powered analysis.

**Endpoint:** `POST /judge-challenge/submit`
**Request Body:**
```json
{
  "challenge_id": "CHALLENGE-1234",
  "demo_cert_id": "DEMO-CERT-001",
  "certificate_type": "Bachelor of Technology",
  "reveal_answer": false
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "predicted_result": "AUTHENTIC",
    "actual_result": "AUTHENTIC",
    "confidence": 98.4,
    "fraud_indicators": [],
    "processing_time_ms": 245,
    "accuracy_score": 98.4
  }
}
```

### 7. File Upload Challenge
Upload certificate image/PDF for verification.

**Endpoint:** `POST /judge-challenge/upload`
**Parameters:**
- `challenge_id` (string): Challenge ID from registration
- `file` (file): Image (JPEG, PNG) or PDF file (max 10MB)
- `reveal_answer` (boolean): Show correct answer immediately

### 8. Judge Leaderboard
View ranking of judges based on accuracy.

**Endpoint:** `GET /judge-challenge/leaderboard`
**Response:** Ranked list of judges with scores and performance metrics

## Demo Data Endpoints

### 9. Available Scenarios
Get list of all demonstration scenarios with descriptions.

**Endpoint:** `GET /scenarios`
**Response:** Complete list of fraud detection scenarios with difficulty levels

### 10. Demo Institutions
View sample institutions used in demonstrations.

**Endpoint:** `GET /institutions`
**Response:** List of demo institutions including legitimate and fraudulent ones

### 11. Demo Certificates
View sample certificates for various testing scenarios.

**Endpoint:** `GET /certificates`
**Response:** Sample certificates with different fraud patterns and authenticity levels

## Presentation Endpoints

### 12. Presentation Introduction
Get structured introduction data for SIH judges.

**Endpoint:** `GET /presentation/intro`
**Response:** Team information, problem statement, key highlights, demo flow

### 13. Presentation Conclusion
Get conclusion data with achievements and next steps.

**Endpoint:** `GET /presentation/conclusion`
**Response:** Demo performance summary, implementation roadmap, business model

## Authentication Required Endpoints

### 14. Demo Summary (Admin)
Get comprehensive demo session summary.

**Endpoint:** `GET /summary`
**Required Permission:** `system.health_check`, `analytics.view_all`

### 15. Reset Demo Session (Admin)
Reset all demo data and start fresh.

**Endpoint:** `POST /reset-demo`  
**Required Role:** `central_admin`

### 16. Demo Metrics (Admin)
Get detailed real-time demo metrics.

**Endpoint:** `GET /metrics`
**Required Permission:** `analytics.view_all`

## Response Format
All endpoints return responses in a standardized format:

```json
{
  "success": true,
  "data": { ... },
  "message": "Operation completed successfully",
  "demo_id": "optional-demo-identifier",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## Error Handling
Errors return HTTP status codes with descriptive messages:

```json
{
  "success": false,
  "message": "Error description",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## Demo Flow for SIH Judges

### Recommended Demonstration Sequence:

1. **Platform Overview** (`GET /`)
   - Show team credentials and problem statement
   - Highlight key capabilities and technology

2. **Live System Demo** (`GET /live-stats`)
   - Display real-time processing capabilities
   - Show verification speed and accuracy

3. **Judge Challenge Mode** (`POST /judge-challenge/start`)
   - Register judge for interactive testing
   - Provide challenge credentials

4. **Certificate Testing** (`POST /judge-challenge/submit` or `/upload`)
   - Let judges test with their own certificates
   - Show AI prediction vs. actual results

5. **Fraud Simulation** (`POST /fraud-simulation`)
   - Demonstrate various fraud detection scenarios
   - Show cross-state verification capabilities

6. **Impact Calculator** (`POST /impact-calculator`)
   - Calculate economic and social impact
   - Show ROI and job creation potential

7. **Final Summary** (`GET /presentation/conclusion`)
   - Present achievements and next steps
   - Discuss implementation roadmap

## Technical Highlights

### AI/ML Capabilities:
- **98.4% Verification Accuracy**
- **Sub-second Processing Time**
- **Advanced OCR with 98.7% accuracy**
- **Deep learning fraud detection**
- **Explainable AI results**

### System Features:
- **Real-time processing pipeline**
- **Blockchain certificate anchoring**
- **Cross-state verification**
- **Mobile-first accessibility**
- **Multi-language support**
- **Scalable cloud architecture**

### Security:
- **Advanced authentication system**
- **Role-based access control**
- **Data encryption and protection**
- **Audit trails and monitoring**
- **Secure file upload handling**

## Demo Statistics Tracking

The system tracks comprehensive metrics during demonstrations:

- Total verifications performed
- Fraud detection rate and accuracy
- Time saved through automation
- Cost savings calculations
- Government efficiency gains
- Student and institution impact

## Support and Documentation

For technical support during SIH presentation:
- **Team:** GenuineGurus
- **Contact:** Available during hackathon
- **Documentation:** Complete API documentation available
- **Live Support:** Team members available for Q&A

## Production Deployment

Post-SIH implementation considerations:
- Government approval and partnerships
- UGC/AICTE integration
- Multi-state rollout strategy
- Regulatory compliance
- Security certification
- Scalability planning

---
*This documentation is tailored for Smart India Hackathon 2025 demonstration purposes.*
