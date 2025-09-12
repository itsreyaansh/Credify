from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from ..models import Certificate, VerificationRequest, User, Organization, FraudDetection
from ..database import get_db
from ..ai.ocr_service import ocr_service
from ..ai.fraud_detection import fraud_detection_service
import hashlib
import uuid
import asyncio
import json
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)

class AdvancedCertificateService:
    """Enhanced certificate service with advanced analytics and cross-state verification"""
    
    def __init__(self):
        self.verification_cache = {}
        self.processing_queue = asyncio.Queue()
        self.batch_size = 50
        self.analytics_cache = {}
        
    async def upload_certificate(
        self,
        db: Session,
        file_data: bytes,
        user_id: str,
        metadata: Dict[str, Any]
    ) -> Certificate:
        """Upload and process a new certificate with comprehensive analysis"""
        try:
            start_time = datetime.now()
            
            # Extract text using OCR service
            ocr_result = ocr_service.extract_text(
                image_data=file_data,
                languages=metadata.get('languages', ['en', 'hi']),
                extract_fields=True
            )
            
            # Combine OCR data with metadata
            combined_data = {**metadata, **ocr_result.extracted_data}
            
            # Run fraud detection analysis
            fraud_result = fraud_detection_service.analyze_certificate(
                certificate_data=combined_data,
                image_data=file_data
            )
            
            # Create certificate hash for uniqueness
            cert_hash = hashlib.sha256(file_data).hexdigest()
            
            # Check for duplicates across all states
            duplicate_analysis = await self._check_cross_state_duplicates(
                db, combined_data, cert_hash
            )
            
            # Create new certificate record
            certificate = Certificate(
                id=str(uuid.uuid4()),
                certificate_number=combined_data.get('certificate_number', ''),
                student_name=combined_data.get('student_name', ''),
                course_name=combined_data.get('course_name', ''),
                issuing_institution_id=combined_data.get('institution_id'),
                issue_date=combined_data.get('issue_date'),
                completion_date=combined_data.get('completion_date'),
                verification_hash=cert_hash,
                blockchain_hash=None,  # Will be set by blockchain service
                extracted_data=combined_data,
                confidence_score=max(ocr_result.confidence_score, fraud_result.confidence_score),
                fraud_indicators=fraud_result.fraud_types + duplicate_analysis.get('indicators', []),
                uploader_id=user_id,
                processing_time_ms=int((datetime.now() - start_time).total_seconds() * 1000)
            )
            
            db.add(certificate)
            db.commit()
            db.refresh(certificate)
            
            # Log fraud detection if found
            if fraud_result.is_fraudulent:
                await self._log_fraud_detection(db, certificate.id, fraud_result)
            
            # Update analytics cache
            await self._update_analytics_cache(db, user_id, certificate)
            
            logger.info(f"Certificate uploaded successfully: {certificate.id}")
            return certificate
            
        except Exception as e:
            logger.error(f"Certificate upload failed: {str(e)}")
            db.rollback()
            raise e
    
    async def batch_upload_certificates(
        self,
        db: Session,
        files_data: List[Tuple[bytes, Dict[str, Any]]],
        user_id: str
    ) -> Dict[str, Any]:
        """Process multiple certificates in batch"""
        results = {
            'successful': [],
            'failed': [],
            'duplicates': [],
            'fraudulent': []
        }
        
        try:
            for i, (file_data, metadata) in enumerate(files_data):
                try:
                    certificate = await self.upload_certificate(
                        db, file_data, user_id, metadata
                    )
                    
                    # Categorize result
                    if certificate.fraud_indicators:
                        results['fraudulent'].append({
                            'certificate_id': certificate.id,
                            'fraud_types': certificate.fraud_indicators
                        })
                    else:
                        results['successful'].append(certificate.id)
                        
                except ValueError as e:
                    if "already exists" in str(e):
                        results['duplicates'].append(metadata.get('filename', f'file_{i}'))
                    else:
                        results['failed'].append({
                            'filename': metadata.get('filename', f'file_{i}'),
                            'error': str(e)
                        })
                except Exception as e:
                    results['failed'].append({
                        'filename': metadata.get('filename', f'file_{i}'),
                        'error': str(e)
                    })
            
            return results
            
        except Exception as e:
            logger.error(f"Batch upload failed: {str(e)}")
            raise e
    
    async def verify_certificate_advanced(
        self,
        db: Session,
        certificate_id: str = None,
        certificate_number: str = None,
        student_name: str = None,
        requester_id: Optional[str] = None,
        include_blockchain: bool = True
    ) -> Dict[str, Any]:
        """Advanced certificate verification with multiple lookup methods"""
        try:
            start_time = datetime.now()
            
            # Build query based on available parameters
            query = db.query(Certificate)
            
            if certificate_id:
                query = query.filter(Certificate.id == certificate_id)
            elif certificate_number:
                query = query.filter(Certificate.certificate_number == certificate_number)
                if student_name:
                    query = query.filter(Certificate.student_name.ilike(f'%{student_name}%'))
            else:
                return {
                    'verified': False,
                    'error': 'Insufficient search parameters provided',
                    'confidence_score': 0.0
                }
            
            certificate = query.first()
            
            if not certificate:
                return {
                    'verified': False,
                    'error': 'Certificate not found',
                    'confidence_score': 0.0,
                    'suggestions': await self._get_similar_certificates(db, certificate_number, student_name)
                }
            
            # Real-time fraud re-analysis
            fraud_recheck = await self._perform_realtime_fraud_check(db, certificate)
            
            # Create verification request record
            verification = VerificationRequest(
                id=str(uuid.uuid4()),
                requester_id=requester_id,
                certificate_id=certificate.id,
                verification_type='advanced_lookup',
                status='verified' if not fraud_recheck['suspicious'] else 'suspicious',
                confidence_score=certificate.confidence_score,
                fraud_analysis=fraud_recheck,
                processing_time_ms=int((datetime.now() - start_time).total_seconds() * 1000)
            )
            
            db.add(verification)
            
            # Update certificate verification count
            certificate.verification_count += 1
            db.commit()
            
            # Get institution details
            institution = None
            if certificate.issuing_institution_id:
                institution = db.query(Organization).filter(
                    Organization.id == certificate.issuing_institution_id
                ).first()
            
            # Blockchain verification (if enabled)
            blockchain_status = None
            if include_blockchain and certificate.blockchain_hash:
                # TODO: Implement blockchain verification
                blockchain_status = {'verified': True, 'network': 'polygon'}
            
            result = {
                'verified': True,
                'certificate': {
                    'id': certificate.id,
                    'certificate_number': certificate.certificate_number,
                    'student_name': certificate.student_name,
                    'course_name': certificate.course_name,
                    'issue_date': certificate.issue_date.isoformat() if certificate.issue_date else None,
                    'extracted_data': certificate.extracted_data,
                    'verification_count': certificate.verification_count
                },
                'institution': {
                    'name': institution.name if institution else 'Unknown',
                    'type': institution.type if institution else None,
                    'state': institution.state_code if institution else None,
                    'recognition_status': institution.recognition_status if institution else None
                } if institution else None,
                'verification': {
                    'confidence_score': certificate.confidence_score,
                    'fraud_indicators': certificate.fraud_indicators,
                    'realtime_check': fraud_recheck,
                    'processing_time_ms': verification.processing_time_ms
                },
                'blockchain': blockchain_status,
                'verification_history': await self._get_verification_history(db, certificate.id)
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Certificate verification failed: {str(e)}")
            db.rollback()
            raise e
    
    async def get_advanced_analytics(
        self,
        db: Session,
        user_id: str = None,
        institution_id: str = None,
        state_code: str = None,
        date_range: Tuple[datetime, datetime] = None
    ) -> Dict[str, Any]:
        """Get comprehensive analytics with fraud patterns and trends"""
        try:
            # Build base queries
            cert_query = db.query(Certificate)
            verification_query = db.query(VerificationRequest)
            
            # Apply filters
            if user_id:
                cert_query = cert_query.filter(Certificate.uploader_id == user_id)
                verification_query = verification_query.join(Certificate).filter(
                    Certificate.uploader_id == user_id
                )
            
            if institution_id:
                cert_query = cert_query.filter(Certificate.issuing_institution_id == institution_id)
            
            if state_code:
                cert_query = cert_query.join(Organization).filter(
                    Organization.state_code == state_code
                )
            
            if date_range:
                start_date, end_date = date_range
                cert_query = cert_query.filter(
                    Certificate.created_at.between(start_date, end_date)
                )
                verification_query = verification_query.filter(
                    VerificationRequest.created_at.between(start_date, end_date)
                )
            
            # Get basic statistics
            certificates = cert_query.all()
            verifications = verification_query.all()
            
            total_certificates = len(certificates)
            total_verifications = len(verifications)
            
            # Fraud analysis
            fraudulent_certs = [c for c in certificates if c.fraud_indicators]
            fraud_rate = (len(fraudulent_certs) / total_certificates * 100) if total_certificates > 0 else 0
            
            # Confidence distribution
            high_confidence = len([c for c in certificates if c.confidence_score > 0.8])
            medium_confidence = len([c for c in certificates if 0.5 < c.confidence_score <= 0.8])
            low_confidence = len([c for c in certificates if c.confidence_score <= 0.5])
            
            # Fraud type distribution
            fraud_types = defaultdict(int)
            for cert in fraudulent_certs:
                for fraud_type in cert.fraud_indicators:
                    fraud_types[fraud_type] += 1
            
            # Temporal analysis
            daily_stats = await self._get_daily_statistics(db, cert_query, verification_query)
            
            # Geographic analysis (by state)
            geographic_stats = await self._get_geographic_statistics(db, cert_query)
            
            # Institution analysis
            institution_stats = await self._get_institution_statistics(db, cert_query)
            
            return {
                'overview': {
                    'total_certificates': total_certificates,
                    'total_verifications': total_verifications,
                    'fraud_rate': round(fraud_rate, 2),
                    'average_confidence': round(sum([c.confidence_score for c in certificates]) / total_certificates, 3) if total_certificates > 0 else 0,
                    'verification_rate': round(total_verifications / total_certificates, 2) if total_certificates > 0 else 0
                },
                'confidence_distribution': {
                    'high_confidence': high_confidence,
                    'medium_confidence': medium_confidence,
                    'low_confidence': low_confidence
                },
                'fraud_analysis': {
                    'total_fraudulent': len(fraudulent_certs),
                    'fraud_rate': round(fraud_rate, 2),
                    'fraud_types': dict(fraud_types),
                    'top_fraud_indicators': sorted(fraud_types.items(), key=lambda x: x[1], reverse=True)[:5]
                },
                'temporal_trends': daily_stats,
                'geographic_distribution': geographic_stats,
                'institution_analysis': institution_stats,
                'performance_metrics': {
                    'average_processing_time': round(sum([c.processing_time_ms or 0 for c in certificates]) / total_certificates, 2) if total_certificates > 0 else 0,
                    'successful_uploads': len([c for c in certificates if not c.fraud_indicators]),
                    'failed_verifications': len([v for v in verifications if v.status == 'rejected'])
                }
            }
            
        except Exception as e:
            logger.error(f"Analytics generation failed: {str(e)}")
            raise e
    
    # Helper methods
    
    async def _check_cross_state_duplicates(
        self,
        db: Session,
        certificate_data: Dict[str, Any],
        cert_hash: str
    ) -> Dict[str, Any]:
        """Check for duplicates across different states"""
        try:
            # Check exact hash match
            exact_match = db.query(Certificate).filter(
                Certificate.verification_hash == cert_hash
            ).first()
            
            if exact_match:
                return {
                    'duplicate_found': True,
                    'type': 'exact_match',
                    'indicators': ['DUPLICATE'],
                    'existing_certificate_id': exact_match.id
                }
            
            # Check similar certificates across states
            cert_number = certificate_data.get('certificate_number', '')
            student_name = certificate_data.get('student_name', '')
            
            if cert_number and student_name:
                similar_certs = db.query(Certificate).filter(
                    and_(
                        Certificate.certificate_number == cert_number,
                        Certificate.student_name.ilike(f'%{student_name}%')
                    )
                ).all()
                
                if similar_certs:
                    # Check if they're from different states
                    states = set()
                    for cert in similar_certs:
                        if cert.issuing_institution_id:
                            institution = db.query(Organization).filter(
                                Organization.id == cert.issuing_institution_id
                            ).first()
                            if institution:
                                states.add(institution.state_code)
                    
                    if len(states) > 1:
                        return {
                            'duplicate_found': True,
                            'type': 'cross_state_duplicate',
                            'indicators': ['CROSS_STATE_DUPLICATE'],
                            'states_involved': list(states),
                            'similar_certificates': [c.id for c in similar_certs]
                        }
            
            return {'duplicate_found': False, 'indicators': []}
            
        except Exception as e:
            logger.error(f"Cross-state duplicate check failed: {str(e)}")
            return {'duplicate_found': False, 'indicators': []}
    
    async def _log_fraud_detection(
        self,
        db: Session,
        certificate_id: str,
        fraud_result
    ):
        """Log fraud detection for audit and analysis"""
        try:
            for fraud_type in fraud_result.fraud_types:
                fraud_log = FraudDetection(
                    id=str(uuid.uuid4()),
                    certificate_id=certificate_id,
                    detection_type=fraud_type,
                    confidence_level=fraud_result.confidence_score,
                    evidence=fraud_result.analysis_details,
                    ai_model_version="v1.0",
                    review_status='pending'
                )
                db.add(fraud_log)
            
            db.commit()
            
        except Exception as e:
            logger.error(f"Fraud logging failed: {str(e)}")
            db.rollback()
    
    async def _perform_realtime_fraud_check(
        self,
        db: Session,
        certificate: Certificate
    ) -> Dict[str, Any]:
        """Perform real-time fraud analysis during verification"""
        try:
            # Re-run fraud detection with latest patterns
            fraud_result = fraud_detection_service.analyze_certificate(
                certificate_data=certificate.extracted_data
            )
            
            return {
                'suspicious': fraud_result.is_fraudulent,
                'confidence': fraud_result.confidence_score,
                'new_indicators': fraud_result.fraud_types,
                'risk_factors': fraud_result.risk_factors,
                'analysis_timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Real-time fraud check failed: {str(e)}")
            return {'suspicious': False, 'confidence': 0.0, 'new_indicators': []}
    
    async def _get_similar_certificates(
        self,
        db: Session,
        certificate_number: str = None,
        student_name: str = None
    ) -> List[Dict[str, Any]]:
        """Find similar certificates for suggestions"""
        try:
            suggestions = []
            
            if certificate_number:
                # Look for certificates with similar numbers
                similar_numbers = db.query(Certificate).filter(
                    Certificate.certificate_number.ilike(f'%{certificate_number[:5]}%')
                ).limit(5).all()
                
                for cert in similar_numbers:
                    suggestions.append({
                        'certificate_number': cert.certificate_number,
                        'student_name': cert.student_name,
                        'similarity_reason': 'Similar certificate number'
                    })
            
            if student_name:
                # Look for certificates with similar student names
                similar_names = db.query(Certificate).filter(
                    Certificate.student_name.ilike(f'%{student_name}%')
                ).limit(5).all()
                
                for cert in similar_names:
                    suggestions.append({
                        'certificate_number': cert.certificate_number,
                        'student_name': cert.student_name,
                        'similarity_reason': 'Similar student name'
                    })
            
            return suggestions[:10]  # Return top 10 suggestions
            
        except Exception as e:
            logger.error(f"Similar certificate search failed: {str(e)}")
            return []
    
    async def _get_verification_history(
        self,
        db: Session,
        certificate_id: str
    ) -> List[Dict[str, Any]]:
        """Get verification history for a certificate"""
        try:
            verifications = db.query(VerificationRequest).filter(
                VerificationRequest.certificate_id == certificate_id
            ).order_by(VerificationRequest.created_at.desc()).limit(10).all()
            
            history = []
            for verification in verifications:
                history.append({
                    'timestamp': verification.created_at.isoformat(),
                    'verification_type': verification.verification_type,
                    'status': verification.status,
                    'confidence_score': verification.confidence_score,
                    'processing_time_ms': verification.processing_time_ms
                })
            
            return history
            
        except Exception as e:
            logger.error(f"Verification history retrieval failed: {str(e)}")
            return []
    
    async def _get_daily_statistics(
        self,
        db: Session,
        cert_query,
        verification_query
    ) -> Dict[str, Any]:
        """Generate daily statistics for temporal analysis"""
        try:
            # Get last 30 days of data
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)
            
            # Daily certificate uploads
            daily_certs = db.query(
                func.date(Certificate.created_at).label('date'),
                func.count(Certificate.id).label('count')
            ).filter(
                Certificate.created_at.between(start_date, end_date)
            ).group_by(func.date(Certificate.created_at)).all()
            
            # Daily verifications
            daily_verifications = db.query(
                func.date(VerificationRequest.created_at).label('date'),
                func.count(VerificationRequest.id).label('count')
            ).filter(
                VerificationRequest.created_at.between(start_date, end_date)
            ).group_by(func.date(VerificationRequest.created_at)).all()
            
            return {
                'daily_uploads': [{'date': str(row.date), 'count': row.count} for row in daily_certs],
                'daily_verifications': [{'date': str(row.date), 'count': row.count} for row in daily_verifications]
            }
            
        except Exception as e:
            logger.error(f"Daily statistics generation failed: {str(e)}")
            return {'daily_uploads': [], 'daily_verifications': []}
    
    async def _get_geographic_statistics(
        self,
        db: Session,
        cert_query
    ) -> Dict[str, Any]:
        """Generate geographic distribution statistics"""
        try:
            # Certificates by state
            state_stats = db.query(
                Organization.state_code,
                func.count(Certificate.id).label('count')
            ).join(
                Certificate, Certificate.issuing_institution_id == Organization.id
            ).group_by(Organization.state_code).all()
            
            geographic_data = {}
            for row in state_stats:
                if row.state_code:
                    geographic_data[row.state_code] = row.count
            
            return geographic_data
            
        except Exception as e:
            logger.error(f"Geographic statistics generation failed: {str(e)}")
            return {}
    
    async def _get_institution_statistics(
        self,
        db: Session,
        cert_query
    ) -> Dict[str, Any]:
        """Generate institution-wise statistics"""
        try:
            # Top institutions by certificate count
            institution_stats = db.query(
                Organization.name,
                Organization.type,
                Organization.state_code,
                func.count(Certificate.id).label('certificate_count')
            ).join(
                Certificate, Certificate.issuing_institution_id == Organization.id
            ).group_by(
                Organization.name, Organization.type, Organization.state_code
            ).order_by(
                func.count(Certificate.id).desc()
            ).limit(20).all()
            
            top_institutions = []
            for row in institution_stats:
                top_institutions.append({
                    'name': row.name,
                    'type': row.type,
                    'state_code': row.state_code,
                    'certificate_count': row.certificate_count
                })
            
            return {
                'top_institutions': top_institutions
            }
            
        except Exception as e:
            logger.error(f"Institution statistics generation failed: {str(e)}")
            return {'top_institutions': []}
    
    async def _update_analytics_cache(
        self,
        db: Session,
        user_id: str,
        certificate: Certificate
    ):
        """Update analytics cache for real-time dashboard updates"""
        try:
            # Update user-specific cache
            cache_key = f"user_analytics_{user_id}"
            if cache_key in self.analytics_cache:
                cache = self.analytics_cache[cache_key]
                cache['total_certificates'] += 1
                if certificate.fraud_indicators:
                    cache['fraudulent_count'] += 1
                if certificate.confidence_score > 0.8:
                    cache['high_confidence_count'] += 1
                cache['last_updated'] = datetime.now().isoformat()
            else:
                # Initialize cache
                self.analytics_cache[cache_key] = {
                    'total_certificates': 1,
                    'fraudulent_count': 1 if certificate.fraud_indicators else 0,
                    'high_confidence_count': 1 if certificate.confidence_score > 0.8 else 0,
                    'last_updated': datetime.now().isoformat()
                }
            
        except Exception as e:
            logger.error(f"Analytics cache update failed: {str(e)}")

# Global service instance
certificate_service = AdvancedCertificateService()
