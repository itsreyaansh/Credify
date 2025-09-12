"""
External Integration Service for Government and Educational Systems
Supporting UGC, AICTE, State Education Boards, and Professional Councils for SIH 2025
"""

import logging
import asyncio
import aiohttp
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
import json
import hashlib
import re

logger = logging.getLogger(__name__)

@dataclass
class IntegrationResult:
    """Result of external integration operation"""
    success: bool
    data: Dict[str, Any] = None
    error: str = None
    response_time_ms: int = 0
    source: str = None
    cached: bool = False

@dataclass
class InstitutionData:
    """External institution verification data"""
    institution_id: str
    name: str
    type: str
    recognition_status: str
    state_code: str
    accreditation_details: Dict[str, Any]
    contact_info: Dict[str, Any]
    last_verified: datetime
    source: str

class ExternalIntegrationService:
    """
    Comprehensive external integration service for government and educational systems
    Supporting real-time verification with fallback mechanisms
    """
    
    # External system endpoints (mock for demo - in production would be real government APIs)
    EXTERNAL_SYSTEMS = {
        'ugc': {
            'name': 'University Grants Commission',
            'base_url': 'https://api.ugc.ac.in/v1',  # Mock URL
            'endpoints': {
                'institutions': '/institutions',
                'verify': '/verify-institution',
                'courses': '/approved-courses',
                'recognition': '/recognition-status'
            },
            'api_key_header': 'X-UGC-API-Key',
            'rate_limit': 100,  # requests per minute
            'timeout': 30
        },
        'aicte': {
            'name': 'All India Council for Technical Education',
            'base_url': 'https://api.aicte-india.org/v2',  # Mock URL
            'endpoints': {
                'institutions': '/technical-institutions',
                'verify': '/verify-technical-institution',
                'programs': '/approved-programs',
                'accreditation': '/accreditation-status'
            },
            'api_key_header': 'Authorization',
            'rate_limit': 150,
            'timeout': 25
        },
        'cbse': {
            'name': 'Central Board of Secondary Education',
            'base_url': 'https://api.cbse.gov.in/v1',  # Mock URL
            'endpoints': {
                'schools': '/affiliated-schools',
                'verify': '/verify-affiliation',
                'results': '/board-results',
                'certificates': '/certificate-verification'
            },
            'api_key_header': 'X-CBSE-Token',
            'rate_limit': 200,
            'timeout': 20
        },
        'state_boards': {
            'name': 'State Education Boards',
            'base_url': 'https://api.stateedu.gov.in/v1',  # Mock URL
            'endpoints': {
                'boards': '/state-boards',
                'verify': '/verify-board-certificate',
                'institutions': '/state-institutions',
                'results': '/state-results'
            },
            'api_key_header': 'X-State-API-Key',
            'rate_limit': 80,
            'timeout': 35
        },
        'mci': {
            'name': 'Medical Council of India',
            'base_url': 'https://api.nmc.org.in/v1',  # Mock URL
            'endpoints': {
                'colleges': '/medical-colleges',
                'verify': '/verify-medical-degree',
                'doctors': '/registered-doctors',
                'recognition': '/degree-recognition'
            },
            'api_key_header': 'X-NMC-Authorization',
            'rate_limit': 50,
            'timeout': 40
        },
        'bar_council': {
            'name': 'Bar Council of India',
            'base_url': 'https://api.barcouncilofindia.org/v1',  # Mock URL
            'endpoints': {
                'colleges': '/law-colleges',
                'verify': '/verify-law-degree',
                'lawyers': '/enrolled-lawyers',
                'recognition': '/degree-recognition'
            },
            'api_key_header': 'X-BCI-Token',
            'rate_limit': 60,
            'timeout': 30
        },
        'international': {
            'name': 'International Verification Network',
            'base_url': 'https://api.internationalverification.org/v1',  # Mock URL
            'endpoints': {
                'universities': '/global-universities',
                'verify': '/verify-international-degree',
                'equivalence': '/degree-equivalence',
                'recognition': '/country-recognition'
            },
            'api_key_header': 'Authorization',
            'rate_limit': 30,
            'timeout': 60
        }
    }
    
    # Indian state education board mappings
    STATE_BOARDS = {
        'AP': 'Board of Intermediate Education, Andhra Pradesh',
        'AS': 'Assam Higher Secondary Education Council',
        'BR': 'Bihar School Examination Board',
        'CT': 'Chhattisgarh Board of Secondary Education',
        'DL': 'Central Board of Secondary Education (Delhi)',
        'GA': 'Goa Board of Secondary and Higher Secondary Education',
        'GJ': 'Gujarat Secondary and Higher Secondary Education Board',
        'HR': 'Board of School Education Haryana',
        'HP': 'Himachal Pradesh Board of School Education',
        'JH': 'Jharkhand Academic Council',
        'KA': 'Karnataka Secondary Education Examination Board',
        'KL': 'Kerala Board of Public Examinations',
        'MP': 'Madhya Pradesh Board of Secondary Education',
        'MH': 'Maharashtra State Board of Secondary and Higher Secondary Education',
        'OR': 'Board of Secondary Education, Odisha',
        'PB': 'Punjab School Education Board',
        'RJ': 'Board of Secondary Education Rajasthan',
        'TN': 'Tamil Nadu Board of Secondary Education',
        'TG': 'Telangana Board of Secondary Education',
        'UP': 'Uttar Pradesh Board of High School and Intermediate Education',
        'UT': 'Uttarakhand Board of School Education',
        'WB': 'West Bengal Board of Secondary Education'
    }
    
    def __init__(self):
        """Initialize external integration service"""
        self.session = None
        self.cache = {}
        self.cache_ttl = 3600  # 1 hour cache TTL for external data
        self.rate_limiters = {}
        self.circuit_breakers = {}
        
        # Initialize rate limiters and circuit breakers
        for system_id, config in self.EXTERNAL_SYSTEMS.items():
            self.rate_limiters[system_id] = {
                'requests': [],
                'limit': config['rate_limit']
            }
            self.circuit_breakers[system_id] = {
                'failures': 0,
                'last_failure': None,
                'state': 'closed'  # closed, open, half-open
            }
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=60),
            connector=aiohttp.TCPConnector(limit=100)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def verify_institution_ugc(
        self,
        institution_name: str,
        state_code: str = None,
        institution_type: str = None
    ) -> IntegrationResult:
        """Verify institution with UGC database"""
        try:
            start_time = datetime.now()
            
            # Check cache first
            cache_key = f"ugc_verify_{hashlib.md5(institution_name.encode()).hexdigest()}"
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                return IntegrationResult(
                    success=True,
                    data=cached_result,
                    response_time_ms=5,
                    source='ugc',
                    cached=True
                )
            
            # Check rate limiting
            if not self._check_rate_limit('ugc'):
                return IntegrationResult(
                    success=False,
                    error="Rate limit exceeded for UGC API",
                    source='ugc'
                )
            
            # Check circuit breaker
            if not self._check_circuit_breaker('ugc'):
                return IntegrationResult(
                    success=False,
                    error="UGC service temporarily unavailable",
                    source='ugc'
                )
            
            # Since this is demo mode, simulate UGC API response
            verification_result = await self._simulate_ugc_verification(
                institution_name, state_code, institution_type
            )
            
            response_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            if verification_result['success']:
                # Cache successful results
                self._set_cache(cache_key, verification_result['data'])
                self._record_success('ugc')
                
                return IntegrationResult(
                    success=True,
                    data=verification_result['data'],
                    response_time_ms=response_time,
                    source='ugc'
                )
            else:
                self._record_failure('ugc')
                return IntegrationResult(
                    success=False,
                    error=verification_result.get('error', 'UGC verification failed'),
                    response_time_ms=response_time,
                    source='ugc'
                )
                
        except Exception as e:
            logger.error(f"UGC verification failed: {str(e)}")
            self._record_failure('ugc')
            return IntegrationResult(
                success=False,
                error=str(e),
                source='ugc'
            )
    
    async def verify_institution_aicte(
        self,
        institution_name: str,
        program_type: str = None,
        state_code: str = None
    ) -> IntegrationResult:
        """Verify technical institution with AICTE database"""
        try:
            start_time = datetime.now()
            
            # Check cache
            cache_key = f"aicte_verify_{hashlib.md5(f'{institution_name}_{program_type}'.encode()).hexdigest()}"
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                return IntegrationResult(
                    success=True,
                    data=cached_result,
                    response_time_ms=5,
                    source='aicte',
                    cached=True
                )
            
            # Rate limiting check
            if not self._check_rate_limit('aicte'):
                return IntegrationResult(
                    success=False,
                    error="Rate limit exceeded for AICTE API",
                    source='aicte'
                )
            
            # Circuit breaker check
            if not self._check_circuit_breaker('aicte'):
                return IntegrationResult(
                    success=False,
                    error="AICTE service temporarily unavailable",
                    source='aicte'
                )
            
            # Simulate AICTE API response
            verification_result = await self._simulate_aicte_verification(
                institution_name, program_type, state_code
            )
            
            response_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            if verification_result['success']:
                self._set_cache(cache_key, verification_result['data'])
                self._record_success('aicte')
                
                return IntegrationResult(
                    success=True,
                    data=verification_result['data'],
                    response_time_ms=response_time,
                    source='aicte'
                )
            else:
                self._record_failure('aicte')
                return IntegrationResult(
                    success=False,
                    error=verification_result.get('error', 'AICTE verification failed'),
                    response_time_ms=response_time,
                    source='aicte'
                )
                
        except Exception as e:
            logger.error(f"AICTE verification failed: {str(e)}")
            self._record_failure('aicte')
            return IntegrationResult(
                success=False,
                error=str(e),
                source='aicte'
            )
    
    async def verify_state_board_certificate(
        self,
        certificate_number: str,
        student_name: str,
        state_code: str,
        board_type: str = 'secondary'
    ) -> IntegrationResult:
        """Verify certificate with state education board"""
        try:
            start_time = datetime.now()
            
            # Check cache
            cache_key = f"state_board_{state_code}_{hashlib.md5(f'{certificate_number}_{student_name}'.encode()).hexdigest()}"
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                return IntegrationResult(
                    success=True,
                    data=cached_result,
                    response_time_ms=8,
                    source=f'state_board_{state_code}',
                    cached=True
                )
            
            # Rate limiting check
            if not self._check_rate_limit('state_boards'):
                return IntegrationResult(
                    success=False,
                    error="Rate limit exceeded for State Board API",
                    source=f'state_board_{state_code}'
                )
            
            # Simulate state board verification
            verification_result = await self._simulate_state_board_verification(
                certificate_number, student_name, state_code, board_type
            )
            
            response_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            if verification_result['success']:
                self._set_cache(cache_key, verification_result['data'])
                self._record_success('state_boards')
                
                return IntegrationResult(
                    success=True,
                    data=verification_result['data'],
                    response_time_ms=response_time,
                    source=f'state_board_{state_code}'
                )
            else:
                self._record_failure('state_boards')
                return IntegrationResult(
                    success=False,
                    error=verification_result.get('error', 'State board verification failed'),
                    response_time_ms=response_time,
                    source=f'state_board_{state_code}'
                )
                
        except Exception as e:
            logger.error(f"State board verification failed: {str(e)}")
            self._record_failure('state_boards')
            return IntegrationResult(
                success=False,
                error=str(e),
                source=f'state_board_{state_code}'
            )
    
    async def verify_professional_council(
        self,
        certificate_data: Dict[str, Any],
        council_type: str  # 'medical', 'legal', 'engineering', 'pharmacy', etc.
    ) -> IntegrationResult:
        """Verify professional degree with respective professional council"""
        try:
            start_time = datetime.now()
            
            # Map council type to system
            system_mapping = {
                'medical': 'mci',
                'legal': 'bar_council',
                'engineering': 'aicte',  # Engineering falls under AICTE
                'pharmacy': 'mci',  # Pharmacy councils follow similar structure
                'architecture': 'aicte'
            }
            
            system_id = system_mapping.get(council_type, 'mci')
            
            # Check cache
            cert_hash = hashlib.md5(json.dumps(certificate_data, sort_keys=True).encode()).hexdigest()
            cache_key = f"professional_{council_type}_{cert_hash}"
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                return IntegrationResult(
                    success=True,
                    data=cached_result,
                    response_time_ms=10,
                    source=f'professional_{council_type}',
                    cached=True
                )
            
            # Rate limiting check
            if not self._check_rate_limit(system_id):
                return IntegrationResult(
                    success=False,
                    error=f"Rate limit exceeded for {council_type} council API",
                    source=f'professional_{council_type}'
                )
            
            # Simulate professional council verification
            verification_result = await self._simulate_professional_verification(
                certificate_data, council_type
            )
            
            response_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            if verification_result['success']:
                self._set_cache(cache_key, verification_result['data'])
                self._record_success(system_id)
                
                return IntegrationResult(
                    success=True,
                    data=verification_result['data'],
                    response_time_ms=response_time,
                    source=f'professional_{council_type}'
                )
            else:
                self._record_failure(system_id)
                return IntegrationResult(
                    success=False,
                    error=verification_result.get('error', f'{council_type} council verification failed'),
                    response_time_ms=response_time,
                    source=f'professional_{council_type}'
                )
                
        except Exception as e:
            logger.error(f"Professional council verification failed: {str(e)}")
            return IntegrationResult(
                success=False,
                error=str(e),
                source=f'professional_{council_type}'
            )
    
    async def verify_international_degree(
        self,
        certificate_data: Dict[str, Any],
        country: str,
        institution_name: str
    ) -> IntegrationResult:
        """Verify international degree through global verification networks"""
        try:
            start_time = datetime.now()
            
            # Check cache
            cert_hash = hashlib.md5(f"{institution_name}_{country}_{certificate_data.get('course_name', '')}".encode()).hexdigest()
            cache_key = f"international_{country}_{cert_hash}"
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                return IntegrationResult(
                    success=True,
                    data=cached_result,
                    response_time_ms=15,
                    source='international',
                    cached=True
                )
            
            # Rate limiting check (international has lower limits)
            if not self._check_rate_limit('international'):
                return IntegrationResult(
                    success=False,
                    error="Rate limit exceeded for International API",
                    source='international'
                )
            
            # Simulate international verification
            verification_result = await self._simulate_international_verification(
                certificate_data, country, institution_name
            )
            
            response_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            if verification_result['success']:
                self._set_cache(cache_key, verification_result['data'], ttl=7200)  # 2 hour cache for international
                self._record_success('international')
                
                return IntegrationResult(
                    success=True,
                    data=verification_result['data'],
                    response_time_ms=response_time,
                    source='international'
                )
            else:
                self._record_failure('international')
                return IntegrationResult(
                    success=False,
                    error=verification_result.get('error', 'International verification failed'),
                    response_time_ms=response_time,
                    source='international'
                )
                
        except Exception as e:
            logger.error(f"International verification failed: {str(e)}")
            self._record_failure('international')
            return IntegrationResult(
                success=False,
                error=str(e),
                source='international'
            )
    
    async def get_comprehensive_institution_data(
        self,
        institution_name: str,
        state_code: str = None,
        institution_type: str = None
    ) -> IntegrationResult:
        """Get comprehensive institution data from multiple sources"""
        try:
            start_time = datetime.now()
            
            # Try multiple sources and aggregate results
            verification_tasks = []
            
            # UGC verification
            verification_tasks.append(self.verify_institution_ugc(institution_name, state_code, institution_type))
            
            # AICTE verification (if technical institution)
            if institution_type in ['engineering', 'technical', 'polytechnic', 'management']:
                verification_tasks.append(self.verify_institution_aicte(institution_name, institution_type, state_code))
            
            # Execute all verification tasks concurrently
            results = await asyncio.gather(*verification_tasks, return_exceptions=True)
            
            # Aggregate results
            aggregated_data = {
                'institution_name': institution_name,
                'state_code': state_code,
                'institution_type': institution_type,
                'verification_sources': [],
                'recognition_status': 'unverified',
                'confidence_score': 0.0,
                'last_updated': datetime.now().isoformat()
            }
            
            total_confidence = 0
            verified_sources = 0
            
            for result in results:
                if isinstance(result, IntegrationResult) and result.success:
                    verified_sources += 1
                    source_data = result.data
                    
                    aggregated_data['verification_sources'].append({
                        'source': result.source,
                        'verified': True,
                        'response_time_ms': result.response_time_ms,
                        'cached': result.cached
                    })
                    
                    # Update recognition status based on highest authority
                    if result.source == 'ugc' and source_data.get('recognition_status') == 'recognized':
                        aggregated_data['recognition_status'] = 'recognized'
                        total_confidence += 0.9
                    elif result.source == 'aicte' and source_data.get('accreditation_status') == 'approved':
                        aggregated_data['recognition_status'] = 'approved'
                        total_confidence += 0.8
                    
                    # Merge additional data
                    if 'accreditation_details' in source_data:
                        aggregated_data['accreditation_details'] = source_data['accreditation_details']
                    if 'contact_info' in source_data:
                        aggregated_data['contact_info'] = source_data['contact_info']
                else:
                    # Record failed verification
                    error_msg = result.error if isinstance(result, IntegrationResult) else str(result)
                    aggregated_data['verification_sources'].append({
                        'source': getattr(result, 'source', 'unknown'),
                        'verified': False,
                        'error': error_msg
                    })
            
            # Calculate overall confidence score
            if verified_sources > 0:
                aggregated_data['confidence_score'] = min(total_confidence / verified_sources, 1.0)
            
            # Determine final status
            if verified_sources == 0:
                aggregated_data['recognition_status'] = 'not_found'
            elif aggregated_data['confidence_score'] > 0.7:
                # Keep current status
                pass
            else:
                aggregated_data['recognition_status'] = 'partially_verified'
            
            response_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            return IntegrationResult(
                success=True,
                data=aggregated_data,
                response_time_ms=response_time,
                source='comprehensive'
            )
            
        except Exception as e:
            logger.error(f"Comprehensive institution verification failed: {str(e)}")
            return IntegrationResult(
                success=False,
                error=str(e),
                source='comprehensive'
            )
    
    async def get_system_health_status(self) -> Dict[str, Any]:
        """Get health status of all external integration systems"""
        try:
            health_status = {
                'overall_status': 'healthy',
                'systems': {},
                'last_checked': datetime.now().isoformat(),
                'total_systems': len(self.EXTERNAL_SYSTEMS),
                'healthy_systems': 0,
                'degraded_systems': 0,
                'failed_systems': 0
            }
            
            for system_id, config in self.EXTERNAL_SYSTEMS.items():
                circuit_breaker = self.circuit_breakers.get(system_id, {})
                rate_limiter = self.rate_limiters.get(system_id, {})
                
                # Determine system status
                if circuit_breaker.get('state') == 'open':
                    status = 'failed'
                    health_status['failed_systems'] += 1
                elif circuit_breaker.get('failures', 0) > 2:
                    status = 'degraded'
                    health_status['degraded_systems'] += 1
                else:
                    status = 'healthy'
                    health_status['healthy_systems'] += 1
                
                # Calculate recent request rate
                recent_requests = [
                    req_time for req_time in rate_limiter.get('requests', [])
                    if datetime.now() - req_time < timedelta(minutes=1)
                ]
                
                health_status['systems'][system_id] = {
                    'name': config['name'],
                    'status': status,
                    'circuit_breaker_state': circuit_breaker.get('state', 'closed'),
                    'recent_failures': circuit_breaker.get('failures', 0),
                    'last_failure': circuit_breaker.get('last_failure'),
                    'requests_per_minute': len(recent_requests),
                    'rate_limit': config['rate_limit'],
                    'timeout_seconds': config['timeout']
                }
            
            # Determine overall status
            if health_status['failed_systems'] > health_status['total_systems'] / 2:
                health_status['overall_status'] = 'critical'
            elif health_status['failed_systems'] > 0 or health_status['degraded_systems'] > 2:
                health_status['overall_status'] = 'degraded'
            
            return health_status
            
        except Exception as e:
            logger.error(f"Health status check failed: {str(e)}")
            return {
                'overall_status': 'unknown',
                'error': str(e),
                'last_checked': datetime.now().isoformat()
            }
    
    def get_supported_systems(self) -> Dict[str, Any]:
        """Get list of all supported external systems"""
        systems_info = {}
        
        for system_id, config in self.EXTERNAL_SYSTEMS.items():
            systems_info[system_id] = {
                'name': config['name'],
                'endpoints': list(config['endpoints'].keys()),
                'rate_limit_per_minute': config['rate_limit'],
                'timeout_seconds': config['timeout'],
                'status': self.circuit_breakers.get(system_id, {}).get('state', 'unknown')
            }
        
        return {
            'systems': systems_info,
            'total_systems': len(systems_info),
            'state_boards': self.STATE_BOARDS
        }
    
    # Helper methods for simulation (in production, these would be real API calls)
    
    async def _simulate_ugc_verification(self, institution_name: str, state_code: str, institution_type: str) -> Dict[str, Any]:
        """Simulate UGC API response"""
        await asyncio.sleep(0.5)  # Simulate network delay
        
        # Simulate verification logic based on institution name patterns
        recognized_patterns = ['university', 'college', 'institute', 'school of']
        is_recognized = any(pattern in institution_name.lower() for pattern in recognized_patterns)
        
        # Add some randomness for demo
        import random
        recognition_probability = 0.85 if is_recognized else 0.3
        is_verified = random.random() < recognition_probability
        
        if is_verified:
            return {
                'success': True,
                'data': {
                    'institution_name': institution_name,
                    'ugc_code': f"UGC/{state_code or 'XX'}/{random.randint(1000, 9999)}",
                    'recognition_status': 'recognized',
                    'recognition_date': '2020-01-15',
                    'institution_type': institution_type or 'university',
                    'state_code': state_code,
                    'accreditation_details': {
                        'grade': random.choice(['A++', 'A+', 'A', 'B+']),
                        'naac_score': round(random.uniform(3.0, 4.0), 2),
                        'valid_until': '2025-12-31'
                    },
                    'contact_info': {
                        'address': f"Sample Address, {state_code}",
                        'website': f"www.{institution_name.replace(' ', '').lower()}.edu.in",
                        'phone': f"+91-{random.randint(1000000000, 9999999999)}"
                    },
                    'last_verified': datetime.now().isoformat()
                }
            }
        else:
            return {
                'success': False,
                'error': 'Institution not found in UGC database'
            }
    
    async def _simulate_aicte_verification(self, institution_name: str, program_type: str, state_code: str) -> Dict[str, Any]:
        """Simulate AICTE API response"""
        await asyncio.sleep(0.7)  # Simulate network delay
        
        # Simulate technical institution verification
        technical_patterns = ['engineering', 'technical', 'technology', 'polytechnic', 'management']
        is_technical = any(pattern in institution_name.lower() for pattern in technical_patterns) or \
                      (program_type and any(pattern in program_type.lower() for pattern in technical_patterns))
        
        import random
        approval_probability = 0.90 if is_technical else 0.15
        is_approved = random.random() < approval_probability
        
        if is_approved:
            return {
                'success': True,
                'data': {
                    'institution_name': institution_name,
                    'aicte_code': f"AICTE/{state_code or 'XX'}/{random.randint(1000, 9999)}",
                    'accreditation_status': 'approved',
                    'approval_date': '2019-07-01',
                    'program_type': program_type or 'engineering',
                    'approved_intake': random.randint(60, 240),
                    'state_code': state_code,
                    'accreditation_details': {
                        'nba_accredited': random.choice([True, False]),
                        'valid_until': '2024-06-30',
                        'approved_programs': [
                            'Computer Science and Engineering',
                            'Mechanical Engineering',
                            'Electrical Engineering'
                        ]
                    },
                    'last_verified': datetime.now().isoformat()
                }
            }
        else:
            return {
                'success': False,
                'error': 'Institution not found in AICTE database or not approved for technical programs'
            }
    
    async def _simulate_state_board_verification(self, cert_number: str, student_name: str, state_code: str, board_type: str) -> Dict[str, Any]:
        """Simulate state board API response"""
        await asyncio.sleep(0.4)
        
        # Simulate verification based on certificate number format
        import random
        valid_format = bool(re.match(r'^[A-Z]{2,3}\d{6,8}$', cert_number))
        is_verified = valid_format and random.random() < 0.80
        
        if is_verified:
            return {
                'success': True,
                'data': {
                    'certificate_number': cert_number,
                    'student_name': student_name,
                    'board_name': self.STATE_BOARDS.get(state_code, f'State Board of {state_code}'),
                    'state_code': state_code,
                    'examination_type': board_type,
                    'passing_year': random.randint(2015, 2023),
                    'result_status': 'passed',
                    'percentage': round(random.uniform(60.0, 95.0), 2),
                    'subjects': [
                        {'subject': 'Mathematics', 'marks': random.randint(60, 98)},
                        {'subject': 'Physics', 'marks': random.randint(60, 98)},
                        {'subject': 'Chemistry', 'marks': random.randint(60, 98)},
                        {'subject': 'English', 'marks': random.randint(60, 98)}
                    ],
                    'verified_date': datetime.now().isoformat()
                }
            }
        else:
            return {
                'success': False,
                'error': 'Certificate not found in state board database'
            }
    
    async def _simulate_professional_verification(self, certificate_data: Dict[str, Any], council_type: str) -> Dict[str, Any]:
        """Simulate professional council verification"""
        await asyncio.sleep(0.8)
        
        import random
        is_verified = random.random() < 0.75
        
        council_names = {
            'medical': 'National Medical Commission',
            'legal': 'Bar Council of India',
            'engineering': 'Institution of Engineers (India)',
            'pharmacy': 'Pharmacy Council of India',
            'architecture': 'Council of Architecture'
        }
        
        if is_verified:
            return {
                'success': True,
                'data': {
                    'student_name': certificate_data.get('student_name'),
                    'course_name': certificate_data.get('course_name'),
                    'council_name': council_names.get(council_type, f'{council_type.title()} Council'),
                    'council_type': council_type,
                    'registration_number': f"{council_type.upper()[:3]}/{random.randint(10000, 99999)}/{random.randint(2015, 2023)}",
                    'verification_status': 'verified',
                    'degree_recognition': 'recognized',
                    'institution_recognized': True,
                    'registration_date': f"20{random.randint(15, 23)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}",
                    'validity': {
                        'valid': True,
                        'expires': f"20{random.randint(25, 30)}-12-31"
                    },
                    'last_verified': datetime.now().isoformat()
                }
            }
        else:
            return {
                'success': False,
                'error': f'Degree not recognized by {council_names.get(council_type, "professional council")}'
            }
    
    async def _simulate_international_verification(self, certificate_data: Dict[str, Any], country: str, institution_name: str) -> Dict[str, Any]:
        """Simulate international degree verification"""
        await asyncio.sleep(1.2)  # Longer delay for international
        
        import random
        
        # Higher verification rate for well-known countries
        high_trust_countries = ['USA', 'UK', 'Canada', 'Australia', 'Germany', 'France', 'Singapore']
        verification_rate = 0.85 if country in high_trust_countries else 0.60
        is_verified = random.random() < verification_rate
        
        if is_verified:
            return {
                'success': True,
                'data': {
                    'student_name': certificate_data.get('student_name'),
                    'course_name': certificate_data.get('course_name'),
                    'institution_name': institution_name,
                    'country': country,
                    'verification_status': 'verified',
                    'institution_recognition': 'recognized',
                    'degree_equivalence': {
                        'indian_equivalent': 'Bachelor of Technology' if 'bachelor' in certificate_data.get('course_name', '').lower() else 'Master of Technology',
                        'equivalence_level': random.choice(['exact', 'substantial', 'partial']),
                        'credit_hours': random.randint(120, 180)
                    },
                    'accreditation_details': {
                        'accredited': True,
                        'accrediting_body': f"{country} National Accreditation Authority",
                        'accreditation_level': random.choice(['regional', 'national', 'international'])
                    },
                    'verification_source': 'International Education Verification Network',
                    'last_verified': datetime.now().isoformat()
                }
            }
        else:
            return {
                'success': False,
                'error': 'Unable to verify international degree - institution not recognized or insufficient documentation'
            }
    
    # Cache and rate limiting helper methods
    
    def _get_from_cache(self, key: str) -> Optional[Dict[str, Any]]:
        """Get data from cache if valid"""
        if key in self.cache:
            cached_data, timestamp = self.cache[key]
            if (datetime.now() - timestamp).total_seconds() < self.cache_ttl:
                return cached_data
        return None
    
    def _set_cache(self, key: str, data: Dict[str, Any], ttl: int = None):
        """Set data in cache"""
        self.cache[key] = (data, datetime.now())
        
        # Clean old cache entries
        if len(self.cache) > 1000:
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k][1])
            del self.cache[oldest_key]
    
    def _check_rate_limit(self, system_id: str) -> bool:
        """Check if we're within rate limits for the system"""
        if system_id not in self.rate_limiters:
            return True
        
        rate_limiter = self.rate_limiters[system_id]
        now = datetime.now()
        
        # Remove old requests (older than 1 minute)
        rate_limiter['requests'] = [
            req_time for req_time in rate_limiter['requests']
            if now - req_time < timedelta(minutes=1)
        ]
        
        # Check if we're under the limit
        if len(rate_limiter['requests']) < rate_limiter['limit']:
            rate_limiter['requests'].append(now)
            return True
        
        return False
    
    def _check_circuit_breaker(self, system_id: str) -> bool:
        """Check circuit breaker status"""
        if system_id not in self.circuit_breakers:
            return True
        
        circuit_breaker = self.circuit_breakers[system_id]
        
        # If circuit is open, check if we should try again
        if circuit_breaker['state'] == 'open':
            if circuit_breaker['last_failure']:
                # Try again after 5 minutes
                if datetime.now() - circuit_breaker['last_failure'] > timedelta(minutes=5):
                    circuit_breaker['state'] = 'half-open'
                    return True
            return False
        
        return True
    
    def _record_success(self, system_id: str):
        """Record successful API call"""
        if system_id in self.circuit_breakers:
            self.circuit_breakers[system_id]['failures'] = 0
            self.circuit_breakers[system_id]['state'] = 'closed'
    
    def _record_failure(self, system_id: str):
        """Record failed API call"""
        if system_id not in self.circuit_breakers:
            return
        
        circuit_breaker = self.circuit_breakers[system_id]
        circuit_breaker['failures'] += 1
        circuit_breaker['last_failure'] = datetime.now()
        
        # Open circuit breaker after 3 failures
        if circuit_breaker['failures'] >= 3:
            circuit_breaker['state'] = 'open'

# Global integration service instance
integration_service = ExternalIntegrationService()
