"""
Validation utilities for data validation, sanitization, and format checking
"""

import re
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, date
from email_validator import validate_email, EmailNotValidError
import logging

logger = logging.getLogger(__name__)


def validate_email_format(email: str) -> Dict[str, Any]:
    """Validate email format and return validation result"""
    try:
        valid_email = validate_email(email)
        return {
            "is_valid": True,
            "normalized_email": valid_email.email,
            "domain": valid_email.domain,
            "local": valid_email.local
        }
    except EmailNotValidError as e:
        return {
            "is_valid": False,
            "error": str(e),
            "normalized_email": None,
            "domain": None,
            "local": None
        }


def validate_phone_number(phone: str, country_code: str = "IN") -> Dict[str, Any]:
    """Validate phone number format"""
    # Remove all non-digit characters
    cleaned_phone = re.sub(r'\D', '', phone)
    
    # Indian phone number validation (10 digits starting with 6-9)
    if country_code == "IN":
        if len(cleaned_phone) == 10 and cleaned_phone[0] in '6789':
            return {
                "is_valid": True,
                "normalized_phone": f"+91{cleaned_phone}",
                "country_code": "+91",
                "number": cleaned_phone
            }
        elif len(cleaned_phone) == 12 and cleaned_phone.startswith('91'):
            number = cleaned_phone[2:]
            if len(number) == 10 and number[0] in '6789':
                return {
                    "is_valid": True,
                    "normalized_phone": f"+91{number}",
                    "country_code": "+91",
                    "number": number
                }
    
    return {
        "is_valid": False,
        "error": "Invalid phone number format",
        "normalized_phone": None,
        "country_code": None,
        "number": None
    }


def validate_aadhar_number(aadhar: str) -> Dict[str, Any]:
    """Validate Aadhar number format"""
    # Remove spaces and hyphens
    cleaned_aadhar = re.sub(r'[\s-]', '', aadhar)
    
    # Check if it's 12 digits
    if not re.match(r'^\d{12}$', cleaned_aadhar):
        return {
            "is_valid": False,
            "error": "Aadhar number must be 12 digits",
            "normalized_aadhar": None
        }
    
    # Basic checksum validation (Verhoeff algorithm - simplified)
    # In production, implement full Verhoeff algorithm
    if cleaned_aadhar.startswith('0') or cleaned_aadhar.startswith('1'):
        return {
            "is_valid": False,
            "error": "Invalid Aadhar number format",
            "normalized_aadhar": None
        }
    
    # Format as XXXX-XXXX-XXXX
    formatted = f"{cleaned_aadhar[:4]}-{cleaned_aadhar[4:8]}-{cleaned_aadhar[8:]}"
    
    return {
        "is_valid": True,
        "normalized_aadhar": formatted,
        "raw_aadhar": cleaned_aadhar
    }


def validate_pan_number(pan: str) -> Dict[str, Any]:
    """Validate PAN number format"""
    # Remove spaces and convert to uppercase
    cleaned_pan = re.sub(r'\s', '', pan.upper())
    
    # PAN format: ABCDE1234F
    pan_pattern = r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$'
    
    if not re.match(pan_pattern, cleaned_pan):
        return {
            "is_valid": False,
            "error": "Invalid PAN number format. Format should be ABCDE1234F",
            "normalized_pan": None
        }
    
    return {
        "is_valid": True,
        "normalized_pan": cleaned_pan
    }


def validate_certificate_number(cert_number: str, cert_type: str = "academic") -> Dict[str, Any]:
    """Validate certificate number format"""
    if not cert_number or len(cert_number.strip()) < 3:
        return {
            "is_valid": False,
            "error": "Certificate number is too short",
            "normalized_number": None
        }
    
    cleaned_number = cert_number.strip().upper()
    
    # Basic validation - at least 3 characters, alphanumeric with some special chars
    if not re.match(r'^[A-Z0-9\-/_.]{3,50}$', cleaned_number):
        return {
            "is_valid": False,
            "error": "Certificate number contains invalid characters",
            "normalized_number": None
        }
    
    return {
        "is_valid": True,
        "normalized_number": cleaned_number,
        "cert_type": cert_type
    }


def validate_date_format(date_str: str, format_str: str = "%Y-%m-%d") -> Dict[str, Any]:
    """Validate date format"""
    try:
        parsed_date = datetime.strptime(date_str, format_str).date()
        return {
            "is_valid": True,
            "parsed_date": parsed_date,
            "iso_format": parsed_date.isoformat()
        }
    except ValueError as e:
        return {
            "is_valid": False,
            "error": f"Invalid date format: {str(e)}",
            "parsed_date": None,
            "iso_format": None
        }


def validate_date_range(start_date: Union[str, date], end_date: Union[str, date]) -> Dict[str, Any]:
    """Validate date range"""
    try:
        if isinstance(start_date, str):
            start = datetime.strptime(start_date, "%Y-%m-%d").date()
        else:
            start = start_date
        
        if isinstance(end_date, str):
            end = datetime.strptime(end_date, "%Y-%m-%d").date()
        else:
            end = end_date
        
        if start > end:
            return {
                "is_valid": False,
                "error": "Start date cannot be after end date",
                "start_date": start,
                "end_date": end
            }
        
        return {
            "is_valid": True,
            "start_date": start,
            "end_date": end,
            "duration_days": (end - start).days
        }
    except ValueError as e:
        return {
            "is_valid": False,
            "error": f"Invalid date in range: {str(e)}",
            "start_date": None,
            "end_date": None
        }


def validate_url(url: str) -> Dict[str, Any]:
    """Validate URL format"""
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    
    if not url_pattern.match(url):
        return {
            "is_valid": False,
            "error": "Invalid URL format",
            "normalized_url": None
        }
    
    return {
        "is_valid": True,
        "normalized_url": url.lower(),
        "original_url": url
    }


def validate_file_size(file_size: int, max_size: int = 10 * 1024 * 1024) -> Dict[str, Any]:
    """Validate file size"""
    if file_size > max_size:
        return {
            "is_valid": False,
            "error": f"File size {file_size} bytes exceeds maximum allowed size {max_size} bytes",
            "file_size": file_size,
            "max_size": max_size
        }
    
    return {
        "is_valid": True,
        "file_size": file_size,
        "max_size": max_size,
        "size_mb": round(file_size / (1024 * 1024), 2)
    }


def validate_password_strength(password: str, min_length: int = 8) -> Dict[str, Any]:
    """Validate password strength"""
    issues = []
    
    if len(password) < min_length:
        issues.append(f"Password must be at least {min_length} characters long")
    
    if not re.search(r'[a-z]', password):
        issues.append("Password must contain at least one lowercase letter")
    
    if not re.search(r'[A-Z]', password):
        issues.append("Password must contain at least one uppercase letter")
    
    if not re.search(r'\d', password):
        issues.append("Password must contain at least one digit")
    
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        issues.append("Password must contain at least one special character")
    
    # Check for common weak patterns
    weak_patterns = [
        r'(.)\1{2,}',  # Repeated characters
        r'(012|123|234|345|456|567|678|789)',  # Sequential numbers
        r'(abc|bcd|cde|def|efg|fgh|ghi|hij|ijk|jkl|klm|lmn|mno|nop|opq|pqr|qrs|rst|stu|tuv|uvw|vwx|wxy|xyz)',  # Sequential letters
        r'(password|123456|qwerty|admin|root)',  # Common weak passwords
    ]
    
    for pattern in weak_patterns:
        if re.search(pattern, password.lower()):
            issues.append("Password contains common weak patterns")
            break
    
    strength_score = 0
    if len(password) >= min_length:
        strength_score += 1
    if re.search(r'[a-z]', password):
        strength_score += 1
    if re.search(r'[A-Z]', password):
        strength_score += 1
    if re.search(r'\d', password):
        strength_score += 1
    if re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        strength_score += 1
    if len(password) >= 12:
        strength_score += 1
    
    if strength_score <= 2:
        strength = "very_weak"
    elif strength_score <= 3:
        strength = "weak"
    elif strength_score <= 4:
        strength = "medium"
    elif strength_score <= 5:
        strength = "strong"
    else:
        strength = "very_strong"
    
    return {
        "is_valid": len(issues) == 0,
        "issues": issues,
        "strength_score": strength_score,
        "strength": strength
    }


def validate_indian_postal_code(pincode: str) -> Dict[str, Any]:
    """Validate Indian postal code (PIN code)"""
    cleaned_pincode = re.sub(r'\D', '', pincode)
    
    if not re.match(r'^\d{6}$', cleaned_pincode):
        return {
            "is_valid": False,
            "error": "PIN code must be 6 digits",
            "normalized_pincode": None
        }
    
    # First digit should be 1-9 (0 is not used)
    if cleaned_pincode[0] == '0':
        return {
            "is_valid": False,
            "error": "Invalid PIN code format",
            "normalized_pincode": None
        }
    
    return {
        "is_valid": True,
        "normalized_pincode": cleaned_pincode,
        "state_code": cleaned_pincode[0],
        "district_code": cleaned_pincode[1:3],
        "office_code": cleaned_pincode[3:]
    }


def validate_json_schema(data: Dict[str, Any], required_fields: List[str], optional_fields: List[str] = None) -> Dict[str, Any]:
    """Validate JSON data against schema"""
    errors = []
    optional_fields = optional_fields or []
    
    # Check for required fields
    for field in required_fields:
        if field not in data:
            errors.append(f"Missing required field: {field}")
        elif data[field] is None:
            errors.append(f"Required field cannot be null: {field}")
    
    # Check for unexpected fields
    allowed_fields = set(required_fields + optional_fields)
    unexpected_fields = set(data.keys()) - allowed_fields
    
    if unexpected_fields:
        errors.append(f"Unexpected fields: {', '.join(unexpected_fields)}")
    
    return {
        "is_valid": len(errors) == 0,
        "errors": errors,
        "missing_required": [f for f in required_fields if f not in data],
        "unexpected_fields": list(unexpected_fields)
    }


def sanitize_html(text: str) -> str:
    """Basic HTML sanitization"""
    if not text:
        return ""
    
    # Remove HTML tags
    clean_text = re.sub(r'<[^>]+>', '', text)
    
    # Replace HTML entities
    html_entities = {
        '&lt;': '<',
        '&gt;': '>',
        '&amp;': '&',
        '&quot;': '"',
        '&#39;': "'",
        '&nbsp;': ' '
    }
    
    for entity, char in html_entities.items():
        clean_text = clean_text.replace(entity, char)
    
    return clean_text.strip()


def validate_file_extension(filename: str, allowed_extensions: List[str]) -> Dict[str, Any]:
    """Validate file extension"""
    import os
    
    _, ext = os.path.splitext(filename.lower())
    
    if ext not in [e.lower() for e in allowed_extensions]:
        return {
            "is_valid": False,
            "error": f"File extension '{ext}' not allowed. Allowed extensions: {', '.join(allowed_extensions)}",
            "extension": ext,
            "allowed_extensions": allowed_extensions
        }
    
    return {
        "is_valid": True,
        "extension": ext,
        "allowed_extensions": allowed_extensions
    }


def validate_coordinates(latitude: float, longitude: float) -> Dict[str, Any]:
    """Validate geographic coordinates"""
    errors = []
    
    if not (-90 <= latitude <= 90):
        errors.append("Latitude must be between -90 and 90 degrees")
    
    if not (-180 <= longitude <= 180):
        errors.append("Longitude must be between -180 and 180 degrees")
    
    return {
        "is_valid": len(errors) == 0,
        "errors": errors,
        "latitude": latitude,
        "longitude": longitude
    }


def validate_organization_code(org_code: str) -> Dict[str, Any]:
    """Validate organization code format"""
    if not org_code or len(org_code.strip()) < 2:
        return {
            "is_valid": False,
            "error": "Organization code is too short",
            "normalized_code": None
        }
    
    cleaned_code = re.sub(r'[^A-Z0-9]', '', org_code.upper())
    
    if len(cleaned_code) < 2 or len(cleaned_code) > 20:
        return {
            "is_valid": False,
            "error": "Organization code must be 2-20 alphanumeric characters",
            "normalized_code": None
        }
    
    return {
        "is_valid": True,
        "normalized_code": cleaned_code,
        "original_code": org_code
    }


def validate_grade_percentage(percentage: Union[int, float]) -> Dict[str, Any]:
    """Validate grade percentage"""
    try:
        percent = float(percentage)
        
        if not (0 <= percent <= 100):
            return {
                "is_valid": False,
                "error": "Percentage must be between 0 and 100",
                "percentage": percent
            }
        
        # Determine grade based on percentage
        if percent >= 90:
            grade = "A+"
        elif percent >= 80:
            grade = "A"
        elif percent >= 70:
            grade = "B+"
        elif percent >= 60:
            grade = "B"
        elif percent >= 50:
            grade = "C"
        elif percent >= 40:
            grade = "D"
        else:
            grade = "F"
        
        return {
            "is_valid": True,
            "percentage": percent,
            "grade": grade,
            "is_passing": percent >= 40
        }
        
    except (ValueError, TypeError):
        return {
            "is_valid": False,
            "error": "Invalid percentage format",
            "percentage": None
        }


def validate_cgpa(cgpa: Union[int, float], max_cgpa: float = 10.0) -> Dict[str, Any]:
    """Validate CGPA score"""
    try:
        cgpa_val = float(cgpa)
        
        if not (0 <= cgpa_val <= max_cgpa):
            return {
                "is_valid": False,
                "error": f"CGPA must be between 0 and {max_cgpa}",
                "cgpa": cgpa_val
            }
        
        # Convert CGPA to percentage (approximation)
        percentage = (cgpa_val / max_cgpa) * 100
        
        return {
            "is_valid": True,
            "cgpa": cgpa_val,
            "max_cgpa": max_cgpa,
            "percentage_equivalent": round(percentage, 2)
        }
        
    except (ValueError, TypeError):
        return {
            "is_valid": False,
            "error": "Invalid CGPA format",
            "cgpa": None
        }


def validate_academic_year(year_str: str) -> Dict[str, Any]:
    """Validate academic year format (e.g., 2023-24, 2023-2024)"""
    # Handle formats like "2023-24" or "2023-2024"
    year_patterns = [
        r'^(\d{4})-(\d{2})$',  # 2023-24
        r'^(\d{4})-(\d{4})$'   # 2023-2024
    ]
    
    for pattern in year_patterns:
        match = re.match(pattern, year_str)
        if match:
            start_year = int(match.group(1))
            end_year_str = match.group(2)
            
            # Handle 2-digit year
            if len(end_year_str) == 2:
                end_year = int(f"{str(start_year)[:2]}{end_year_str}")
            else:
                end_year = int(end_year_str)
            
            # Validate year sequence
            if end_year != start_year + 1:
                return {
                    "is_valid": False,
                    "error": "Invalid academic year sequence",
                    "start_year": start_year,
                    "end_year": end_year
                }
            
            # Validate reasonable year range
            current_year = datetime.now().year
            if start_year < 1950 or start_year > current_year + 2:
                return {
                    "is_valid": False,
                    "error": "Academic year out of reasonable range",
                    "start_year": start_year,
                    "end_year": end_year
                }
            
            return {
                "is_valid": True,
                "start_year": start_year,
                "end_year": end_year,
                "normalized_format": f"{start_year}-{str(end_year)[2:]}"
            }
    
    return {
        "is_valid": False,
        "error": "Invalid academic year format. Use YYYY-YY or YYYY-YYYY",
        "start_year": None,
        "end_year": None
    }


class DataValidator:
    """Comprehensive data validator class"""
    
    @staticmethod
    def validate_certificate_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate complete certificate data"""
        errors = []
        warnings = []
        
        # Required fields
        required_fields = [
            'certificate_number', 'student_name', 'course_name',
            'issuing_institution', 'issue_date'
        ]
        
        for field in required_fields:
            if field not in data or not data[field]:
                errors.append(f"Missing required field: {field}")
        
        # Validate specific fields if present
        if 'certificate_number' in data:
            cert_validation = validate_certificate_number(data['certificate_number'])
            if not cert_validation['is_valid']:
                errors.append(cert_validation['error'])
        
        if 'issue_date' in data:
            date_validation = validate_date_format(data['issue_date'])
            if not date_validation['is_valid']:
                errors.append(date_validation['error'])
            elif date_validation['parsed_date'] > datetime.now().date():
                warnings.append("Issue date is in the future")
        
        if 'percentage' in data:
            percent_validation = validate_grade_percentage(data['percentage'])
            if not percent_validation['is_valid']:
                errors.append(percent_validation['error'])
        
        if 'cgpa' in data:
            cgpa_validation = validate_cgpa(data['cgpa'])
            if not cgpa_validation['is_valid']:
                errors.append(cgpa_validation['error'])
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "data": data
        }
    
    @staticmethod
    def validate_user_registration(data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate user registration data"""
        errors = []
        
        # Email validation
        if 'email' in data:
            email_validation = validate_email_format(data['email'])
            if not email_validation['is_valid']:
                errors.append(email_validation['error'])
        else:
            errors.append("Email is required")
        
        # Password validation
        if 'password' in data:
            password_validation = validate_password_strength(data['password'])
            if not password_validation['is_valid']:
                errors.extend(password_validation['issues'])
        else:
            errors.append("Password is required")
        
        # Phone validation (if provided)
        if 'phone' in data and data['phone']:
            phone_validation = validate_phone_number(data['phone'])
            if not phone_validation['is_valid']:
                errors.append(phone_validation['error'])
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "data": data
        }


# Common validation patterns
VALIDATION_PATTERNS = {
    'email': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
    'phone_in': r'^[6-9]\d{9}$',
    'aadhar': r'^\d{4}\s?\d{4}\s?\d{4}$',
    'pan': r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$',
    'pincode': r'^\d{6}$',
    'certificate_number': r'^[A-Z0-9\-/_.]{3,50}$',
    'organization_code': r'^[A-Z0-9]{2,20}$'
}

# File type mappings
FILE_TYPE_EXTENSIONS = {
    'image': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'],
    'document': ['.pdf', '.doc', '.docx', '.txt'],
    'certificate': ['.pdf', '.jpg', '.jpeg', '.png']
}
