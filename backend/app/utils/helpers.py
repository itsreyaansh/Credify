"""
Helper utilities for common operations, formatting, and data manipulation
"""

import os
import json
import uuid
import hashlib
import mimetypes
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Union, Tuple
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


def generate_unique_id(prefix: str = "") -> str:
    """Generate a unique ID with optional prefix"""
    unique_id = str(uuid.uuid4()).replace("-", "")
    return f"{prefix}_{unique_id}" if prefix else unique_id


def generate_short_id(length: int = 8) -> str:
    """Generate a short unique ID"""
    return str(uuid.uuid4()).replace("-", "")[:length].upper()


def generate_reference_number(prefix: str = "REF", length: int = 10) -> str:
    """Generate a reference number for tracking purposes"""
    timestamp = datetime.now().strftime("%Y%m%d")
    random_part = generate_short_id(length - len(timestamp))
    return f"{prefix}-{timestamp}-{random_part}"


def format_currency(amount: float, currency: str = "INR", locale: str = "en_IN") -> str:
    """Format currency amount"""
    try:
        if currency == "INR":
            # Indian currency formatting
            if amount >= 10000000:  # 1 crore
                return f"₹{amount / 10000000:.2f} Cr"
            elif amount >= 100000:  # 1 lakh
                return f"₹{amount / 100000:.2f} L"
            elif amount >= 1000:  # 1 thousand
                return f"₹{amount / 1000:.2f} K"
            else:
                return f"₹{amount:.2f}"
        else:
            return f"{currency} {amount:.2f}"
    except (ValueError, TypeError):
        return f"{currency} 0.00"


def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    size = size_bytes
    
    while size >= 1024 and i < len(size_names) - 1:
        size /= 1024.0
        i += 1
    
    return f"{size:.1f} {size_names[i]}"


def format_duration(seconds: int) -> str:
    """Format duration in human readable format"""
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        minutes = seconds // 60
        remaining_seconds = seconds % 60
        return f"{minutes}m {remaining_seconds}s" if remaining_seconds > 0 else f"{minutes}m"
    elif seconds < 86400:
        hours = seconds // 3600
        remaining_minutes = (seconds % 3600) // 60
        return f"{hours}h {remaining_minutes}m" if remaining_minutes > 0 else f"{hours}h"
    else:
        days = seconds // 86400
        remaining_hours = (seconds % 86400) // 3600
        return f"{days}d {remaining_hours}h" if remaining_hours > 0 else f"{days}d"


def format_datetime(dt: datetime, format_str: str = "%Y-%m-%d %H:%M:%S", timezone_name: str = "UTC") -> str:
    """Format datetime with timezone"""
    try:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        
        if format_str == "relative":
            return get_relative_time(dt)
        
        return dt.strftime(format_str)
    except (ValueError, AttributeError):
        return "Invalid date"


def get_relative_time(dt: datetime) -> str:
    """Get relative time string (e.g., '2 hours ago')"""
    try:
        now = datetime.now(timezone.utc)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        
        diff = now - dt
        
        if diff.days > 0:
            if diff.days == 1:
                return "1 day ago"
            elif diff.days < 30:
                return f"{diff.days} days ago"
            elif diff.days < 365:
                months = diff.days // 30
                return f"{months} month{'s' if months > 1 else ''} ago"
            else:
                years = diff.days // 365
                return f"{years} year{'s' if years > 1 else ''} ago"
        
        seconds = diff.seconds
        if seconds < 60:
            return "just now"
        elif seconds < 3600:
            minutes = seconds // 60
            return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
        else:
            hours = seconds // 3600
            return f"{hours} hour{'s' if hours > 1 else ''} ago"
    
    except (ValueError, AttributeError):
        return "Unknown time"


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to specified length"""
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def clean_text(text: str) -> str:
    """Clean text by removing extra whitespace and special characters"""
    if not text:
        return ""
    
    # Remove extra whitespace
    cleaned = " ".join(text.split())
    
    # Remove non-printable characters
    cleaned = "".join(char for char in cleaned if char.isprintable())
    
    return cleaned.strip()


def extract_keywords(text: str, max_keywords: int = 10) -> List[str]:
    """Extract keywords from text (simple implementation)"""
    if not text:
        return []
    
    # Simple keyword extraction
    words = text.lower().split()
    
    # Filter out common stop words
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these',
        'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him',
        'her', 'us', 'them', 'my', 'your', 'his', 'her', 'its', 'our', 'their'
    }
    
    keywords = [word for word in words if len(word) > 2 and word not in stop_words]
    
    # Count frequency
    word_count = {}
    for word in keywords:
        word_count[word] = word_count.get(word, 0) + 1
    
    # Sort by frequency and return top keywords
    sorted_keywords = sorted(word_count.items(), key=lambda x: x[1], reverse=True)
    return [word for word, count in sorted_keywords[:max_keywords]]


def calculate_hash(data: Union[str, bytes, Dict[str, Any]], algorithm: str = "sha256") -> str:
    """Calculate hash of data"""
    if isinstance(data, dict):
        data = json.dumps(data, sort_keys=True)
    
    if isinstance(data, str):
        data = data.encode('utf-8')
    
    if algorithm == "md5":
        return hashlib.md5(data).hexdigest()
    elif algorithm == "sha1":
        return hashlib.sha1(data).hexdigest()
    elif algorithm == "sha256":
        return hashlib.sha256(data).hexdigest()
    else:
        raise ValueError(f"Unsupported hash algorithm: {algorithm}")


def get_file_info(file_path: str) -> Dict[str, Any]:
    """Get comprehensive file information"""
    try:
        path = Path(file_path)
        
        if not path.exists():
            return {"error": "File not found"}
        
        stat = path.stat()
        mime_type, encoding = mimetypes.guess_type(str(path))
        
        return {
            "name": path.name,
            "stem": path.stem,
            "suffix": path.suffix,
            "size": stat.st_size,
            "size_formatted": format_file_size(stat.st_size),
            "created": datetime.fromtimestamp(stat.st_ctime, tz=timezone.utc),
            "modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
            "accessed": datetime.fromtimestamp(stat.st_atime, tz=timezone.utc),
            "mime_type": mime_type,
            "encoding": encoding,
            "is_file": path.is_file(),
            "is_dir": path.is_dir(),
            "absolute_path": str(path.absolute())
        }
    
    except Exception as e:
        return {"error": str(e)}


def create_directory(dir_path: str, parents: bool = True, exist_ok: bool = True) -> bool:
    """Create directory with error handling"""
    try:
        Path(dir_path).mkdir(parents=parents, exist_ok=exist_ok)
        return True
    except Exception as e:
        logger.error(f"Failed to create directory {dir_path}: {e}")
        return False


def safe_json_load(json_string: str, default: Any = None) -> Any:
    """Safely load JSON with default fallback"""
    try:
        return json.loads(json_string)
    except (json.JSONDecodeError, TypeError):
        return default


def safe_json_dump(data: Any, indent: int = None) -> str:
    """Safely dump data to JSON string"""
    try:
        return json.dumps(data, indent=indent, default=str, ensure_ascii=False)
    except (TypeError, ValueError) as e:
        logger.error(f"Failed to serialize data to JSON: {e}")
        return "{}"


def merge_dicts(*dicts: Dict[str, Any]) -> Dict[str, Any]:
    """Merge multiple dictionaries"""
    result = {}
    for d in dicts:
        if d:
            result.update(d)
    return result


def flatten_dict(d: Dict[str, Any], parent_key: str = '', sep: str = '.') -> Dict[str, Any]:
    """Flatten nested dictionary"""
    items = []
    for key, value in d.items():
        new_key = f"{parent_key}{sep}{key}" if parent_key else key
        if isinstance(value, dict):
            items.extend(flatten_dict(value, new_key, sep=sep).items())
        else:
            items.append((new_key, value))
    return dict(items)


def unflatten_dict(d: Dict[str, Any], sep: str = '.') -> Dict[str, Any]:
    """Unflatten dictionary with dot notation"""
    result = {}
    for key, value in d.items():
        keys = key.split(sep)
        current = result
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        current[keys[-1]] = value
    return result


def paginate_list(items: List[Any], page: int = 1, per_page: int = 20) -> Dict[str, Any]:
    """Paginate a list of items"""
    if page < 1:
        page = 1
    
    total_items = len(items)
    total_pages = (total_items + per_page - 1) // per_page
    
    start_index = (page - 1) * per_page
    end_index = start_index + per_page
    
    paginated_items = items[start_index:end_index]
    
    return {
        "items": paginated_items,
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total_items": total_items,
            "total_pages": total_pages,
            "has_prev": page > 1,
            "has_next": page < total_pages,
            "prev_page": page - 1 if page > 1 else None,
            "next_page": page + 1 if page < total_pages else None
        }
    }


def generate_slug(text: str, max_length: int = 50) -> str:
    """Generate URL-friendly slug from text"""
    import re
    
    if not text:
        return ""
    
    # Convert to lowercase
    slug = text.lower()
    
    # Replace spaces and special characters with hyphens
    slug = re.sub(r'[^\w\s-]', '', slug)
    slug = re.sub(r'[-\s]+', '-', slug)
    
    # Remove leading/trailing hyphens
    slug = slug.strip('-')
    
    # Limit length
    if len(slug) > max_length:
        slug = slug[:max_length].rstrip('-')
    
    return slug


def validate_and_convert_types(data: Dict[str, Any], schema: Dict[str, type]) -> Tuple[Dict[str, Any], List[str]]:
    """Validate and convert data types according to schema"""
    converted_data = {}
    errors = []
    
    for key, expected_type in schema.items():
        if key not in data:
            continue
        
        value = data[key]
        
        if value is None:
            converted_data[key] = None
            continue
        
        try:
            if expected_type == bool:
                if isinstance(value, str):
                    converted_data[key] = value.lower() in ('true', '1', 'yes', 'on')
                else:
                    converted_data[key] = bool(value)
            elif expected_type == int:
                converted_data[key] = int(value)
            elif expected_type == float:
                converted_data[key] = float(value)
            elif expected_type == str:
                converted_data[key] = str(value)
            elif expected_type == list:
                if isinstance(value, str):
                    # Try to parse JSON array
                    try:
                        converted_data[key] = json.loads(value)
                    except json.JSONDecodeError:
                        converted_data[key] = [value]
                else:
                    converted_data[key] = list(value) if hasattr(value, '__iter__') else [value]
            elif expected_type == dict:
                if isinstance(value, str):
                    converted_data[key] = json.loads(value)
                else:
                    converted_data[key] = dict(value)
            else:
                converted_data[key] = value
                
        except (ValueError, TypeError, json.JSONDecodeError) as e:
            errors.append(f"Invalid type for {key}: expected {expected_type.__name__}, got {type(value).__name__}")
    
    return converted_data, errors


def generate_otp_code(length: int = 6) -> str:
    """Generate numeric OTP code"""
    import random
    return ''.join([str(random.randint(0, 9)) for _ in range(length)])


def mask_email(email: str) -> str:
    """Mask email for privacy"""
    if not email or '@' not in email:
        return email
    
    local, domain = email.split('@', 1)
    
    if len(local) <= 2:
        masked_local = local
    else:
        masked_local = local[0] + '*' * (len(local) - 2) + local[-1]
    
    return f"{masked_local}@{domain}"


def mask_phone(phone: str) -> str:
    """Mask phone number for privacy"""
    if not phone:
        return phone
    
    cleaned = ''.join(filter(str.isdigit, phone))
    
    if len(cleaned) < 4:
        return phone
    
    return phone[:3] + '*' * (len(cleaned) - 6) + phone[-3:] if len(cleaned) >= 6 else phone


def get_country_from_phone(phone: str) -> str:
    """Get country from phone number (basic implementation)"""
    cleaned = ''.join(filter(str.isdigit, phone))
    
    # Basic country code mapping
    country_codes = {
        '91': 'IN',  # India
        '1': 'US',   # USA/Canada
        '44': 'GB',  # UK
        '86': 'CN',  # China
        '81': 'JP',  # Japan
        '49': 'DE',  # Germany
        '33': 'FR',  # France
    }
    
    for code, country in country_codes.items():
        if cleaned.startswith(code):
            return country
    
    return 'Unknown'


def calculate_age(birth_date: Union[str, datetime]) -> int:
    """Calculate age from birth date"""
    try:
        if isinstance(birth_date, str):
            birth_date = datetime.strptime(birth_date, '%Y-%m-%d').date()
        elif isinstance(birth_date, datetime):
            birth_date = birth_date.date()
        
        today = datetime.now().date()
        age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
        return age
    
    except (ValueError, AttributeError):
        return 0


def generate_verification_code(length: int = 6, include_letters: bool = False) -> str:
    """Generate verification code"""
    import random
    import string
    
    if include_letters:
        chars = string.ascii_uppercase + string.digits
        # Remove confusing characters
        chars = chars.replace('0', '').replace('O', '').replace('1', '').replace('I', '').replace('L', '')
    else:
        chars = string.digits
    
    return ''.join(random.choice(chars) for _ in range(length))


def format_indian_currency(amount: float) -> str:
    """Format amount in Indian currency system (lakhs, crores)"""
    if amount >= 10000000:  # 1 crore
        crores = amount / 10000000
        return f"₹{crores:.2f} crore{'s' if crores != 1 else ''}"
    elif amount >= 100000:  # 1 lakh
        lakhs = amount / 100000
        return f"₹{lakhs:.2f} lakh{'s' if lakhs != 1 else ''}"
    elif amount >= 1000:  # 1 thousand
        thousands = amount / 1000
        return f"₹{thousands:.2f} thousand"
    else:
        return f"₹{amount:.2f}"


def get_academic_year(date_obj: datetime = None) -> str:
    """Get academic year from date (Indian system: April to March)"""
    if date_obj is None:
        date_obj = datetime.now()
    
    if date_obj.month >= 4:  # April to December
        start_year = date_obj.year
        end_year = date_obj.year + 1
    else:  # January to March
        start_year = date_obj.year - 1
        end_year = date_obj.year
    
    return f"{start_year}-{str(end_year)[2:]}"


def is_business_day(date_obj: datetime = None) -> bool:
    """Check if date is a business day (Monday-Friday)"""
    if date_obj is None:
        date_obj = datetime.now()
    
    return date_obj.weekday() < 5  # Monday = 0, Friday = 4


def next_business_day(date_obj: datetime = None) -> datetime:
    """Get next business day"""
    if date_obj is None:
        date_obj = datetime.now()
    
    next_day = date_obj + timedelta(days=1)
    
    # If it's weekend, move to Monday
    if next_day.weekday() >= 5:  # Saturday = 5, Sunday = 6
        days_to_monday = 7 - next_day.weekday()
        next_day = next_day + timedelta(days=days_to_monday)
    
    return next_day


class CacheHelper:
    """Simple cache helper for frequently used data"""
    
    def __init__(self, ttl: int = 3600):
        """Initialize with TTL in seconds (default 1 hour)"""
        self._cache = {}
        self._ttl = ttl
    
    def get(self, key: str) -> Any:
        """Get value from cache"""
        if key in self._cache:
            value, timestamp = self._cache[key]
            if datetime.now().timestamp() - timestamp < self._ttl:
                return value
            else:
                del self._cache[key]
        return None
    
    def set(self, key: str, value: Any) -> None:
        """Set value in cache"""
        self._cache[key] = (value, datetime.now().timestamp())
    
    def delete(self, key: str) -> None:
        """Delete value from cache"""
        if key in self._cache:
            del self._cache[key]
    
    def clear(self) -> None:
        """Clear all cache"""
        self._cache.clear()


# Global cache instance
cache = CacheHelper()


def retry_operation(func, max_retries: int = 3, delay: float = 1.0, backoff_factor: float = 2.0):
    """Retry operation with exponential backoff"""
    import time
    
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            
            wait_time = delay * (backoff_factor ** attempt)
            logger.warning(f"Operation failed (attempt {attempt + 1}/{max_retries}), retrying in {wait_time}s: {e}")
            time.sleep(wait_time)
    
    return None
