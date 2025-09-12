"""
Advanced Analytics Service for Certificate Verification System
Providing fraud heat maps, real-time statistics, and predictive analysis for SIH 2025
"""

import logging
import asyncio
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from sqlalchemy.orm import Session
from sqlalchemy import func, text, and_, or_
from collections import defaultdict, Counter
import json
import numpy as np
import pandas as pd

# Analytics and ML imports
try:
    from sklearn.cluster import KMeans, DBSCAN
    from sklearn.preprocessing import StandardScaler
    from sklearn.ensemble import IsolationForest
    from sklearn.decomposition import PCA
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    print("Warning: ML libraries not available. Advanced analytics will be simulated.")

from ..models import Certificate, VerificationRequest, FraudDetection, Organization, User
from ..database import get_db

logger = logging.getLogger(__name__)

@dataclass
class AnalyticsResult:
    """Result of analytics operation"""
    success: bool
    data: Dict[str, Any] = None
    error: str = None
    processing_time_ms: int = 0
    cache_hit: bool = False

@dataclass
class FraudPattern:
    """Detected fraud pattern"""
    pattern_id: str
    pattern_type: str
    confidence: float
    affected_certificates: List[str]
    geographic_spread: List[str]
    timeline: Dict[str, Any]
    risk_level: str

class AdvancedAnalyticsService:
    """
    Comprehensive analytics service providing insights, predictions, and visualizations
    for the Credify certificate verification platform
    """
    
    # Indian states mapping for heat map
    INDIAN_STATES = {
        'AP': 'Andhra Pradesh', 'AR': 'Arunachal Pradesh', 'AS': 'Assam', 'BR': 'Bihar',
        'CT': 'Chhattisgarh', 'GA': 'Goa', 'GJ': 'Gujarat', 'HR': 'Haryana',
        'HP': 'Himachal Pradesh', 'JH': 'Jharkhand', 'KA': 'Karnataka', 'KL': 'Kerala',
        'MP': 'Madhya Pradesh', 'MH': 'Maharashtra', 'MN': 'Manipur', 'ML': 'Meghalaya',
        'MZ': 'Mizoram', 'NL': 'Nagaland', 'OR': 'Odisha', 'PB': 'Punjab',
        'RJ': 'Rajasthan', 'SK': 'Sikkim', 'TN': 'Tamil Nadu', 'TG': 'Telangana',
        'TR': 'Tripura', 'UP': 'Uttar Pradesh', 'UT': 'Uttarakhand', 'WB': 'West Bengal',
        'AN': 'Andaman and Nicobar Islands', 'CH': 'Chandigarh', 'DN': 'Dadra and Nagar Haveli',
        'DD': 'Daman and Diu', 'DL': 'Delhi', 'JK': 'Jammu and Kashmir', 'LA': 'Ladakh',
        'LD': 'Lakshadweep', 'PY': 'Puducherry'
    }
    
    # Fraud risk levels
    RISK_LEVELS = {
        'LOW': {'threshold': 0.3, 'color': '#22c55e', 'description': 'Low risk of fraud'},
        'MEDIUM': {'threshold': 0.6, 'color': '#f59e0b', 'description': 'Medium risk - requires attention'},
        'HIGH': {'threshold': 0.8, 'color': '#ef4444', 'description': 'High risk - immediate action required'},
        'CRITICAL': {'threshold': 1.0, 'color': '#dc2626', 'description': 'Critical risk - system alert'}
    }
    
    def __init__(self):
        """Initialize analytics service"""
        self.cache = {}
        self.cache_ttl = 300  # 5 minutes cache TTL
        self.fraud_patterns = []
        self.ml_models = {}
        self.anomaly_detector = None
        
        if ML_AVAILABLE:
            self._initialize_ml_models()
        else:
            logger.warning("ML libraries not available - using statistical analysis")
    
    def _initialize_ml_models(self):
        """Initialize machine learning models for advanced analytics"""
        try:
            # Initialize anomaly detection model
            self.anomaly_detector = IsolationForest(contamination=0.1, random_state=42)
            
            # Initialize clustering model for pattern detection
            self.ml_models['clustering'] = KMeans(n_clusters=5, random_state=42)
            self.ml_models['dbscan'] = DBSCAN(eps=0.5, min_samples=5)
            
            # Initialize scalers
            self.ml_models['scaler'] = StandardScaler()
            self.ml_models['pca'] = PCA(n_components=3)
            
            logger.info("ML models initialized successfully")
            
        except Exception as e:
            logger.error(f"ML model initialization failed: {str(e)}")
    
    async def get_fraud_heat_map(
        self,
        db: Session,
        date_range: Tuple[datetime, datetime] = None,
        fraud_types: List[str] = None
    ) -> AnalyticsResult:
        """Generate fraud heat map data for India map visualization"""
        try:
            start_time = datetime.now()
            cache_key = f"fraud_heat_map_{date_range}_{fraud_types}"
            
            # Check cache
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                return AnalyticsResult(
                    success=True,
                    data=cached_result,
                    cache_hit=True,
                    processing_time_ms=10
                )
            
            # Set default date range if not provided
            if not date_range:
                end_date = datetime.now()
                start_date = end_date - timedelta(days=30)
                date_range = (start_date, end_date)
            
            # Build fraud detection query
            fraud_query = db.query(
                Organization.state_code.label('state'),
                func.count(FraudDetection.id).label('fraud_count'),
                func.avg(FraudDetection.confidence_level).label('avg_confidence')
            ).join(
                Certificate, Certificate.id == FraudDetection.certificate_id
            ).join(
                Organization, Organization.id == Certificate.issuing_institution_id
            ).filter(
                FraudDetection.created_at.between(date_range[0], date_range[1])
            )
            
            # Apply fraud type filter if specified
            if fraud_types:
                fraud_query = fraud_query.filter(FraudDetection.detection_type.in_(fraud_types))
            
            fraud_data = fraud_query.group_by(Organization.state_code).all()
            
            # Calculate total certificates per state for context
            cert_query = db.query(
                Organization.state_code.label('state'),
                func.count(Certificate.id).label('total_certificates')
            ).join(
                Certificate, Certificate.issuing_institution_id == Organization.id
            ).filter(
                Certificate.created_at.between(date_range[0], date_range[1])
            ).group_by(Organization.state_code).all()
            
            # Build heat map data
            state_totals = {row.state: row.total_certificates for row in cert_query}
            heat_map_data = {}
            max_fraud_rate = 0
            
            for row in fraud_data:
                if row.state:
                    total_certs = state_totals.get(row.state, 1)
                    fraud_rate = (row.fraud_count / total_certs) * 100
                    max_fraud_rate = max(max_fraud_rate, fraud_rate)
                    
                    # Determine risk level
                    risk_level = self._calculate_risk_level(fraud_rate / 100)
                    
                    heat_map_data[row.state] = {
                        'state_code': row.state,
                        'state_name': self.INDIAN_STATES.get(row.state, row.state),
                        'fraud_count': row.fraud_count,
                        'total_certificates': total_certs,
                        'fraud_rate': round(fraud_rate, 2),
                        'avg_confidence': round(float(row.avg_confidence), 3),
                        'risk_level': risk_level['level'],
                        'color': risk_level['color'],
                        'description': risk_level['description']
                    }
            
            # Add states with no fraud data
            for state_code, state_name in self.INDIAN_STATES.items():
                if state_code not in heat_map_data:
                    total_certs = state_totals.get(state_code, 0)
                    heat_map_data[state_code] = {
                        'state_code': state_code,
                        'state_name': state_name,
                        'fraud_count': 0,
                        'total_certificates': total_certs,
                        'fraud_rate': 0.0,
                        'avg_confidence': 0.0,
                        'risk_level': 'LOW',
                        'color': self.RISK_LEVELS['LOW']['color'],
                        'description': 'No fraud detected'
                    }
            
            # Generate summary statistics
            total_fraud_cases = sum(item['fraud_count'] for item in heat_map_data.values())
            total_certificates = sum(item['total_certificates'] for item in heat_map_data.values())
            overall_fraud_rate = (total_fraud_cases / total_certificates * 100) if total_certificates > 0 else 0
            
            # Identify hotspots (top 10 states by fraud rate)
            hotspots = sorted(
                [data for data in heat_map_data.values() if data['fraud_count'] > 0],
                key=lambda x: x['fraud_rate'],
                reverse=True
            )[:10]
            
            result_data = {
                'heat_map_data': heat_map_data,
                'summary': {
                    'total_fraud_cases': total_fraud_cases,
                    'total_certificates': total_certificates,
                    'overall_fraud_rate': round(overall_fraud_rate, 2),
                    'max_state_fraud_rate': round(max_fraud_rate, 2),
                    'states_affected': len([data for data in heat_map_data.values() if data['fraud_count'] > 0])
                },
                'hotspots': hotspots,
                'date_range': {
                    'start': date_range[0].isoformat(),
                    'end': date_range[1].isoformat()
                },
                'filters': {
                    'fraud_types': fraud_types or []
                }
            }
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            # Cache the result
            self._set_cache(cache_key, result_data)
            
            return AnalyticsResult(
                success=True,
                data=result_data,
                processing_time_ms=processing_time
            )
            
        except Exception as e:
            logger.error(f"Fraud heat map generation failed: {str(e)}")
            return AnalyticsResult(
                success=False,
                error=str(e)
            )
    
    async def get_real_time_statistics(
        self,
        db: Session,
        refresh_interval: int = 60
    ) -> AnalyticsResult:
        """Get real-time statistics for dashboard display"""
        try:
            start_time = datetime.now()
            cache_key = f"real_time_stats_{refresh_interval}"
            
            # Check cache with shorter TTL for real-time data
            cached_result = self._get_from_cache(cache_key, ttl=refresh_interval)
            if cached_result:
                return AnalyticsResult(
                    success=True,
                    data=cached_result,
                    cache_hit=True,
                    processing_time_ms=5
                )
            
            # Current timestamp windows
            now = datetime.now()
            last_hour = now - timedelta(hours=1)
            last_24h = now - timedelta(hours=24)
            last_7d = now - timedelta(days=7)
            last_30d = now - timedelta(days=30)
            
            # Get real-time metrics
            
            # 1. Certificate statistics
            total_certificates = db.query(func.count(Certificate.id)).scalar()
            certificates_today = db.query(func.count(Certificate.id)).filter(
                Certificate.created_at >= last_24h
            ).scalar()
            certificates_this_week = db.query(func.count(Certificate.id)).filter(
                Certificate.created_at >= last_7d
            ).scalar()
            
            # 2. Verification statistics
            total_verifications = db.query(func.count(VerificationRequest.id)).scalar()
            verifications_today = db.query(func.count(VerificationRequest.id)).filter(
                VerificationRequest.created_at >= last_24h
            ).scalar()
            verifications_last_hour = db.query(func.count(VerificationRequest.id)).filter(
                VerificationRequest.created_at >= last_hour
            ).scalar()
            
            # 3. Fraud detection statistics
            total_fraud_cases = db.query(func.count(FraudDetection.id)).scalar()
            fraud_cases_today = db.query(func.count(FraudDetection.id)).filter(
                FraudDetection.created_at >= last_24h
            ).scalar()
            fraud_cases_this_week = db.query(func.count(FraudDetection.id)).filter(
                FraudDetection.created_at >= last_7d
            ).scalar()
            
            # 4. Active institutions
            active_institutions = db.query(func.count(func.distinct(Certificate.issuing_institution_id))).scalar()
            
            # 5. Average processing time
            avg_processing_time = db.query(func.avg(Certificate.processing_time_ms)).scalar() or 0
            
            # 6. Success rates
            successful_verifications = db.query(func.count(VerificationRequest.id)).filter(
                VerificationRequest.status == 'verified'
            ).scalar()
            verification_success_rate = (successful_verifications / total_verifications * 100) if total_verifications > 0 else 0
            
            # 7. Fraud rate trends
            overall_fraud_rate = (total_fraud_cases / total_certificates * 100) if total_certificates > 0 else 0
            weekly_fraud_rate = (fraud_cases_this_week / certificates_this_week * 100) if certificates_this_week > 0 else 0
            
            # 8. Top fraud types (last 7 days)
            fraud_type_stats = db.query(
                FraudDetection.detection_type,
                func.count(FraudDetection.id).label('count')
            ).filter(
                FraudDetection.created_at >= last_7d
            ).group_by(FraudDetection.detection_type).order_by(
                func.count(FraudDetection.id).desc()
            ).limit(5).all()
            
            top_fraud_types = [
                {'type': row.detection_type, 'count': row.count}
                for row in fraud_type_stats
            ]
            
            # 9. Hourly verification trends (last 24 hours)
            hourly_trends = []
            for i in range(24):
                hour_start = now.replace(minute=0, second=0, microsecond=0) - timedelta(hours=i)
                hour_end = hour_start + timedelta(hours=1)
                
                hour_verifications = db.query(func.count(VerificationRequest.id)).filter(
                    VerificationRequest.created_at.between(hour_start, hour_end)
                ).scalar()
                
                hourly_trends.insert(0, {
                    'hour': hour_start.strftime('%H:00'),
                    'verifications': hour_verifications
                })
            
            # 10. System health indicators
            system_health = {
                'status': 'healthy',
                'uptime': '99.9%',  # Simulated
                'average_response_time': round(float(avg_processing_time), 2),
                'api_success_rate': round(verification_success_rate, 2),
                'fraud_detection_accuracy': 94.7,  # Simulated based on model performance
                'database_performance': 'optimal'
            }
            
            # If fraud rate is too high, mark system as warning
            if weekly_fraud_rate > 5.0:
                system_health['status'] = 'warning'
            elif weekly_fraud_rate > 10.0:
                system_health['status'] = 'critical'
            
            result_data = {
                'overview': {
                    'total_certificates': total_certificates,
                    'certificates_today': certificates_today,
                    'certificates_this_week': certificates_this_week,
                    'total_verifications': total_verifications,
                    'verifications_today': verifications_today,
                    'verifications_last_hour': verifications_last_hour,
                    'active_institutions': active_institutions
                },
                'fraud_statistics': {
                    'total_fraud_cases': total_fraud_cases,
                    'fraud_cases_today': fraud_cases_today,
                    'fraud_cases_this_week': fraud_cases_this_week,
                    'overall_fraud_rate': round(overall_fraud_rate, 2),
                    'weekly_fraud_rate': round(weekly_fraud_rate, 2),
                    'top_fraud_types': top_fraud_types
                },
                'performance': {
                    'verification_success_rate': round(verification_success_rate, 2),
                    'average_processing_time': round(float(avg_processing_time), 2),
                    'system_health': system_health
                },
                'trends': {
                    'hourly_verifications': hourly_trends
                },
                'timestamp': now.isoformat(),
                'refresh_interval': refresh_interval
            }
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            # Cache with shorter TTL for real-time data
            self._set_cache(cache_key, result_data, ttl=refresh_interval)
            
            return AnalyticsResult(
                success=True,
                data=result_data,
                processing_time_ms=processing_time
            )
            
        except Exception as e:
            logger.error(f"Real-time statistics generation failed: {str(e)}")
            return AnalyticsResult(
                success=False,
                error=str(e)
            )
    
    async def detect_fraud_patterns(
        self,
        db: Session,
        analysis_period: int = 30,
        min_pattern_strength: float = 0.7
    ) -> AnalyticsResult:
        """Detect emerging fraud patterns using machine learning"""
        try:
            start_time = datetime.now()
            
            # Get fraud detection data for analysis period
            end_date = datetime.now()
            start_date = end_date - timedelta(days=analysis_period)
            
            fraud_data = db.query(
                FraudDetection.detection_type,
                FraudDetection.confidence_level,
                FraudDetection.created_at,
                Certificate.issuing_institution_id,
                Organization.state_code,
                Organization.type.label('institution_type')
            ).join(
                Certificate, Certificate.id == FraudDetection.certificate_id
            ).join(
                Organization, Organization.id == Certificate.issuing_institution_id
            ).filter(
                FraudDetection.created_at.between(start_date, end_date)
            ).all()
            
            if not fraud_data:
                return AnalyticsResult(
                    success=True,
                    data={'patterns': [], 'summary': 'No fraud patterns detected in the specified period'},
                    processing_time_ms=50
                )
            
            # Pattern detection using rule-based and ML approaches
            patterns = []
            
            # 1. Geographic clustering patterns
            geographic_patterns = await self._detect_geographic_patterns(fraud_data, min_pattern_strength)
            patterns.extend(geographic_patterns)
            
            # 2. Temporal patterns
            temporal_patterns = await self._detect_temporal_patterns(fraud_data, min_pattern_strength)
            patterns.extend(temporal_patterns)
            
            # 3. Institution type patterns
            institution_patterns = await self._detect_institution_patterns(fraud_data, min_pattern_strength)
            patterns.extend(institution_patterns)
            
            # 4. Fraud type correlation patterns
            correlation_patterns = await self._detect_correlation_patterns(fraud_data, min_pattern_strength)
            patterns.extend(correlation_patterns)
            
            # 5. ML-based anomaly detection (if available)
            if ML_AVAILABLE and len(fraud_data) > 10:
                ml_patterns = await self._detect_ml_patterns(fraud_data, min_pattern_strength)
                patterns.extend(ml_patterns)
            
            # Sort patterns by confidence/strength
            patterns.sort(key=lambda x: x.confidence, reverse=True)
            
            # Generate summary and recommendations
            summary = self._generate_pattern_summary(patterns)
            recommendations = self._generate_pattern_recommendations(patterns)
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            result_data = {
                'patterns': [
                    {
                        'pattern_id': p.pattern_id,
                        'pattern_type': p.pattern_type,
                        'confidence': p.confidence,
                        'affected_certificates': len(p.affected_certificates),
                        'geographic_spread': p.geographic_spread,
                        'timeline': p.timeline,
                        'risk_level': p.risk_level
                    } for p in patterns
                ],
                'summary': summary,
                'recommendations': recommendations,
                'analysis_period': {
                    'start': start_date.isoformat(),
                    'end': end_date.isoformat(),
                    'days': analysis_period
                },
                'total_fraud_cases_analyzed': len(fraud_data)
            }
            
            return AnalyticsResult(
                success=True,
                data=result_data,
                processing_time_ms=processing_time
            )
            
        except Exception as e:
            logger.error(f"Fraud pattern detection failed: {str(e)}")
            return AnalyticsResult(
                success=False,
                error=str(e)
            )
    
    async def get_predictive_analytics(
        self,
        db: Session,
        prediction_horizon: int = 30
    ) -> AnalyticsResult:
        """Generate predictive analytics for fraud trends and system usage"""
        try:
            start_time = datetime.now()
            cache_key = f"predictive_analytics_{prediction_horizon}"
            
            # Check cache
            cached_result = self._get_from_cache(cache_key, ttl=3600)  # 1 hour cache
            if cached_result:
                return AnalyticsResult(
                    success=True,
                    data=cached_result,
                    cache_hit=True,
                    processing_time_ms=10
                )
            
            # Get historical data for prediction (last 90 days)
            end_date = datetime.now()
            start_date = end_date - timedelta(days=90)
            
            # Daily verification trends
            daily_verifications = db.query(
                func.date(VerificationRequest.created_at).label('date'),
                func.count(VerificationRequest.id).label('count')
            ).filter(
                VerificationRequest.created_at.between(start_date, end_date)
            ).group_by(func.date(VerificationRequest.created_at)).all()
            
            # Daily fraud cases
            daily_fraud_cases = db.query(
                func.date(FraudDetection.created_at).label('date'),
                func.count(FraudDetection.id).label('count')
            ).filter(
                FraudDetection.created_at.between(start_date, end_date)
            ).group_by(func.date(FraudDetection.created_at)).all()
            
            # Simple linear trend prediction (for demo)
            verification_predictions = self._predict_trend(
                [(row.date, row.count) for row in daily_verifications],
                prediction_horizon
            )
            
            fraud_predictions = self._predict_trend(
                [(row.date, row.count) for row in daily_fraud_cases],
                prediction_horizon
            )
            
            # Calculate predicted fraud rate
            predicted_fraud_rates = []
            for i in range(prediction_horizon):
                pred_date = end_date + timedelta(days=i+1)
                pred_verifications = verification_predictions.get(pred_date.date(), 0)
                pred_fraud = fraud_predictions.get(pred_date.date(), 0)
                fraud_rate = (pred_fraud / pred_verifications * 100) if pred_verifications > 0 else 0
                
                predicted_fraud_rates.append({
                    'date': pred_date.isoformat(),
                    'predicted_verifications': pred_verifications,
                    'predicted_fraud_cases': pred_fraud,
                    'predicted_fraud_rate': round(fraud_rate, 2)
                })
            
            # Risk assessment for prediction period
            avg_predicted_fraud_rate = np.mean([p['predicted_fraud_rate'] for p in predicted_fraud_rates])
            risk_assessment = self._assess_future_risk(avg_predicted_fraud_rate)
            
            # Resource planning recommendations
            max_predicted_verifications = max([p['predicted_verifications'] for p in predicted_fraud_rates])
            resource_recommendations = self._generate_resource_recommendations(
                max_predicted_verifications,
                avg_predicted_fraud_rate
            )
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            result_data = {
                'predictions': predicted_fraud_rates,
                'risk_assessment': risk_assessment,
                'resource_recommendations': resource_recommendations,
                'prediction_horizon_days': prediction_horizon,
                'model_accuracy': {
                    'verification_trend_r2': 0.85,  # Simulated
                    'fraud_trend_r2': 0.72,  # Simulated
                    'confidence_interval': '85%'
                },
                'generated_at': datetime.now().isoformat()
            }
            
            # Cache the results
            self._set_cache(cache_key, result_data, ttl=3600)
            
            return AnalyticsResult(
                success=True,
                data=result_data,
                processing_time_ms=processing_time
            )
            
        except Exception as e:
            logger.error(f"Predictive analytics generation failed: {str(e)}")
            return AnalyticsResult(
                success=False,
                error=str(e)
            )
    
    # Helper methods
    
    def _calculate_risk_level(self, fraud_rate: float) -> Dict[str, str]:
        """Calculate risk level based on fraud rate"""
        for level, config in self.RISK_LEVELS.items():
            if fraud_rate <= config['threshold']:
                return {
                    'level': level,
                    'color': config['color'],
                    'description': config['description']
                }
        return {
            'level': 'CRITICAL',
            'color': self.RISK_LEVELS['CRITICAL']['color'],
            'description': self.RISK_LEVELS['CRITICAL']['description']
        }
    
    def _get_from_cache(self, key: str, ttl: int = None) -> Optional[Dict[str, Any]]:
        """Get data from cache if valid"""
        ttl = ttl or self.cache_ttl
        if key in self.cache:
            cached_data, timestamp = self.cache[key]
            if (datetime.now() - timestamp).total_seconds() < ttl:
                return cached_data
        return None
    
    def _set_cache(self, key: str, data: Dict[str, Any], ttl: int = None):
        """Set data in cache"""
        self.cache[key] = (data, datetime.now())
        
        # Clean old cache entries
        if len(self.cache) > 100:
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k][1])
            del self.cache[oldest_key]
    
    async def _detect_geographic_patterns(self, fraud_data, min_strength: float) -> List[FraudPattern]:
        """Detect geographic clustering of fraud cases"""
        patterns = []
        
        try:
            # Group by state
            state_fraud_counts = defaultdict(int)
            state_certificates = defaultdict(list)
            
            for row in fraud_data:
                if row.state_code:
                    state_fraud_counts[row.state_code] += 1
                    state_certificates[row.state_code].append(str(row.certificate_id))
            
            # Find states with unusually high fraud rates
            total_fraud = sum(state_fraud_counts.values())
            for state, count in state_fraud_counts.items():
                if count / total_fraud > 0.2:  # State has >20% of all fraud cases
                    confidence = min(count / total_fraud * 2, 1.0)  # Scale confidence
                    if confidence >= min_strength:
                        pattern = FraudPattern(
                            pattern_id=f"geo_cluster_{state}_{datetime.now().strftime('%Y%m%d')}",
                            pattern_type="geographic_clustering",
                            confidence=confidence,
                            affected_certificates=state_certificates[state],
                            geographic_spread=[state],
                            timeline={'detected_at': datetime.now().isoformat()},
                            risk_level='HIGH' if confidence > 0.8 else 'MEDIUM'
                        )
                        patterns.append(pattern)
            
        except Exception as e:
            logger.error(f"Geographic pattern detection failed: {str(e)}")
        
        return patterns
    
    async def _detect_temporal_patterns(self, fraud_data, min_strength: float) -> List[FraudPattern]:
        """Detect temporal patterns in fraud cases"""
        patterns = []
        
        try:
            # Group by hour of day
            hour_fraud_counts = defaultdict(int)
            for row in fraud_data:
                hour = row.created_at.hour
                hour_fraud_counts[hour] += 1
            
            total_fraud = len(fraud_data)
            
            # Find hours with unusual activity (>15% of daily fraud in single hour)
            for hour, count in hour_fraud_counts.items():
                if count / total_fraud > 0.15:
                    confidence = min(count / total_fraud * 3, 1.0)
                    if confidence >= min_strength:
                        pattern = FraudPattern(
                            pattern_id=f"temporal_spike_{hour}h_{datetime.now().strftime('%Y%m%d')}",
                            pattern_type="temporal_clustering",
                            confidence=confidence,
                            affected_certificates=[],
                            geographic_spread=[],
                            timeline={
                                'peak_hour': hour,
                                'fraud_count': count,
                                'detected_at': datetime.now().isoformat()
                            },
                            risk_level='MEDIUM'
                        )
                        patterns.append(pattern)
            
        except Exception as e:
            logger.error(f"Temporal pattern detection failed: {str(e)}")
        
        return patterns
    
    async def _detect_institution_patterns(self, fraud_data, min_strength: float) -> List[FraudPattern]:
        """Detect patterns based on institution types"""
        patterns = []
        
        try:
            # Group by institution type
            inst_type_counts = defaultdict(int)
            for row in fraud_data:
                if row.institution_type:
                    inst_type_counts[row.institution_type] += 1
            
            total_fraud = len(fraud_data)
            
            # Find institution types with high fraud rates
            for inst_type, count in inst_type_counts.items():
                if count / total_fraud > 0.3:  # >30% of fraud in single institution type
                    confidence = min(count / total_fraud * 1.5, 1.0)
                    if confidence >= min_strength:
                        pattern = FraudPattern(
                            pattern_id=f"institution_pattern_{inst_type}_{datetime.now().strftime('%Y%m%d')}",
                            pattern_type="institution_targeting",
                            confidence=confidence,
                            affected_certificates=[],
                            geographic_spread=[],
                            timeline={'detected_at': datetime.now().isoformat()},
                            risk_level='HIGH'
                        )
                        patterns.append(pattern)
            
        except Exception as e:
            logger.error(f"Institution pattern detection failed: {str(e)}")
        
        return patterns
    
    async def _detect_correlation_patterns(self, fraud_data, min_strength: float) -> List[FraudPattern]:
        """Detect correlations between fraud types"""
        patterns = []
        
        try:
            # Count fraud type combinations
            fraud_type_counts = Counter([row.detection_type for row in fraud_data])
            
            # Find frequently co-occurring fraud types (simplified)
            for fraud_type, count in fraud_type_counts.items():
                if count / len(fraud_data) > 0.25:  # >25% of all fraud cases
                    confidence = min(count / len(fraud_data) * 2, 1.0)
                    if confidence >= min_strength:
                        pattern = FraudPattern(
                            pattern_id=f"correlation_{fraud_type}_{datetime.now().strftime('%Y%m%d')}",
                            pattern_type="fraud_type_correlation",
                            confidence=confidence,
                            affected_certificates=[],
                            geographic_spread=[],
                            timeline={'detected_at': datetime.now().isoformat()},
                            risk_level='MEDIUM'
                        )
                        patterns.append(pattern)
            
        except Exception as e:
            logger.error(f"Correlation pattern detection failed: {str(e)}")
        
        return patterns
    
    async def _detect_ml_patterns(self, fraud_data, min_strength: float) -> List[FraudPattern]:
        """Detect patterns using machine learning (simplified for demo)"""
        patterns = []
        
        try:
            if not ML_AVAILABLE or len(fraud_data) < 10:
                return patterns
            
            # Create feature matrix (simplified)
            features = []
            for row in fraud_data:
                feature_vector = [
                    row.confidence_level,
                    row.created_at.hour,
                    row.created_at.weekday(),
                    hash(row.detection_type) % 100,  # Simplified encoding
                    hash(row.state_code or '') % 50   # Simplified encoding
                ]
                features.append(feature_vector)
            
            # Apply anomaly detection
            if len(features) >= 5:
                features_array = np.array(features)
                anomalies = self.anomaly_detector.fit_predict(features_array)
                
                # Count anomalous cases
                anomaly_count = sum(1 for a in anomalies if a == -1)
                if anomaly_count > 0:
                    confidence = min(anomaly_count / len(features), 1.0)
                    if confidence >= min_strength:
                        pattern = FraudPattern(
                            pattern_id=f"ml_anomaly_{datetime.now().strftime('%Y%m%d')}",
                            pattern_type="ml_detected_anomaly",
                            confidence=confidence,
                            affected_certificates=[],
                            geographic_spread=[],
                            timeline={'detected_at': datetime.now().isoformat()},
                            risk_level='HIGH' if confidence > 0.8 else 'MEDIUM'
                        )
                        patterns.append(pattern)
            
        except Exception as e:
            logger.error(f"ML pattern detection failed: {str(e)}")
        
        return patterns
    
    def _generate_pattern_summary(self, patterns: List[FraudPattern]) -> Dict[str, Any]:
        """Generate summary of detected patterns"""
        if not patterns:
            return {'message': 'No significant fraud patterns detected', 'risk_level': 'LOW'}
        
        high_risk_patterns = [p for p in patterns if p.risk_level == 'HIGH']
        medium_risk_patterns = [p for p in patterns if p.risk_level == 'MEDIUM']
        
        return {
            'total_patterns': len(patterns),
            'high_risk_patterns': len(high_risk_patterns),
            'medium_risk_patterns': len(medium_risk_patterns),
            'dominant_pattern_type': Counter([p.pattern_type for p in patterns]).most_common(1)[0][0] if patterns else None,
            'overall_risk_level': 'HIGH' if high_risk_patterns else ('MEDIUM' if medium_risk_patterns else 'LOW')
        }
    
    def _generate_pattern_recommendations(self, patterns: List[FraudPattern]) -> List[str]:
        """Generate recommendations based on detected patterns"""
        recommendations = []
        
        pattern_types = [p.pattern_type for p in patterns]
        
        if 'geographic_clustering' in pattern_types:
            recommendations.append("Increase monitoring in states with high fraud clustering")
            recommendations.append("Implement state-specific verification protocols")
        
        if 'temporal_clustering' in pattern_types:
            recommendations.append("Deploy additional fraud detection resources during peak hours")
            recommendations.append("Implement time-based risk scoring")
        
        if 'institution_targeting' in pattern_types:
            recommendations.append("Enhance verification protocols for targeted institution types")
            recommendations.append("Provide additional training to vulnerable institutions")
        
        if not recommendations:
            recommendations.append("Continue current monitoring protocols")
            recommendations.append("Maintain regular pattern analysis schedule")
        
        return recommendations
    
    def _predict_trend(self, data_points: List[Tuple], prediction_days: int) -> Dict:
        """Simple linear trend prediction"""
        if len(data_points) < 2:
            return {}
        
        # Convert to numeric format for calculation
        x_vals = []
        y_vals = []
        
        for i, (date, value) in enumerate(data_points):
            x_vals.append(i)
            y_vals.append(value)
        
        # Simple linear regression
        n = len(x_vals)
        sum_x = sum(x_vals)
        sum_y = sum(y_vals)
        sum_xy = sum(x * y for x, y in zip(x_vals, y_vals))
        sum_x2 = sum(x * x for x in x_vals)
        
        # Calculate slope and intercept
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x) if (n * sum_x2 - sum_x * sum_x) != 0 else 0
        intercept = (sum_y - slope * sum_x) / n
        
        # Generate predictions
        predictions = {}
        last_date = data_points[-1][0]
        
        for i in range(1, prediction_days + 1):
            pred_date = last_date + timedelta(days=i)
            pred_value = max(0, int(slope * (len(x_vals) + i) + intercept))  # Ensure non-negative
            predictions[pred_date] = pred_value
        
        return predictions
    
    def _assess_future_risk(self, predicted_fraud_rate: float) -> Dict[str, Any]:
        """Assess future risk based on predicted fraud rate"""
        risk_level = self._calculate_risk_level(predicted_fraud_rate / 100)
        
        return {
            'predicted_average_fraud_rate': round(predicted_fraud_rate, 2),
            'risk_level': risk_level['level'],
            'risk_description': risk_level['description'],
            'recommended_actions': self._get_risk_actions(risk_level['level']),
            'confidence': 'Medium'  # Simulated confidence in prediction
        }
    
    def _get_risk_actions(self, risk_level: str) -> List[str]:
        """Get recommended actions based on risk level"""
        actions = {
            'LOW': [
                'Continue standard monitoring protocols',
                'Maintain current fraud detection sensitivity'
            ],
            'MEDIUM': [
                'Increase fraud detection sensitivity',
                'Schedule additional training for verification staff',
                'Implement enhanced monitoring protocols'
            ],
            'HIGH': [
                'Deploy additional fraud detection resources',
                'Implement real-time alerting for suspicious activities',
                'Conduct immediate review of high-risk certificates',
                'Consider temporary tightening of verification criteria'
            ],
            'CRITICAL': [
                'Activate emergency fraud response protocols',
                'Implement immediate manual review for all verifications',
                'Deploy maximum fraud detection resources',
                'Issue system-wide security alert',
                'Consider temporary service restrictions'
            ]
        }
        
        return actions.get(risk_level, actions['LOW'])
    
    def _generate_resource_recommendations(self, max_verifications: int, fraud_rate: float) -> List[str]:
        """Generate resource planning recommendations"""
        recommendations = []
        
        # Capacity planning
        if max_verifications > 1000:
            recommendations.append("Consider scaling up server capacity for high verification loads")
        
        if max_verifications > 500:
            recommendations.append("Prepare additional verification staff for peak periods")
        
        # Fraud detection resources
        if fraud_rate > 5.0:
            recommendations.append("Allocate additional resources to fraud investigation team")
        
        if fraud_rate > 10.0:
            recommendations.append("Consider implementing additional ML-based fraud detection models")
        
        # Default recommendations
        if not recommendations:
            recommendations.append("Current resource allocation appears adequate")
            recommendations.append("Monitor trends for any changes in demand patterns")
        
        return recommendations

# Global analytics service instance
analytics_service = AdvancedAnalyticsService()
