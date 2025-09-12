"""
Demo Certificates and Test Data Generator
Smart India Hackathon 2025 - Team GenuineGurus

Generates realistic test certificates and fraud scenarios for presentation
"""

import random
import uuid
from datetime import datetime, timedelta, date
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
import json
from pathlib import Path

@dataclass
class DemoCertificate:
    """Demo certificate data structure"""
    id: str
    certificate_number: str
    student_name: str
    course: str
    institution: str
    institution_code: str
    graduation_date: str
    issue_date: str
    grade: str
    cgpa: Optional[float]
    is_authentic: bool
    fraud_indicators: List[str]
    verification_confidence: float
    blockchain_hash: Optional[str]
    state: str
    university_type: str  # Central/State/Private/Deemed
    recognition_status: str  # UGC/AICTE recognized
    created_for_demo: bool = True

@dataclass
class FraudScenario:
    """Fraud scenario for demonstration"""
    scenario_id: str
    scenario_name: str
    description: str
    certificate_id: str
    fraud_type: str
    difficulty_level: str  # Easy/Medium/Hard
    fraud_indicators: List[str]
    detection_confidence: float
    explanation: str
    ai_analysis: Dict[str, Any]

class DemoDataGenerator:
    """Generate realistic demo data for SIH presentation"""
    
    def __init__(self):
        self.indian_states = {
            'MH': 'Maharashtra', 'KA': 'Karnataka', 'DL': 'Delhi', 'TN': 'Tamil Nadu',
            'UP': 'Uttar Pradesh', 'GJ': 'Gujarat', 'RJ': 'Rajasthan', 'WB': 'West Bengal',
            'AP': 'Andhra Pradesh', 'TG': 'Telangana', 'PB': 'Punjab', 'HR': 'Haryana',
            'JH': 'Jharkhand', 'OR': 'Odisha', 'AS': 'Assam', 'KL': 'Kerala',
            'MP': 'Madhya Pradesh', 'CG': 'Chhattisgarh', 'BR': 'Bihar', 'JK': 'Jammu & Kashmir'
        }
        
        self.institutions = self._load_realistic_institutions()
        self.courses = self._load_realistic_courses()
        self.indian_names = self._load_indian_names()
        
    def _load_realistic_institutions(self) -> List[Dict[str, Any]]:
        """Load realistic Indian educational institutions"""
        return [
            # IITs
            {
                'name': 'Indian Institute of Technology Bombay',
                'short_name': 'IIT Bombay',
                'code': 'IITB',
                'state': 'MH',
                'type': 'Central',
                'recognition': 'UGC + AICTE',
                'established': 1958,
                'is_prestigious': True,
                'fraud_risk': 'Low'
            },
            {
                'name': 'Indian Institute of Technology Delhi',
                'short_name': 'IIT Delhi',
                'code': 'IITD',
                'state': 'DL',
                'type': 'Central',
                'recognition': 'UGC + AICTE',
                'established': 1961,
                'is_prestigious': True,
                'fraud_risk': 'Low'
            },
            {
                'name': 'Indian Institute of Technology Bangalore',
                'short_name': 'IIT Bangalore',
                'code': 'IITB',
                'state': 'KA',
                'type': 'Central',
                'recognition': 'UGC + AICTE',
                'established': 2008,
                'is_prestigious': True,
                'fraud_risk': 'Low'
            },
            
            # NITs
            {
                'name': 'National Institute of Technology Trichy',
                'short_name': 'NIT Trichy',
                'code': 'NITT',
                'state': 'TN',
                'type': 'Central',
                'recognition': 'UGC + AICTE',
                'established': 1964,
                'is_prestigious': True,
                'fraud_risk': 'Low'
            },
            {
                'name': 'National Institute of Technology Warangal',
                'short_name': 'NIT Warangal',
                'code': 'NITW',
                'state': 'TG',
                'type': 'Central',
                'recognition': 'UGC + AICTE',
                'established': 1959,
                'is_prestigious': True,
                'fraud_risk': 'Low'
            },
            
            # State Universities
            {
                'name': 'University of Mumbai',
                'short_name': 'Mumbai University',
                'code': 'MU',
                'state': 'MH',
                'type': 'State',
                'recognition': 'UGC',
                'established': 1857,
                'is_prestigious': True,
                'fraud_risk': 'Medium'
            },
            {
                'name': 'Jawaharlal Nehru University',
                'short_name': 'JNU',
                'code': 'JNU',
                'state': 'DL',
                'type': 'Central',
                'recognition': 'UGC',
                'established': 1969,
                'is_prestigious': True,
                'fraud_risk': 'Low'
            },
            {
                'name': 'Ranchi University',
                'short_name': 'Ranchi University',
                'code': 'RU',
                'state': 'JH',
                'type': 'State',
                'recognition': 'UGC',
                'established': 1960,
                'is_prestigious': False,
                'fraud_risk': 'Medium'
            },
            
            # Private Universities
            {
                'name': 'Manipal Academy of Higher Education',
                'short_name': 'Manipal University',
                'code': 'MAHE',
                'state': 'KA',
                'type': 'Private',
                'recognition': 'UGC',
                'established': 1953,
                'is_prestigious': True,
                'fraud_risk': 'Medium'
            },
            {
                'name': 'VIT University',
                'short_name': 'VIT',
                'code': 'VIT',
                'state': 'TN',
                'type': 'Private',
                'recognition': 'UGC',
                'established': 1984,
                'is_prestigious': True,
                'fraud_risk': 'Medium'
            },
            
            # Fake/Fraudulent Institutions for Demo
            {
                'name': 'International University of Excellence',
                'short_name': 'IUE',
                'code': 'IUE',
                'state': 'Unknown',
                'type': 'Fake',
                'recognition': 'None',
                'established': 2023,
                'is_prestigious': False,
                'fraud_risk': 'Critical',
                'is_fraudulent': True,
                'fraud_indicators': [
                    'Not registered with UGC',
                    'No valid AICTE approval',
                    'Suspicious website domain',
                    'No physical address verification'
                ]
            },
            {
                'name': 'Global Institute of Technology',
                'short_name': 'GIT',
                'code': 'GIT',
                'state': 'Unknown',
                'type': 'Fake',
                'recognition': 'Forged',
                'established': 2022,
                'is_prestigious': False,
                'fraud_risk': 'Critical',
                'is_fraudulent': True,
                'fraud_indicators': [
                    'Fake UGC recognition certificate',
                    'Non-existent accreditation',
                    'Similar name to legitimate institution'
                ]
            }
        ]
    
    def _load_realistic_courses(self) -> List[Dict[str, str]]:
        """Load realistic Indian course names"""
        return [
            # Engineering
            {'name': 'Bachelor of Technology', 'short': 'B.Tech', 'field': 'Engineering', 'duration': 4},
            {'name': 'Bachelor of Engineering', 'short': 'B.E.', 'field': 'Engineering', 'duration': 4},
            {'name': 'Master of Technology', 'short': 'M.Tech', 'field': 'Engineering', 'duration': 2},
            {'name': 'Master of Engineering', 'short': 'M.E.', 'field': 'Engineering', 'duration': 2},
            
            # Computer Science
            {'name': 'Bachelor of Computer Applications', 'short': 'BCA', 'field': 'Computer Science', 'duration': 3},
            {'name': 'Master of Computer Applications', 'short': 'MCA', 'field': 'Computer Science', 'duration': 3},
            {'name': 'Bachelor of Science in Computer Science', 'short': 'B.Sc CS', 'field': 'Computer Science', 'duration': 3},
            
            # Management
            {'name': 'Master of Business Administration', 'short': 'MBA', 'field': 'Management', 'duration': 2},
            {'name': 'Bachelor of Business Administration', 'short': 'BBA', 'field': 'Management', 'duration': 3},
            
            # Commerce
            {'name': 'Bachelor of Commerce', 'short': 'B.Com', 'field': 'Commerce', 'duration': 3},
            {'name': 'Master of Commerce', 'short': 'M.Com', 'field': 'Commerce', 'duration': 2},
            
            # Arts & Sciences
            {'name': 'Bachelor of Arts', 'short': 'B.A.', 'field': 'Arts', 'duration': 3},
            {'name': 'Master of Arts', 'short': 'M.A.', 'field': 'Arts', 'duration': 2},
            {'name': 'Bachelor of Science', 'short': 'B.Sc', 'field': 'Science', 'duration': 3},
            {'name': 'Master of Science', 'short': 'M.Sc', 'field': 'Science', 'duration': 2},
            
            # Medical
            {'name': 'Bachelor of Medicine and Bachelor of Surgery', 'short': 'MBBS', 'field': 'Medical', 'duration': 5},
            {'name': 'Master of Surgery', 'short': 'MS', 'field': 'Medical', 'duration': 3},
            
            # Others
            {'name': 'Bachelor of Laws', 'short': 'LLB', 'field': 'Law', 'duration': 3},
            {'name': 'Master of Laws', 'short': 'LLM', 'field': 'Law', 'duration': 2},
        ]
    
    def _load_indian_names(self) -> Dict[str, List[str]]:
        """Load realistic Indian names"""
        return {
            'first_names_male': [
                'Aarav', 'Arjun', 'Aditya', 'Akash', 'Amit', 'Ankit', 'Aryan', 'Ashish',
                'Devesh', 'Dhruv', 'Harsh', 'Karan', 'Kunal', 'Manish', 'Nikhil', 'Prateek',
                'Rahul', 'Raj', 'Ravi', 'Rohan', 'Sagar', 'Sanjay', 'Shubham', 'Suresh',
                'Tarun', 'Varun', 'Vikash', 'Vikas', 'Vinay', 'Vishal'
            ],
            'first_names_female': [
                'Aadhya', 'Ananya', 'Anjali', 'Arpita', 'Deepika', 'Divya', 'Kavya', 'Kriti',
                'Megha', 'Neha', 'Nisha', 'Pooja', 'Priya', 'Riya', 'Sakshi', 'Shreya',
                'Sneha', 'Sonali', 'Swati', 'Tanvi', 'Tanya', 'Varsha', 'Vidya', 'Priyanka'
            ],
            'last_names': [
                'Agarwal', 'Bansal', 'Chandra', 'Dhawan', 'Gupta', 'Jain', 'Kumar', 'Malhotra',
                'Patel', 'Sharma', 'Singh', 'Verma', 'Yadav', 'Chopra', 'Mehta', 'Shah',
                'Reddy', 'Nair', 'Iyer', 'Krishnan', 'Pillai', 'Das', 'Sen', 'Ghosh',
                'Khan', 'Ahmed', 'Ali', 'Ansari', 'Siddiqui'
            ]
        }
    
    def generate_certificate_number(self, institution_code: str, year: int, course_type: str = 'UG') -> str:
        """Generate realistic certificate number"""
        sequence = random.randint(1000, 9999)
        return f"{institution_code}/{course_type}/{year}/{sequence}"
    
    def generate_student_name(self) -> str:
        """Generate realistic Indian student name"""
        is_male = random.choice([True, False])
        
        if is_male:
            first_name = random.choice(self.indian_names['first_names_male'])
        else:
            first_name = random.choice(self.indian_names['first_names_female'])
        
        last_name = random.choice(self.indian_names['last_names'])
        
        return f"{first_name} {last_name}"
    
    def generate_authentic_certificate(self, institution: Dict[str, Any] = None) -> DemoCertificate:
        """Generate authentic certificate"""
        if not institution:
            # Select non-fraudulent institution
            valid_institutions = [inst for inst in self.institutions if not inst.get('is_fraudulent', False)]
            institution = random.choice(valid_institutions)
        
        course = random.choice(self.courses)
        student_name = self.generate_student_name()
        
        # Generate dates
        graduation_year = random.choice([2022, 2023, 2024])
        graduation_date = date(graduation_year, random.choice([5, 6, 7]), random.randint(1, 28))
        issue_date = graduation_date + timedelta(days=random.randint(30, 120))
        
        # Generate grades
        grades = ['First Class with Distinction', 'First Class', 'Second Class', 'Pass']
        grade = random.choice(grades)
        
        if course['field'] == 'Engineering':
            cgpa = round(random.uniform(6.5, 9.8), 2)
        else:
            cgpa = round(random.uniform(6.0, 9.5), 2)
        
        cert_id = str(uuid.uuid4())
        
        return DemoCertificate(
            id=cert_id,
            certificate_number=self.generate_certificate_number(
                institution['code'], 
                graduation_year,
                'UG' if course['duration'] <= 4 else 'PG'
            ),
            student_name=student_name,
            course=course['name'],
            institution=institution['name'],
            institution_code=institution['code'],
            graduation_date=graduation_date.isoformat(),
            issue_date=issue_date.isoformat(),
            grade=grade,
            cgpa=cgpa,
            is_authentic=True,
            fraud_indicators=[],
            verification_confidence=random.uniform(0.95, 0.99),
            blockchain_hash=f"0x{uuid.uuid4().hex[:40]}",
            state=institution['state'],
            university_type=institution['type'],
            recognition_status=institution['recognition']
        )
    
    def generate_fraudulent_certificate(self, fraud_type: str = None) -> DemoCertificate:
        """Generate fraudulent certificate with specific fraud type"""
        if not fraud_type:
            fraud_type = random.choice([
                'fake_institution', 'forged_signature', 'altered_grades', 
                'duplicate_certificate', 'invalid_dates', 'fake_seal'
            ])
        
        # Base certificate (start with authentic-looking data)
        if fraud_type == 'fake_institution':
            # Use fraudulent institution
            fraudulent_institutions = [inst for inst in self.institutions if inst.get('is_fraudulent', False)]
            institution = random.choice(fraudulent_institutions)
        else:
            # Use real institution but with fraudulent certificate
            valid_institutions = [inst for inst in self.institutions if not inst.get('is_fraudulent', False)]
            institution = random.choice(valid_institutions)
        
        course = random.choice(self.courses)
        student_name = self.generate_student_name()
        
        # Generate suspicious elements based on fraud type
        fraud_indicators = []
        confidence = 0.85
        
        if fraud_type == 'fake_institution':
            fraud_indicators.extend([
                'Institution not found in UGC database',
                'Invalid institution registration number',
                'Suspicious institution website domain'
            ])
            confidence = 0.12  # Very low confidence for fake institutions
        
        elif fraud_type == 'altered_grades':
            fraud_indicators.extend([
                'Grade field shows signs of modification',
                'Font inconsistency in grade section',
                'Digital signature mismatch for grade data'
            ])
            confidence = random.uniform(0.25, 0.45)
        
        elif fraud_type == 'forged_signature':
            fraud_indicators.extend([
                'Digital signature verification failed',
                'Signature metadata inconsistent',
                'Invalid signature certificate chain'
            ])
            confidence = random.uniform(0.15, 0.35)
        
        elif fraud_type == 'duplicate_certificate':
            fraud_indicators.extend([
                'Certificate number already exists',
                'Duplicate student record found',
                'Multiple certificates with same details'
            ])
            confidence = random.uniform(0.05, 0.25)
        
        elif fraud_type == 'invalid_dates':
            fraud_indicators.extend([
                'Graduation date is in the future',
                'Course duration shorter than minimum required',
                'Issue date before graduation date'
            ])
            confidence = random.uniform(0.20, 0.40)
        
        elif fraud_type == 'fake_seal':
            fraud_indicators.extend([
                'Institution seal does not match official seal',
                'Security watermark missing or invalid',
                'Seal image quality inconsistent'
            ])
            confidence = random.uniform(0.30, 0.50)
        
        # Generate problematic dates for some fraud types
        if fraud_type == 'invalid_dates':
            graduation_year = 2025  # Future date
            graduation_date = date(graduation_year, random.choice([5, 6, 7]), random.randint(1, 28))
            issue_date = graduation_date - timedelta(days=random.randint(10, 50))  # Issue before graduation
        else:
            graduation_year = random.choice([2022, 2023, 2024])
            graduation_date = date(graduation_year, random.choice([5, 6, 7]), random.randint(1, 28))
            issue_date = graduation_date + timedelta(days=random.randint(30, 120))
        
        # Suspicious grades for altered_grades fraud type
        if fraud_type == 'altered_grades':
            grade = 'First Class with Distinction'  # Suspiciously high
            cgpa = 10.0  # Perfect score is suspicious
        else:
            grades = ['First Class with Distinction', 'First Class', 'Second Class']
            grade = random.choice(grades)
            cgpa = round(random.uniform(7.0, 9.5), 2)
        
        cert_id = str(uuid.uuid4())
        
        return DemoCertificate(
            id=cert_id,
            certificate_number=self.generate_certificate_number(
                institution['code'], 
                graduation_year,
                'UG' if course['duration'] <= 4 else 'PG'
            ),
            student_name=student_name,
            course=course['name'],
            institution=institution['name'],
            institution_code=institution['code'],
            graduation_date=graduation_date.isoformat(),
            issue_date=issue_date.isoformat(),
            grade=grade,
            cgpa=cgpa,
            is_authentic=False,
            fraud_indicators=fraud_indicators,
            verification_confidence=confidence,
            blockchain_hash=None,  # No blockchain record for fraudulent certificates
            state=institution['state'],
            university_type=institution['type'],
            recognition_status=institution['recognition']
        )
    
    def generate_fraud_scenarios(self) -> List[FraudScenario]:
        """Generate comprehensive fraud scenarios for SIH demo"""
        scenarios = []
        
        # Scenario 1: Fake Institution
        fake_cert = self.generate_fraudulent_certificate('fake_institution')
        scenarios.append(FraudScenario(
            scenario_id="FS001",
            scenario_name="Fake Institution Certificate",
            description="Certificate from non-existent or unrecognized institution",
            certificate_id=fake_cert.id,
            fraud_type="fake_institution",
            difficulty_level="Easy",
            fraud_indicators=fake_cert.fraud_indicators,
            detection_confidence=0.98,
            explanation="Our AI immediately flags this certificate because the issuing institution is not found in the UGC database and has no valid recognition.",
            ai_analysis={
                "institution_verification": {
                    "ugc_registered": False,
                    "aicte_approved": False,
                    "website_verification": "Domain suspicious",
                    "confidence": 0.02
                },
                "document_analysis": {
                    "format_valid": False,
                    "security_features": "Missing",
                    "confidence": 0.15
                }
            }
        ))
        
        # Scenario 2: Grade Tampering
        altered_cert = self.generate_fraudulent_certificate('altered_grades')
        scenarios.append(FraudScenario(
            scenario_id="FS002",
            scenario_name="Grade Tampering Detection",
            description="Certificate with digitally altered grades and CGPA",
            certificate_id=altered_cert.id,
            fraud_type="altered_grades",
            difficulty_level="Medium",
            fraud_indicators=altered_cert.fraud_indicators,
            detection_confidence=0.89,
            explanation="Computer vision analysis detected font inconsistencies and digital modification artifacts in the grade section.",
            ai_analysis={
                "visual_analysis": {
                    "font_consistency": False,
                    "modification_artifacts": True,
                    "grade_field_suspicious": True,
                    "confidence": 0.91
                },
                "statistical_analysis": {
                    "grade_probability": 0.12,
                    "cgpa_distribution": "Outlier",
                    "confidence": 0.87
                }
            }
        ))
        
        # Scenario 3: Sophisticated Forgery
        forged_cert = self.generate_fraudulent_certificate('forged_signature')
        scenarios.append(FraudScenario(
            scenario_id="FS003",
            scenario_name="Advanced Digital Forgery",
            description="Sophisticated certificate with forged digital signatures",
            certificate_id=forged_cert.id,
            fraud_type="forged_signature",
            difficulty_level="Hard",
            fraud_indicators=forged_cert.fraud_indicators,
            detection_confidence=0.76,
            explanation="Advanced cryptographic analysis revealed signature certificate chain inconsistencies and timestamp anomalies.",
            ai_analysis={
                "signature_verification": {
                    "digital_signature_valid": False,
                    "certificate_chain": "Broken",
                    "timestamp_consistent": False,
                    "confidence": 0.82
                },
                "metadata_analysis": {
                    "creation_date": "Suspicious",
                    "modification_history": "Altered",
                    "confidence": 0.71
                }
            }
        ))
        
        # Scenario 4: Cross-State Duplicate
        duplicate_cert = self.generate_fraudulent_certificate('duplicate_certificate')
        scenarios.append(FraudScenario(
            scenario_id="FS004",
            scenario_name="Cross-State Duplicate Detection",
            description="Same certificate used in multiple states",
            certificate_id=duplicate_cert.id,
            fraud_type="duplicate_certificate",
            difficulty_level="Medium",
            fraud_indicators=duplicate_cert.fraud_indicators,
            detection_confidence=0.94,
            explanation="Our cross-state verification network detected this exact certificate being used for employment in 3 different states.",
            ai_analysis={
                "duplicate_detection": {
                    "exact_matches": 3,
                    "states_involved": ["MH", "KA", "DL"],
                    "usage_pattern": "Suspicious",
                    "confidence": 0.96
                },
                "network_analysis": {
                    "verification_attempts": 15,
                    "success_rate": "Inconsistent",
                    "confidence": 0.92
                }
            }
        ))
        
        return scenarios
    
    def generate_demo_dataset(self, num_authentic: int = 50, num_fraudulent: int = 20) -> Dict[str, Any]:
        """Generate complete demo dataset for SIH presentation"""
        
        # Generate authentic certificates
        authentic_certificates = []
        for _ in range(num_authentic):
            cert = self.generate_authentic_certificate()
            authentic_certificates.append(asdict(cert))
        
        # Generate fraudulent certificates with various fraud types
        fraud_types = ['fake_institution', 'forged_signature', 'altered_grades', 
                      'duplicate_certificate', 'invalid_dates', 'fake_seal']
        
        fraudulent_certificates = []
        for _ in range(num_fraudulent):
            fraud_type = random.choice(fraud_types)
            cert = self.generate_fraudulent_certificate(fraud_type)
            fraudulent_certificates.append(asdict(cert))
        
        # Generate fraud scenarios
        fraud_scenarios = self.generate_fraud_scenarios()
        
        # Generate statistics
        statistics = {
            'total_certificates': num_authentic + num_fraudulent,
            'authentic_certificates': num_authentic,
            'fraudulent_certificates': num_fraudulent,
            'fraud_rate': round((num_fraudulent / (num_authentic + num_fraudulent)) * 100, 2),
            'institutions_covered': len(set(cert['institution'] for cert in authentic_certificates + fraudulent_certificates)),
            'states_covered': len(set(cert['state'] for cert in authentic_certificates + fraudulent_certificates)),
            'fraud_types': {
                fraud_type: len([cert for cert in fraudulent_certificates 
                               if fraud_type in str(cert['fraud_indicators'])])
                for fraud_type in fraud_types
            }
        }
        
        return {
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'generator_version': '1.0.0',
                'purpose': 'SIH 2025 Demo - Team GenuineGurus',
                'total_records': num_authentic + num_fraudulent
            },
            'statistics': statistics,
            'authentic_certificates': authentic_certificates,
            'fraudulent_certificates': fraudulent_certificates,
            'fraud_scenarios': [asdict(scenario) for scenario in fraud_scenarios],
            'institutions': self.institutions,
            'supported_states': list(self.indian_states.values())
        }
    
    def save_demo_dataset(self, dataset: Dict[str, Any], filename: str = 'sih_demo_dataset.json'):
        """Save demo dataset to JSON file"""
        output_path = Path('app/test_data') / filename
        output_path.parent.mkdir(exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(dataset, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"Demo dataset saved to {output_path}")
        
        if 'statistics' in dataset:
            print(f"Total certificates: {dataset['statistics']['total_certificates']}")
            print(f"Fraud rate: {dataset['statistics']['fraud_rate']}%")
            print(f"Institutions covered: {dataset['statistics']['institutions_covered']}")
            print(f"States covered: {dataset['statistics']['states_covered']}")
        elif 'metadata' in dataset and 'total_certificates' in dataset['metadata']:
            print(f"Total certificates: {dataset['metadata']['total_certificates']}")

# SIH Demo quick access functions
def generate_judge_test_certificates() -> List[DemoCertificate]:
    """Generate certificates specifically for judge testing"""
    generator = DemoDataGenerator()
    
    certificates = []
    
    # 1. Perfect authentic certificate from IIT
    iit_bombay = next(inst for inst in generator.institutions if inst['code'] == 'IITB')
    authentic_iit = generator.generate_authentic_certificate(iit_bombay)
    certificates.append(authentic_iit)
    
    # 2. Obvious fake institution
    fake_cert = generator.generate_fraudulent_certificate('fake_institution')
    certificates.append(fake_cert)
    
    # 3. Subtle grade tampering
    tampered_cert = generator.generate_fraudulent_certificate('altered_grades')
    certificates.append(tampered_cert)
    
    # 4. Sophisticated forgery
    forged_cert = generator.generate_fraudulent_certificate('forged_signature')
    certificates.append(forged_cert)
    
    return certificates

def get_demo_certificate_by_scenario(scenario: str) -> Optional[DemoCertificate]:
    """Get specific certificate for demo scenario"""
    generator = DemoDataGenerator()
    
    scenario_map = {
        'authentic_certificate': lambda: generator.generate_authentic_certificate(),
        'fake_certificate': lambda: generator.generate_fraudulent_certificate('fake_institution'),
        'tampered_grades': lambda: generator.generate_fraudulent_certificate('altered_grades'),
        'forged_signature': lambda: generator.generate_fraudulent_certificate('forged_signature'),
        'duplicate_certificate': lambda: generator.generate_fraudulent_certificate('duplicate_certificate'),
        'invalid_dates': lambda: generator.generate_fraudulent_certificate('invalid_dates')
    }
    
    if scenario in scenario_map:
        return scenario_map[scenario]()
    
    return None

# Generate and save demo dataset when run directly
if __name__ == "__main__":
    print("🎯 Generating SIH 2025 Demo Dataset - Team GenuineGurus")
    print("=" * 60)
    
    generator = DemoDataGenerator()
    
    # Generate comprehensive dataset
    dataset = generator.generate_demo_dataset(num_authentic=100, num_fraudulent=30)
    
    # Save to file
    generator.save_demo_dataset(dataset)
    
    # Generate judge test certificates
    print("\n📋 Generating Judge Test Certificates...")
    judge_certificates = generate_judge_test_certificates()
    
    judge_dataset = {
        'metadata': {
            'purpose': 'SIH Judge Testing',
            'generated_at': datetime.now().isoformat(),
            'total_certificates': len(judge_certificates)
        },
        'certificates': [asdict(cert) for cert in judge_certificates]
    }
    
    generator.save_demo_dataset(judge_dataset, 'judge_test_certificates.json')
    
    print("\n🎉 Demo dataset generation complete!")
    print("📁 Files saved in app/test_data/")
    print("🎪 Ready for SIH 2025 presentation!")
