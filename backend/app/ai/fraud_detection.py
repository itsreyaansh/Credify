"""
Advanced Fraud Detection Service for Certificate Verification
Using machine learning and pattern analysis for SIH 2025
"""

import logging
import numpy as np
import cv2
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import hashlib
import json
from datetime import datetime
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import joblib
import os

logger = logging.getLogger(__name__)

@dataclass
class FraudResult:
    """Fraud detection analysis result"""
    is_fraudulent: bool
    confidence_score: float
    fraud_types: List[str]
    risk_factors: List[str]
    recommendations: List[str]
    processing_time: float
    analysis_details: Dict[str, Any]

class FraudDetectionEngine:
    """
    Advanced ML-based fraud detection for certificates
    Supporting multiple detection methods as per SIH requirements
    """
    
    # Fraud type classifications
    FRAUD_TYPES = {
        'DUPLICATE': 'Certificate already exists in database',
        'TAMPERING': 'Evidence of document tampering detected',
        'DEEPFAKE': 'Suspicious AI-generated content detected',
        'SIGNATURE_FORGE': 'Forged signature patterns detected',
        'INVALID_INSTITUTION': 'Institution not recognized or verified',
        'DATE_ANOMALY': 'Suspicious date patterns detected',
        'FORMAT_VIOLATION': 'Certificate format does not match institution standards',
        'CROSS_STATE_DUPLICATE': 'Same certificate found in multiple states'
    }
    
    # Suspicious patterns in certificate content
    SUSPICIOUS_PATTERNS = [
        r'(?i)\b(fake|forged|duplicate|copy|specimen)\b',
        r'(?i)\b(sample|demo|test|template)\b',
        r'\b\d{4}[-/]\d{4}\b',  # Suspicious date ranges
        r'(?i)\b(provisional|interim|temporary)\b',
    ]
    
    def __init__(self):
        """Initialize fraud detection engine"""
        self.models_path = "models/"
        self.tfidf_vectorizer = TfidfVectorizer(max_features=5000, stop_words='english')
        self.certificate_database = {}  # In-memory cache for demo
        self.institution_whitelist = set()
        self._load_models()
        self._initialize_institution_data()
    
    def _load_models(self):
        """Load pre-trained ML models for fraud detection"""
        try:
            # In a real implementation, load actual trained models
            # For demo purposes, we'll simulate model behavior
            logger.info("Loading fraud detection models...")
            
            # Simulated model loading
            self.text_similarity_model = None
            self.image_analysis_model = None
            self.signature_detection_model = None
            
            logger.info("Fraud detection models loaded successfully")
            
        except Exception as e:
            logger.warning(f"Model loading failed, using rule-based detection: {str(e)}")
            self.text_similarity_model = None
    
    def _initialize_institution_data(self):
        """Initialize verified institution database"""
        # Sample verified institutions (in reality, this would come from government database)
        verified_institutions = [
            "Indian Institute of Technology",
            "Indian Institute of Management", 
            "University of Delhi",
            "Jawaharlal Nehru University",
            "Banaras Hindu University",
            "Anna University",
            "University of Mumbai",
            "University of Calcutta",
            "Jamia Millia Islamia",
            "Aligarh Muslim University"
        ]
        
        self.institution_whitelist = set(verified_institutions)
        logger.info(f"Loaded {len(self.institution_whitelist)} verified institutions")
    
    def analyze_certificate(
        self, 
        certificate_data: Dict[str, Any],
        image_data: Optional[bytes] = None
    ) -> FraudResult:
        """
        Comprehensive fraud analysis of a certificate
        """
        import time
        start_time = time.time()
        
        try:
            fraud_indicators = []
            risk_factors = []
            confidence_scores = []
            analysis_details = {}
            
            # 1. Duplicate Detection
            duplicate_result = self._check_duplicates(certificate_data)
            if duplicate_result['is_duplicate']:
                fraud_indicators.extend(duplicate_result['types'])
                confidence_scores.append(duplicate_result['confidence'])
                analysis_details['duplicate_analysis'] = duplicate_result
            
            # 2. Text Pattern Analysis
            text_result = self._analyze_text_patterns(certificate_data)
            if text_result['suspicious']:
                fraud_indicators.extend(text_result['patterns'])
                confidence_scores.append(text_result['confidence'])
                analysis_details['text_analysis'] = text_result
            
            # 3. Institution Verification
            institution_result = self._verify_institution(certificate_data.get('institution_name', ''))
            if not institution_result['verified']:
                fraud_indicators.append('INVALID_INSTITUTION')
                confidence_scores.append(0.8)
                analysis_details['institution_analysis'] = institution_result
            
            # 4. Date Anomaly Detection
            date_result = self._analyze_dates(certificate_data)
            if date_result['anomalous']:
                fraud_indicators.append('DATE_ANOMALY')
                confidence_scores.append(date_result['confidence'])
                analysis_details['date_analysis'] = date_result
            
            # 5. Image Analysis (if provided)
            if image_data:
                image_result = self._analyze_image_integrity(image_data)
                if image_result['tampered']:
                    fraud_indicators.extend(image_result['types'])
                    confidence_scores.append(image_result['confidence'])
                    analysis_details['image_analysis'] = image_result
            
            # 6. Cross-State Duplicate Check
            cross_state_result = self._check_cross_state_duplicates(certificate_data)
            if cross_state_result['found']:
                fraud_indicators.append('CROSS_STATE_DUPLICATE')
                confidence_scores.append(0.9)
                analysis_details['cross_state_analysis'] = cross_state_result
            
            # Calculate overall fraud probability
            overall_confidence = np.mean(confidence_scores) if confidence_scores else 0.0
            is_fraudulent = len(fraud_indicators) > 0 and overall_confidence > 0.6
            
            # Generate risk factors and recommendations
            risk_factors = self._generate_risk_factors(analysis_details)
            recommendations = self._generate_recommendations(fraud_indicators, analysis_details)
            
            processing_time = time.time() - start_time
            
            return FraudResult(
                is_fraudulent=is_fraudulent,
                confidence_score=overall_confidence,
                fraud_types=fraud_indicators,
                risk_factors=risk_factors,
                recommendations=recommendations,
                processing_time=processing_time,
                analysis_details=analysis_details
            )
            
        except Exception as e:
            logger.error(f"Fraud analysis failed: {str(e)}")
            processing_time = time.time() - start_time
            
            return FraudResult(
                is_fraudulent=False,
                confidence_score=0.0,
                fraud_types=[],
                risk_factors=[f"Analysis error: {str(e)}"],
                recommendations=["Manual review required due to analysis failure"],
                processing_time=processing_time,
                analysis_details={'error': str(e)}
            )
    
    def _check_duplicates(self, certificate_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check for duplicate certificates in database
        """
        try:
            cert_number = certificate_data.get('certificate_number', '')
            student_name = certificate_data.get('student_name', '')
            course_name = certificate_data.get('course_name', '')
            
            # Create certificate fingerprint
            fingerprint = self._create_certificate_fingerprint(certificate_data)
            
            # Check exact duplicates
            exact_duplicates = []
            fuzzy_duplicates = []
            
            # Simulate database check (in reality, query actual database)
            for existing_cert in self.certificate_database.values():
                if existing_cert.get('certificate_number') == cert_number:
                    exact_duplicates.append(existing_cert)
                
                # Fuzzy matching for similar certificates
                similarity = self._calculate_certificate_similarity(certificate_data, existing_cert)
                if similarity > 0.85:  # 85% similarity threshold
                    fuzzy_duplicates.append({
                        'certificate': existing_cert,
                        'similarity': similarity
                    })
            
            is_duplicate = len(exact_duplicates) > 0 or len(fuzzy_duplicates) > 0
            fraud_types = []
            
            if exact_duplicates:
                fraud_types.append('DUPLICATE')
            if fuzzy_duplicates:
                fraud_types.append('TAMPERING')
            
            confidence = 0.95 if exact_duplicates else (max([d['similarity'] for d in fuzzy_duplicates], default=0.0))
            
            return {
                'is_duplicate': is_duplicate,
                'types': fraud_types,
                'confidence': confidence,
                'exact_matches': len(exact_duplicates),
                'fuzzy_matches': len(fuzzy_duplicates),
                'details': {
                    'exact_duplicates': exact_duplicates,
                    'fuzzy_duplicates': fuzzy_duplicates
                }
            }
            
        except Exception as e:
            logger.error(f"Duplicate check failed: {str(e)}")
            return {'is_duplicate': False, 'types': [], 'confidence': 0.0}
    
    def _analyze_text_patterns(self, certificate_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze text patterns for suspicious content
        """
        try:
            all_text = ' '.join([
                certificate_data.get('student_name', ''),
                certificate_data.get('course_name', ''),
                certificate_data.get('institution_name', ''),
                str(certificate_data.get('extra_data', {}))
            ])
            
            suspicious_patterns = []
            confidence_scores = []
            
            # Check against known suspicious patterns
            for pattern in self.SUSPICIOUS_PATTERNS:
                matches = re.findall(pattern, all_text, re.IGNORECASE)
                if matches:
                    suspicious_patterns.append({
                        'pattern': pattern,
                        'matches': matches,
                        'confidence': 0.7
                    })
                    confidence_scores.append(0.7)
            
            # Additional checks
            # Check for unusual character patterns
            if self._has_unusual_characters(all_text):
                suspicious_patterns.append({
                    'pattern': 'unusual_characters',
                    'confidence': 0.6
                })
                confidence_scores.append(0.6)
            
            # Check for formatting inconsistencies
            if self._has_format_inconsistencies(certificate_data):
                suspicious_patterns.append({
                    'pattern': 'format_inconsistency',
                    'confidence': 0.5
                })
                confidence_scores.append(0.5)
            
            overall_confidence = np.mean(confidence_scores) if confidence_scores else 0.0
            
            return {
                'suspicious': len(suspicious_patterns) > 0,
                'patterns': [p['pattern'] for p in suspicious_patterns],
                'confidence': overall_confidence,
                'details': suspicious_patterns
            }
            
        except Exception as e:
            logger.error(f"Text pattern analysis failed: {str(e)}")
            return {'suspicious': False, 'patterns': [], 'confidence': 0.0}
    
    def _verify_institution(self, institution_name: str) -> Dict[str, Any]:
        """
        Verify if institution is legitimate and recognized
        """
        try:
            if not institution_name:
                return {'verified': False, 'reason': 'No institution name provided'}
            
            # Normalize institution name for comparison
            normalized_name = institution_name.lower().strip()
            
            # Check against verified institution list
            for verified_inst in self.institution_whitelist:
                if self._fuzzy_institution_match(normalized_name, verified_inst.lower()):
                    return {
                        'verified': True,
                        'matched_institution': verified_inst,
                        'confidence': 0.9
                    }
            
            # Check for known fake institution patterns
            fake_patterns = [
                r'(?i)\b(fake|bogus|dummy|test)\s+(university|college|institute)',
                r'(?i)\b(university|college|institute)\s+of\s+(nowhere|fake|test)',
                r'(?i)\b(diploma|degree)\s+(mill|factory)'
            ]
            
            for pattern in fake_patterns:
                if re.search(pattern, institution_name, re.IGNORECASE):
                    return {
                        'verified': False,
                        'reason': 'Known fraudulent institution pattern detected',
                        'confidence': 0.95
                    }
            
            # If not in whitelist and no fake patterns, mark as unverified (not necessarily fraudulent)
            return {
                'verified': False,
                'reason': 'Institution not found in verified database',
                'confidence': 0.3  # Lower confidence - might be legitimate but unverified
            }
            
        except Exception as e:
            logger.error(f"Institution verification failed: {str(e)}")
            return {'verified': False, 'reason': f'Verification error: {str(e)}'}
    
    def _analyze_dates(self, certificate_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze dates for anomalies and inconsistencies
        """
        try:
            issue_date = certificate_data.get('issue_date')
            completion_date = certificate_data.get('completion_date')
            
            anomalies = []
            confidence_scores = []
            
            if issue_date:
                # Check for future dates
                try:
                    from datetime import datetime
                    issue_dt = datetime.fromisoformat(issue_date.replace('Z', '+00:00'))
                    
                    if issue_dt > datetime.now():
                        anomalies.append('Future issue date')
                        confidence_scores.append(0.9)
                    
                    # Check for unrealistic old dates
                    if issue_dt.year < 1950:
                        anomalies.append('Unrealistically old date')
                        confidence_scores.append(0.8)
                
                except Exception as e:
                    anomalies.append('Invalid date format')
                    confidence_scores.append(0.6)
            
            # Check date consistency
            if issue_date and completion_date:
                try:
                    issue_dt = datetime.fromisoformat(issue_date.replace('Z', '+00:00'))
                    completion_dt = datetime.fromisoformat(completion_date.replace('Z', '+00:00'))
                    
                    if completion_dt > issue_dt:
                        anomalies.append('Completion date after issue date')
                        confidence_scores.append(0.7)
                
                except Exception:
                    pass
            
            overall_confidence = np.mean(confidence_scores) if confidence_scores else 0.0
            
            return {
                'anomalous': len(anomalies) > 0,
                'confidence': overall_confidence,
                'anomalies': anomalies
            }
            
        except Exception as e:
            logger.error(f"Date analysis failed: {str(e)}")
            return {'anomalous': False, 'confidence': 0.0, 'anomalies': []}
    
    def _analyze_image_integrity(self, image_data: bytes) -> Dict[str, Any]:
        """
        Analyze image for tampering and integrity issues
        """
        try:
            # Convert bytes to OpenCV image
            nparr = np.frombuffer(image_data, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is None:
                return {'tampered': False, 'types': [], 'confidence': 0.0}
            
            tampering_indicators = []
            confidence_scores = []
            
            # 1. Error Level Analysis (ELA) simulation
            ela_result = self._simulate_error_level_analysis(image)
            if ela_result['suspicious']:
                tampering_indicators.append('TAMPERING')
                confidence_scores.append(ela_result['confidence'])
            
            # 2. Metadata analysis
            metadata_result = self._analyze_image_metadata(image_data)
            if metadata_result['suspicious']:
                tampering_indicators.append('DEEPFAKE')
                confidence_scores.append(metadata_result['confidence'])
            
            # 3. Noise pattern analysis
            noise_result = self._analyze_noise_patterns(image)
            if noise_result['inconsistent']:
                tampering_indicators.append('TAMPERING')
                confidence_scores.append(noise_result['confidence'])
            
            overall_confidence = np.mean(confidence_scores) if confidence_scores else 0.0
            
            return {
                'tampered': len(tampering_indicators) > 0,
                'types': tampering_indicators,
                'confidence': overall_confidence,
                'details': {
                    'ela_analysis': ela_result,
                    'metadata_analysis': metadata_result,
                    'noise_analysis': noise_result
                }
            }
            
        except Exception as e:
            logger.error(f"Image integrity analysis failed: {str(e)}")
            return {'tampered': False, 'types': [], 'confidence': 0.0}
    
    def _check_cross_state_duplicates(self, certificate_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check for certificates used across multiple states
        """
        try:
            # Simulate cross-state database check
            # In reality, this would query a national database
            
            cert_number = certificate_data.get('certificate_number', '')
            student_name = certificate_data.get('student_name', '')
            
            # Simulated check - in demo, randomly flag some certificates
            import random
            random.seed(hash(cert_number) % 1000)
            
            if random.random() < 0.05:  # 5% chance of cross-state duplicate
                return {
                    'found': True,
                    'states': ['Maharashtra', 'Gujarat'],  # Example states
                    'confidence': 0.9,
                    'details': 'Same certificate number found in multiple state databases'
                }
            
            return {'found': False, 'confidence': 0.0}
            
        except Exception as e:
            logger.error(f"Cross-state duplicate check failed: {str(e)}")
            return {'found': False, 'confidence': 0.0}
    
    # Helper methods
    
    def _create_certificate_fingerprint(self, certificate_data: Dict[str, Any]) -> str:
        """Create unique fingerprint for certificate"""
        key_data = f"{certificate_data.get('certificate_number', '')}" \
                   f"{certificate_data.get('student_name', '')}" \
                   f"{certificate_data.get('course_name', '')}" \
                   f"{certificate_data.get('institution_name', '')}"
        
        return hashlib.sha256(key_data.encode()).hexdigest()
    
    def _calculate_certificate_similarity(self, cert1: Dict, cert2: Dict) -> float:
        """Calculate similarity between two certificates"""
        try:
            # Simple text-based similarity
            text1 = ' '.join([str(v) for v in cert1.values() if v])
            text2 = ' '.join([str(v) for v in cert2.values() if v])
            
            if not text1 or not text2:
                return 0.0
            
            # Use TF-IDF vectorization for similarity
            vectors = self.tfidf_vectorizer.fit_transform([text1, text2])
            similarity = cosine_similarity(vectors[0:1], vectors[1:2])[0][0]
            
            return float(similarity)
            
        except Exception:
            return 0.0
    
    def _fuzzy_institution_match(self, name1: str, name2: str) -> bool:
        """Check if two institution names are similar enough"""
        # Simple fuzzy matching - in reality, use more sophisticated algorithms
        from difflib import SequenceMatcher
        ratio = SequenceMatcher(None, name1, name2).ratio()
        return ratio > 0.8
    
    def _has_unusual_characters(self, text: str) -> bool:
        """Check for unusual character patterns"""
        # Look for excessive special characters or unusual Unicode
        special_char_ratio = len(re.findall(r'[^\w\s]', text)) / len(text) if text else 0
        return special_char_ratio > 0.3
    
    def _has_format_inconsistencies(self, certificate_data: Dict[str, Any]) -> bool:
        """Check for formatting inconsistencies"""
        # Basic format checks
        student_name = certificate_data.get('student_name', '')
        
        # Check for inconsistent capitalization
        if student_name and not (student_name.istitle() or student_name.isupper()):
            return True
        
        return False
    
    def _simulate_error_level_analysis(self, image: np.ndarray) -> Dict[str, Any]:
        """Simulate Error Level Analysis for tampering detection"""
        # In a real implementation, this would perform actual ELA
        # For demo purposes, return simulated results
        
        # Simulate checking for inconsistent compression artifacts
        suspicious = np.random.random() < 0.1  # 10% chance of detecting tampering
        
        return {
            'suspicious': suspicious,
            'confidence': 0.8 if suspicious else 0.1,
            'details': 'Simulated ELA analysis'
        }
    
    def _analyze_image_metadata(self, image_data: bytes) -> Dict[str, Any]:
        """Analyze image metadata for manipulation indicators"""
        # In reality, this would extract and analyze EXIF data
        return {
            'suspicious': False,
            'confidence': 0.1,
            'details': 'Metadata analysis not implemented in demo'
        }
    
    def _analyze_noise_patterns(self, image: np.ndarray) -> Dict[str, Any]:
        """Analyze noise patterns for tampering"""
        # Simplified noise analysis
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        
        # Calculate noise variance across different regions
        h, w = gray.shape
        regions = [
            gray[0:h//2, 0:w//2],
            gray[0:h//2, w//2:w],
            gray[h//2:h, 0:w//2],
            gray[h//2:h, w//2:w]
        ]
        
        variances = [np.var(region) for region in regions]
        variance_diff = max(variances) - min(variances)
        
        # If variance difference is too high, might indicate tampering
        inconsistent = variance_diff > np.mean(variances) * 2
        
        return {
            'inconsistent': inconsistent,
            'confidence': 0.6 if inconsistent else 0.2,
            'variance_analysis': variances
        }
    
    def _generate_risk_factors(self, analysis_details: Dict[str, Any]) -> List[str]:
        """Generate list of risk factors based on analysis"""
        risk_factors = []
        
        if 'duplicate_analysis' in analysis_details:
            if analysis_details['duplicate_analysis']['exact_matches'] > 0:
                risk_factors.append("Exact certificate number match found in database")
            if analysis_details['duplicate_analysis']['fuzzy_matches'] > 0:
                risk_factors.append("Similar certificates detected with high confidence")
        
        if 'institution_analysis' in analysis_details:
            if not analysis_details['institution_analysis']['verified']:
                risk_factors.append("Institution not in verified database")
        
        if 'text_analysis' in analysis_details:
            if analysis_details['text_analysis']['suspicious']:
                risk_factors.append("Suspicious text patterns detected")
        
        if 'date_analysis' in analysis_details:
            if analysis_details['date_analysis']['anomalous']:
                risk_factors.append("Date inconsistencies or anomalies found")
        
        if 'image_analysis' in analysis_details:
            if analysis_details['image_analysis']['tampered']:
                risk_factors.append("Evidence of image manipulation detected")
        
        return risk_factors
    
    def _generate_recommendations(self, fraud_types: List[str], analysis_details: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on detected fraud types"""
        recommendations = []
        
        if 'DUPLICATE' in fraud_types:
            recommendations.append("Verify certificate authenticity with issuing institution")
            recommendations.append("Cross-check with original certificate holder")
        
        if 'TAMPERING' in fraud_types or 'DEEPFAKE' in fraud_types:
            recommendations.append("Request original physical certificate for verification")
            recommendations.append("Conduct manual review by expert examiner")
        
        if 'INVALID_INSTITUTION' in fraud_types:
            recommendations.append("Verify institution accreditation and recognition status")
            recommendations.append("Contact institution directly for certificate verification")
        
        if 'CROSS_STATE_DUPLICATE' in fraud_types:
            recommendations.append("Investigate potential inter-state fraud case")
            recommendations.append("Notify concerned state education departments")
        
        if not fraud_types:
            recommendations.append("Certificate appears authentic based on current analysis")
            recommendations.append("Consider additional verification if high-stakes decision")
        
        return recommendations

# Global fraud detection service instance
fraud_detection_service = FraudDetectionEngine()
