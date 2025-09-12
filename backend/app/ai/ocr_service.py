"""
Multi-language OCR Service for Certificate Text Extraction
Supporting Hindi, English, Bengali, Tamil, Telugu as per SIH requirements
"""

import pytesseract
import cv2
import numpy as np
from PIL import Image
import logging
from typing import Dict, List, Optional, Tuple
import re
from dataclasses import dataclass
import json

logger = logging.getLogger(__name__)

@dataclass
class OCRResult:
    """OCR extraction result with confidence scoring"""
    text: str
    confidence: float
    language: str
    processing_time: float
    detected_fields: Dict[str, str]
    bounding_boxes: List[Dict]

class MultiLanguageOCR:
    """Advanced OCR service supporting Indian languages"""
    
    # Language codes for Tesseract
    SUPPORTED_LANGUAGES = {
        'hindi': 'hin',
        'english': 'eng', 
        'bengali': 'ben',
        'tamil': 'tam',
        'telugu': 'tel'
    }
    
    # Certificate field patterns for different languages
    FIELD_PATTERNS = {
        'english': {
            'name': r'(?:name|student|candidate)[:\s]+([A-Za-z\s]+?)(?:\n|$)',
            'course': r'(?:course|program|degree)[:\s]+([A-Za-z\s&]+?)(?:\n|$)',
            'institution': r'(?:college|university|institute)[:\s]+([A-Za-z\s&]+?)(?:\n|$)',
            'date': r'(?:date|dated)[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            'certificate_no': r'(?:certificate|cert|reg)[:\s]*(?:no|number)[:\s]*([A-Z0-9/-]+)',
            'grade': r'(?:grade|class|division)[:\s]+([A-Za-z0-9\s]+?)(?:\n|$)'
        },
        'hindi': {
            'name': r'(?:नाम|छात्र|अभ्यर्थी)[:\s]+([\u0900-\u097F\s]+?)(?:\n|$)',
            'course': r'(?:पाठ्यक्रम|कोर्स|डिग्री)[:\s]+([\u0900-\u097F\s]+?)(?:\n|$)',
            'institution': r'(?:महाविद्यालय|विश्वविद्यालय|संस्थान)[:\s]+([\u0900-\u097F\s]+?)(?:\n|$)',
            'date': r'(?:दिनांक|तारीख)[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            'certificate_no': r'(?:प्रमाणपत्र|प्रमाण)[:\s]*(?:संख्या|नं)[:\s]*([A-Z0-9/-]+)'
        }
        # Add patterns for Bengali, Tamil, Telugu as needed
    }
    
    def __init__(self):
        """Initialize OCR service with optimized settings"""
        self.tesseract_config = {
            'high_quality': '--oem 1 --psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.:/-() ',
            'standard': '--oem 1 --psm 6',
            'multilingual': '--oem 1 --psm 3'
        }
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        Advanced image preprocessing for better OCR accuracy
        """
        try:
            # Convert to grayscale if needed
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image.copy()
            
            # Noise reduction
            denoised = cv2.medianBlur(gray, 3)
            
            # Contrast enhancement
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            enhanced = clahe.apply(denoised)
            
            # Adaptive thresholding for better text separation
            binary = cv2.adaptiveThreshold(
                enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY, 11, 2
            )
            
            # Morphological operations to clean text
            kernel = np.ones((1,1), np.uint8)
            cleaned = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            
            return cleaned
            
        except Exception as e:
            logger.error(f"Image preprocessing failed: {str(e)}")
            return image
    
    def detect_language(self, image: np.ndarray) -> str:
        """
        Detect the primary language of the certificate
        """
        try:
            # Try OCR with different language combinations
            lang_scores = {}
            
            for lang_name, lang_code in self.SUPPORTED_LANGUAGES.items():
                try:
                    text = pytesseract.image_to_string(
                        image, 
                        lang=lang_code,
                        config=self.tesseract_config['standard']
                    )
                    
                    # Calculate confidence based on text quality
                    confidence = self._calculate_language_confidence(text, lang_name)
                    lang_scores[lang_name] = confidence
                    
                except Exception as e:
                    logger.warning(f"Language detection failed for {lang_name}: {str(e)}")
                    lang_scores[lang_name] = 0.0
            
            # Return language with highest confidence
            detected_language = max(lang_scores, key=lang_scores.get)
            logger.info(f"Detected language: {detected_language} (confidence: {lang_scores[detected_language]:.2f})")
            
            return detected_language
            
        except Exception as e:
            logger.error(f"Language detection failed: {str(e)}")
            return 'english'  # Default fallback
    
    def extract_text(self, image_data: bytes, language: Optional[str] = None) -> OCRResult:
        """
        Extract text from certificate image with high accuracy
        """
        import time
        start_time = time.time()
        
        try:
            # Convert bytes to OpenCV image
            nparr = np.frombuffer(image_data, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is None:
                raise ValueError("Invalid image data")
            
            # Preprocess image for better OCR
            processed_image = self.preprocess_image(image)
            
            # Auto-detect language if not provided
            if not language:
                language = self.detect_language(processed_image)
            
            # Get Tesseract language code
            tesseract_lang = self.SUPPORTED_LANGUAGES.get(language, 'eng')
            
            # Extract text with confidence data
            data = pytesseract.image_to_data(
                processed_image,
                lang=tesseract_lang,
                config=self.tesseract_config['multilingual'],
                output_type=pytesseract.Output.DICT
            )
            
            # Process OCR results
            full_text = pytesseract.image_to_string(
                processed_image,
                lang=tesseract_lang,
                config=self.tesseract_config['multilingual']
            )
            
            # Calculate overall confidence
            confidences = [int(conf) for conf in data['conf'] if int(conf) > 0]
            avg_confidence = np.mean(confidences) if confidences else 0.0
            
            # Extract structured fields
            detected_fields = self._extract_certificate_fields(full_text, language)
            
            # Get bounding boxes for detected text
            bounding_boxes = self._get_bounding_boxes(data)
            
            processing_time = time.time() - start_time
            
            return OCRResult(
                text=full_text.strip(),
                confidence=avg_confidence / 100.0,  # Convert to 0-1 scale
                language=language,
                processing_time=processing_time,
                detected_fields=detected_fields,
                bounding_boxes=bounding_boxes
            )
            
        except Exception as e:
            logger.error(f"OCR extraction failed: {str(e)}")
            processing_time = time.time() - start_time
            
            return OCRResult(
                text="",
                confidence=0.0,
                language=language or 'english',
                processing_time=processing_time,
                detected_fields={},
                bounding_boxes=[]
            )
    
    def _calculate_language_confidence(self, text: str, language: str) -> float:
        """
        Calculate confidence score for language detection
        """
        try:
            # Basic heuristics for language confidence
            if not text.strip():
                return 0.0
            
            # Character-based detection for Indian languages
            char_counts = {
                'hindi': len(re.findall(r'[\u0900-\u097F]', text)),
                'bengali': len(re.findall(r'[\u0980-\u09FF]', text)),
                'tamil': len(re.findall(r'[\u0B80-\u0BFF]', text)),
                'telugu': len(re.findall(r'[\u0C00-\u0C7F]', text)),
                'english': len(re.findall(r'[A-Za-z]', text))
            }
            
            total_chars = sum(char_counts.values())
            if total_chars == 0:
                return 0.0
            
            language_ratio = char_counts.get(language, 0) / total_chars
            
            # Boost confidence for meaningful text patterns
            if language in ['english', 'hindi']:
                # Look for common certificate keywords
                keywords = {
                    'english': ['certificate', 'course', 'university', 'college', 'degree'],
                    'hindi': ['प्रमाणपत्र', 'पाठ्यक्रम', 'विश्वविद्यालय', 'महाविद्यालय']
                }
                
                keyword_count = sum(1 for keyword in keywords.get(language, []) if keyword.lower() in text.lower())
                keyword_boost = min(keyword_count * 0.1, 0.3)  # Max 30% boost
                
                language_ratio += keyword_boost
            
            return min(language_ratio, 1.0)
            
        except Exception as e:
            logger.error(f"Language confidence calculation failed: {str(e)}")
            return 0.0
    
    def _extract_certificate_fields(self, text: str, language: str) -> Dict[str, str]:
        """
        Extract structured fields from certificate text
        """
        fields = {}
        patterns = self.FIELD_PATTERNS.get(language, self.FIELD_PATTERNS['english'])
        
        try:
            for field_name, pattern in patterns.items():
                match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
                if match:
                    fields[field_name] = match.group(1).strip()
            
            # Additional processing for specific fields
            fields = self._post_process_fields(fields)
            
        except Exception as e:
            logger.error(f"Field extraction failed: {str(e)}")
        
        return fields
    
    def _post_process_fields(self, fields: Dict[str, str]) -> Dict[str, str]:
        """
        Post-process extracted fields for better accuracy
        """
        processed = {}
        
        for field_name, field_value in fields.items():
            if field_name == 'name':
                # Clean up name field
                processed[field_name] = re.sub(r'[^\w\s]', '', field_value).title()
            elif field_name == 'date':
                # Standardize date format
                processed[field_name] = self._standardize_date(field_value)
            elif field_name in ['course', 'institution']:
                # Clean and format text fields
                processed[field_name] = re.sub(r'\s+', ' ', field_value).strip()
            else:
                processed[field_name] = field_value.strip()
        
        return processed
    
    def _standardize_date(self, date_str: str) -> str:
        """
        Standardize date format to DD/MM/YYYY
        """
        try:
            # Common date patterns
            date_patterns = [
                r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})',
                r'(\d{1,2})[/-](\d{1,2})[/-](\d{2})',
            ]
            
            for pattern in date_patterns:
                match = re.search(pattern, date_str)
                if match:
                    day, month, year = match.groups()
                    if len(year) == 2:
                        year = '20' + year if int(year) < 50 else '19' + year
                    return f"{day.zfill(2)}/{month.zfill(2)}/{year}"
            
            return date_str  # Return original if no pattern matches
            
        except Exception:
            return date_str
    
    def _get_bounding_boxes(self, ocr_data: Dict) -> List[Dict]:
        """
        Extract bounding box information for detected text
        """
        boxes = []
        
        try:
            n_boxes = len(ocr_data['text'])
            for i in range(n_boxes):
                if int(ocr_data['conf'][i]) > 30:  # Only confident detections
                    box = {
                        'text': ocr_data['text'][i],
                        'confidence': int(ocr_data['conf'][i]),
                        'x': int(ocr_data['left'][i]),
                        'y': int(ocr_data['top'][i]),
                        'width': int(ocr_data['width'][i]),
                        'height': int(ocr_data['height'][i])
                    }
                    boxes.append(box)
        
        except Exception as e:
            logger.error(f"Bounding box extraction failed: {str(e)}")
        
        return boxes
    
    def batch_process(self, image_files: List[bytes]) -> List[OCRResult]:
        """
        Process multiple certificate images in batch
        """
        results = []
        
        for i, image_data in enumerate(image_files):
            try:
                logger.info(f"Processing image {i+1}/{len(image_files)}")
                result = self.extract_text(image_data)
                results.append(result)
            except Exception as e:
                logger.error(f"Batch processing failed for image {i+1}: {str(e)}")
                # Add empty result for failed processing
                results.append(OCRResult(
                    text="", confidence=0.0, language='english',
                    processing_time=0.0, detected_fields={}, bounding_boxes=[]
                ))
        
        return results

# Global OCR service instance
ocr_service = MultiLanguageOCR()
