/**
 * Credify React Components for Frontend Integration
 * Smart India Hackathon 2025 - Team GenuineGurus
 * 
 * Ready-to-use React components for integrating Credify functionality
 */

import React, { useState, useEffect } from 'react';
// Assuming you've imported the API client
// import CredifyAPIClient from './api_client';

// Initialize API client
const credifyAPI = new CredifyAPIClient('http://localhost:8000');

/**
 * Certificate Verification Component
 */
export const CertificateVerifier = () => {
    const [certificate, setCertificate] = useState({
        certificateNumber: '',
        studentName: '',
        institution: ''
    });
    const [result, setResult] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);

    const handleVerify = async () => {
        setLoading(true);
        setError(null);
        
        try {
            const response = await credifyAPI.verifyCertificate({
                certificate_number: certificate.certificateNumber,
                student_name: certificate.studentName,
                institution: certificate.institution
            });
            setResult(response);
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="certificate-verifier">
            <h2>🎓 Certificate Verification</h2>
            
            <div className="form-group">
                <label>Certificate Number:</label>
                <input
                    type="text"
                    value={certificate.certificateNumber}
                    onChange={(e) => setCertificate({
                        ...certificate,
                        certificateNumber: e.target.value
                    })}
                    placeholder="Enter certificate number"
                />
            </div>

            <div className="form-group">
                <label>Student Name:</label>
                <input
                    type="text"
                    value={certificate.studentName}
                    onChange={(e) => setCertificate({
                        ...certificate,
                        studentName: e.target.value
                    })}
                    placeholder="Enter student name"
                />
            </div>

            <div className="form-group">
                <label>Institution:</label>
                <input
                    type="text"
                    value={certificate.institution}
                    onChange={(e) => setCertificate({
                        ...certificate,
                        institution: e.target.value
                    })}
                    placeholder="Enter institution name"
                />
            </div>

            <button 
                onClick={handleVerify} 
                disabled={loading || !certificate.certificateNumber}
                className="verify-btn"
            >
                {loading ? '🔄 Verifying...' : '✅ Verify Certificate'}
            </button>

            {error && (
                <div className="error-message">
                    ❌ Error: {error}
                </div>
            )}

            {result && (
                <div className={`verification-result ${result.is_authentic ? 'authentic' : 'suspicious'}`}>
                    <h3>Verification Result:</h3>
                    <div className="result-status">
                        {result.is_authentic ? '✅ Authentic' : '⚠️ Suspicious'}
                    </div>
                    <div className="confidence-score">
                        Confidence: {(result.confidence * 100).toFixed(1)}%
                    </div>
                    {result.fraud_indicators && result.fraud_indicators.length > 0 && (
                        <div className="fraud-indicators">
                            <h4>⚠️ Fraud Indicators:</h4>
                            <ul>
                                {result.fraud_indicators.map((indicator, index) => (
                                    <li key={index}>{indicator}</li>
                                ))}
                            </ul>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
};

/**
 * File Upload Component for Certificate Images
 */
export const CertificateUploader = () => {
    const [file, setFile] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [result, setResult] = useState(null);
    const [preview, setPreview] = useState(null);

    const handleFileChange = (e) => {
        const selectedFile = e.target.files[0];
        setFile(selectedFile);
        
        // Create preview
        if (selectedFile) {
            const reader = new FileReader();
            reader.onload = (e) => setPreview(e.target.result);
            reader.readAsDataURL(selectedFile);
        }
    };

    const handleUpload = async () => {
        if (!file) return;
        
        setUploading(true);
        try {
            const formData = new FormData();
            formData.append('certificate', file);
            
            const response = await credifyAPI.uploadCertificate(formData);
            setResult(response);
        } catch (error) {
            console.error('Upload failed:', error);
        } finally {
            setUploading(false);
        }
    };

    return (
        <div className="certificate-uploader">
            <h2>📤 Upload Certificate</h2>
            
            <div className="file-input-container">
                <input
                    type="file"
                    accept="image/*,.pdf"
                    onChange={handleFileChange}
                    className="file-input"
                />
                
                {preview && (
                    <div className="file-preview">
                        <img src={preview} alt="Certificate preview" style={{maxWidth: '300px'}} />
                    </div>
                )}
            </div>

            <button
                onClick={handleUpload}
                disabled={!file || uploading}
                className="upload-btn"
            >
                {uploading ? '📤 Uploading...' : '📤 Upload & Analyze'}
            </button>

            {result && (
                <div className="upload-result">
                    <h3>Analysis Complete:</h3>
                    <pre>{JSON.stringify(result, null, 2)}</pre>
                </div>
            )}
        </div>
    );
};

/**
 * SIH Demo Dashboard for Judges
 */
export const SIHDemoDashboard = () => {
    const [liveStats, setLiveStats] = useState(null);
    const [demoScenario, setDemoScenario] = useState('');
    const [simulationResult, setSimulationResult] = useState(null);
    const [impactMetrics, setImpactMetrics] = useState(null);

    useEffect(() => {
        // Load live stats on component mount
        loadLiveStats();
        
        // Set up auto-refresh for live stats
        const interval = setInterval(loadLiveStats, 5000);
        return () => clearInterval(interval);
    }, []);

    const loadLiveStats = async () => {
        try {
            const stats = await credifyAPI.getLiveStats();
            setLiveStats(stats.data);
        } catch (error) {
            console.error('Failed to load live stats:', error);
        }
    };

    const runSimulation = async (scenario) => {
        try {
            setDemoScenario(scenario);
            const result = await credifyAPI.runFraudSimulation(scenario);
            setSimulationResult(result.data);
        } catch (error) {
            console.error('Simulation failed:', error);
        }
    };

    const calculateImpact = async () => {
        try {
            const impact = await credifyAPI.calculateImpact(30, true);
            setImpactMetrics(impact.data);
        } catch (error) {
            console.error('Impact calculation failed:', error);
        }
    };

    return (
        <div className="sih-demo-dashboard">
            <h1>🎯 Credify SIH 2025 Demo Dashboard</h1>
            <p>Smart India Hackathon - Team GenuineGurus</p>

            {/* Live Statistics */}
            <div className="live-stats-section">
                <h2>📊 Live System Statistics</h2>
                {liveStats ? (
                    <div className="stats-grid">
                        <div className="stat-card">
                            <h3>⚡ Processing Speed</h3>
                            <span className="stat-value">{liveStats.verification_speed_ms}ms</span>
                        </div>
                        <div className="stat-card">
                            <h3>🎯 Confidence Score</h3>
                            <span className="stat-value">{(liveStats.confidence_score * 100).toFixed(1)}%</span>
                        </div>
                        <div className="stat-card">
                            <h3>🔒 Blockchain Hash</h3>
                            <span className="stat-value hash">{liveStats.blockchain_hash}</span>
                        </div>
                    </div>
                ) : (
                    <div>Loading live stats...</div>
                )}
            </div>

            {/* Fraud Simulation */}
            <div className="simulation-section">
                <h2>🤖 Interactive Fraud Detection Demo</h2>
                <div className="demo-controls">
                    <button onClick={() => runSimulation('authentic_certificate')}>
                        ✅ Test Authentic Certificate
                    </button>
                    <button onClick={() => runSimulation('fake_certificate')}>
                        ❌ Test Fake Certificate  
                    </button>
                    <button onClick={() => runSimulation('cross_state_verification')}>
                        🌐 Cross-State Verification
                    </button>
                    <button onClick={() => runSimulation('ai_fraud_analysis')}>
                        🧠 AI Fraud Analysis
                    </button>
                </div>

                {simulationResult && (
                    <div className="simulation-result">
                        <h3>Simulation Result: {demoScenario}</h3>
                        <div className="result-data">
                            <pre>{JSON.stringify(simulationResult, null, 2)}</pre>
                        </div>
                    </div>
                )}
            </div>

            {/* Impact Calculator */}
            <div className="impact-section">
                <h2>📈 Platform Impact Calculator</h2>
                <button onClick={calculateImpact} className="calculate-btn">
                    📊 Calculate 30-Day Impact
                </button>

                {impactMetrics && (
                    <div className="impact-metrics">
                        <div className="metrics-grid">
                            <div className="metric-card">
                                <h4>💰 Cost Savings</h4>
                                <span>₹{impactMetrics.economic_impact?.cost_savings_inr?.toLocaleString('en-IN')}</span>
                            </div>
                            <div className="metric-card">
                                <h4>⏰ Time Saved</h4>
                                <span>{impactMetrics.time_savings?.manual_hours_saved?.toLocaleString()} hours</span>
                            </div>
                            <div className="metric-card">
                                <h4>🛡️ Fraud Prevented</h4>
                                <span>{impactMetrics.usage_statistics?.fraud_prevented} cases</span>
                            </div>
                            <div className="metric-card">
                                <h4>🏛️ Institutions Protected</h4>
                                <span>{impactMetrics.societal_impact?.institutions_protected}</span>
                            </div>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
};

/**
 * System Health Monitor
 */
export const SystemHealthMonitor = () => {
    const [health, setHealth] = useState(null);
    const [lastUpdate, setLastUpdate] = useState(null);

    useEffect(() => {
        checkHealth();
        const interval = setInterval(checkHealth, 30000); // Check every 30 seconds
        return () => clearInterval(interval);
    }, []);

    const checkHealth = async () => {
        try {
            const healthData = await credifyAPI.getSystemHealth();
            setHealth(healthData);
            setLastUpdate(new Date());
        } catch (error) {
            console.error('Health check failed:', error);
        }
    };

    const getStatusColor = (status) => {
        switch (status) {
            case 'healthy':
            case 'connected':
            case 'operational':
                return '#28a745';
            case 'warning':
                return '#ffc107';
            case 'error':
            case 'failed':
                return '#dc3545';
            default:
                return '#6c757d';
        }
    };

    return (
        <div className="health-monitor">
            <h2>🩺 System Health Monitor</h2>
            
            {health ? (
                <div className="health-status">
                    <div className="overall-status" style={{ color: getStatusColor(health.status) }}>
                        Overall Status: {health.status.toUpperCase()}
                    </div>
                    
                    <div className="services-status">
                        <h3>Services:</h3>
                        {Object.entries(health.services || {}).map(([service, status]) => (
                            <div key={service} className="service-item">
                                <span className="service-name">{service}:</span>
                                <span 
                                    className="service-status" 
                                    style={{ color: getStatusColor(status) }}
                                >
                                    {status}
                                </span>
                            </div>
                        ))}
                    </div>
                    
                    {lastUpdate && (
                        <div className="last-update">
                            Last updated: {lastUpdate.toLocaleTimeString()}
                        </div>
                    )}
                </div>
            ) : (
                <div>Loading health status...</div>
            )}
        </div>
    );
};

// CSS Styles (can be moved to a separate CSS file)
export const CredifyStyles = `
.certificate-verifier, .certificate-uploader, .sih-demo-dashboard, .health-monitor {
    max-width: 800px;
    margin: 20px auto;
    padding: 20px;
    border: 1px solid #ddd;
    border-radius: 8px;
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
}

.form-group {
    margin-bottom: 15px;
}

.form-group label {
    display: block;
    margin-bottom: 5px;
    font-weight: bold;
}

.form-group input {
    width: 100%;
    padding: 8px 12px;
    border: 1px solid #ccc;
    border-radius: 4px;
    font-size: 14px;
}

.verify-btn, .upload-btn, .calculate-btn {
    background-color: #007bff;
    color: white;
    border: none;
    padding: 10px 20px;
    border-radius: 5px;
    cursor: pointer;
    font-size: 16px;
    margin-top: 10px;
}

.verify-btn:hover, .upload-btn:hover, .calculate-btn:hover {
    background-color: #0056b3;
}

.verify-btn:disabled, .upload-btn:disabled {
    background-color: #6c757d;
    cursor: not-allowed;
}

.verification-result {
    margin-top: 20px;
    padding: 15px;
    border-radius: 5px;
    border: 2px solid;
}

.verification-result.authentic {
    background-color: #d4edda;
    border-color: #28a745;
    color: #155724;
}

.verification-result.suspicious {
    background-color: #f8d7da;
    border-color: #dc3545;
    color: #721c24;
}

.stats-grid, .metrics-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 15px;
    margin-top: 15px;
}

.stat-card, .metric-card {
    background: #f8f9fa;
    padding: 15px;
    border-radius: 8px;
    text-align: center;
    border: 1px solid #dee2e6;
}

.stat-value {
    font-size: 24px;
    font-weight: bold;
    color: #007bff;
    display: block;
    margin-top: 5px;
}

.demo-controls {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    margin: 15px 0;
}

.demo-controls button {
    padding: 8px 16px;
    border: none;
    border-radius: 4px;
    background-color: #28a745;
    color: white;
    cursor: pointer;
    font-size: 14px;
}

.demo-controls button:hover {
    background-color: #218838;
}

.error-message {
    background-color: #f8d7da;
    color: #721c24;
    padding: 10px;
    border-radius: 4px;
    margin-top: 10px;
}

.hash {
    font-family: monospace;
    font-size: 12px;
    word-break: break-all;
}

.health-status {
    margin-top: 15px;
}

.overall-status {
    font-size: 18px;
    font-weight: bold;
    margin-bottom: 15px;
}

.service-item {
    display: flex;
    justify-content: space-between;
    padding: 5px 0;
    border-bottom: 1px solid #eee;
}

.last-update {
    margin-top: 15px;
    font-size: 12px;
    color: #6c757d;
}
`;
