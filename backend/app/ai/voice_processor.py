"""
Voice Processing Service for Accessibility
Supporting multi-language voice commands and text-to-speech for SIH 2025
"""

import logging
import asyncio
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from datetime import datetime
import json
import re

# Voice processing imports (for production deployment)
try:
    import speech_recognition as sr
    import pyttsx3
    import wave
    import pyaudio
    VOICE_AVAILABLE = True
except ImportError:
    VOICE_AVAILABLE = False
    print("Warning: Voice libraries not available. Voice features will be simulated.")

logger = logging.getLogger(__name__)

@dataclass
class VoiceResult:
    """Result of voice processing operation"""
    success: bool
    text: str = None
    confidence: float = 0.0
    language: str = None
    command_type: str = None
    parameters: Dict[str, Any] = None
    error: str = None
    processing_time_ms: int = 0
    audio_duration_ms: int = 0

@dataclass
class VoiceCommand:
    """Voice command definition"""
    command: str
    action: str
    parameters: List[str]
    languages: List[str]
    confidence_threshold: float = 0.7

class VoiceProcessor:
    """
    Advanced voice processing service for certificate verification system
    Supporting Hindi, English, Bengali, Tamil, Telugu voice commands
    """
    
    # Supported languages with their codes
    SUPPORTED_LANGUAGES = {
        'english': {'code': 'en-IN', 'name': 'English (India)', 'tts_voice': 'english+f3'},
        'hindi': {'code': 'hi-IN', 'name': 'Hindi', 'tts_voice': 'hindi+f3'},
        'bengali': {'code': 'bn-IN', 'name': 'Bengali', 'tts_voice': 'bengali+f3'},
        'tamil': {'code': 'ta-IN', 'name': 'Tamil', 'tts_voice': 'tamil+f3'},
        'telugu': {'code': 'te-IN', 'name': 'Telugu', 'tts_voice': 'telugu+f3'}
    }
    
    # Voice command patterns
    VOICE_COMMANDS = {
        # Certificate verification commands
        'verify_certificate': VoiceCommand(
            command=r'(?:verify|check|validate)\s+(?:certificate|document)',
            action='verify_certificate',
            parameters=['certificate_number', 'student_name'],
            languages=['english', 'hindi'],
            confidence_threshold=0.8
        ),
        'upload_certificate': VoiceCommand(
            command=r'(?:upload|add|submit)\s+(?:certificate|document)',
            action='upload_certificate',
            parameters=['file_path'],
            languages=['english', 'hindi'],
            confidence_threshold=0.8
        ),
        'search_certificate': VoiceCommand(
            command=r'(?:search|find|look for)\s+(?:certificate|document)',
            action='search_certificate',
            parameters=['query'],
            languages=['english', 'hindi'],
            confidence_threshold=0.7
        ),
        
        # Navigation commands
        'goto_dashboard': VoiceCommand(
            command=r'(?:go to|open|show)\s+(?:dashboard|home)',
            action='navigate',
            parameters=['dashboard'],
            languages=['english', 'hindi'],
            confidence_threshold=0.8
        ),
        'goto_admin': VoiceCommand(
            command=r'(?:go to|open|show)\s+(?:admin|administration)',
            action='navigate',
            parameters=['admin'],
            languages=['english', 'hindi'],
            confidence_threshold=0.8
        ),
        
        # Language switching
        'switch_language': VoiceCommand(
            command=r'(?:switch to|change to|use)\s+(?:hindi|english|bengali|tamil|telugu)',
            action='switch_language',
            parameters=['language'],
            languages=['english', 'hindi'],
            confidence_threshold=0.9
        ),
        
        # Accessibility commands
        'read_result': VoiceCommand(
            command=r'(?:read|speak|tell me)\s+(?:result|results)',
            action='read_result',
            parameters=[],
            languages=['english', 'hindi'],
            confidence_threshold=0.8
        ),
        'help_commands': VoiceCommand(
            command=r'(?:help|what can you do|commands)',
            action='help',
            parameters=[],
            languages=['english', 'hindi'],
            confidence_threshold=0.7
        ),
        
        # Demo specific commands (for SIH)
        'start_demo': VoiceCommand(
            command=r'(?:start|begin|show)\s+(?:demo|demonstration)',
            action='start_demo',
            parameters=['demo_type'],
            languages=['english', 'hindi'],
            confidence_threshold=0.8
        ),
        'fraud_detection_demo': VoiceCommand(
            command=r'(?:show|demonstrate|run)\s+(?:fraud detection|fraud demo)',
            action='fraud_demo',
            parameters=[],
            languages=['english', 'hindi'],
            confidence_threshold=0.8
        )
    }
    
    # Hindi command translations
    HINDI_COMMANDS = {
        'प्रमाणपत्र सत्यापित करें': 'verify_certificate',
        'प्रमाणपत्र अपलोड करें': 'upload_certificate', 
        'प्रमाणपत्र खोजें': 'search_certificate',
        'डैशबोर्ड खोलें': 'goto_dashboard',
        'व्यवस्थापक पैनल': 'goto_admin',
        'भाषा बदलें': 'switch_language',
        'परिणाम पढ़ें': 'read_result',
        'सहायता': 'help_commands',
        'डेमो शुरू करें': 'start_demo'
    }
    
    def __init__(self):
        """Initialize voice processor"""
        self.default_language = 'english'
        self.recognizer = None
        self.microphone = None
        self.tts_engine = None
        self.is_listening = False
        self.command_history = []
        
        if VOICE_AVAILABLE:
            self._initialize_voice_components()
        else:
            logger.warning("Voice components not available - using simulation mode")
    
    def _initialize_voice_components(self):
        """Initialize speech recognition and TTS components"""
        try:
            # Initialize speech recognition
            self.recognizer = sr.Recognizer()
            self.microphone = sr.Microphone()
            
            # Calibrate microphone for ambient noise
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source)
            
            # Initialize text-to-speech
            self.tts_engine = pyttsx3.init()
            
            # Configure TTS settings
            voices = self.tts_engine.getProperty('voices')
            if voices:
                # Set female voice if available
                for voice in voices:
                    if 'female' in voice.name.lower() or 'zira' in voice.name.lower():
                        self.tts_engine.setProperty('voice', voice.id)
                        break
            
            # Set speech rate and volume
            self.tts_engine.setProperty('rate', 150)  # Speed of speech
            self.tts_engine.setProperty('volume', 0.8)  # Volume level
            
            logger.info("Voice components initialized successfully")
            
        except Exception as e:
            logger.error(f"Voice initialization failed: {str(e)}")
            VOICE_AVAILABLE = False
    
    async def listen_for_command(
        self,
        language: str = None,
        timeout: int = 5,
        phrase_time_limit: int = 10
    ) -> VoiceResult:
        """Listen for voice command and process it"""
        try:
            start_time = datetime.now()
            language = language or self.default_language
            
            if not VOICE_AVAILABLE:
                # Simulation mode for demo
                return await self._simulate_voice_command(language)
            
            # Listen for audio
            with self.microphone as source:
                logger.info(f"Listening for command in {language}...")
                audio = self.recognizer.listen(
                    source, 
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )
            
            # Process audio with appropriate language
            lang_config = self.SUPPORTED_LANGUAGES.get(language, self.SUPPORTED_LANGUAGES['english'])
            
            try:
                # Use Google Speech Recognition with language support
                text = self.recognizer.recognize_google(
                    audio, 
                    language=lang_config['code']
                )
                
                logger.info(f"Recognized text: {text}")
                
                # Process the command
                command_result = await self._process_voice_command(text, language)
                
                processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
                
                return VoiceResult(
                    success=True,
                    text=text,
                    confidence=command_result.get('confidence', 0.8),
                    language=language,
                    command_type=command_result.get('action'),
                    parameters=command_result.get('parameters', {}),
                    processing_time_ms=processing_time,
                    audio_duration_ms=len(audio.frame_data) // 2  # Approximate duration
                )
                
            except sr.UnknownValueError:
                return VoiceResult(
                    success=False,
                    error="Could not understand the audio",
                    language=language,
                    processing_time_ms=int((datetime.now() - start_time).total_seconds() * 1000)
                )
            except sr.RequestError as e:
                return VoiceResult(
                    success=False,
                    error=f"Speech recognition service error: {str(e)}",
                    language=language,
                    processing_time_ms=int((datetime.now() - start_time).total_seconds() * 1000)
                )
                
        except Exception as e:
            logger.error(f"Voice command listening failed: {str(e)}")
            return VoiceResult(
                success=False,
                error=str(e),
                language=language or self.default_language
            )
    
    async def speak_text(
        self,
        text: str,
        language: str = None,
        voice_speed: int = None,
        voice_volume: float = None
    ) -> VoiceResult:
        """Convert text to speech in specified language"""
        try:
            start_time = datetime.now()
            language = language or self.default_language
            
            if not VOICE_AVAILABLE:
                # Simulation mode
                return await self._simulate_tts(text, language)
            
            # Configure voice parameters
            if voice_speed:
                self.tts_engine.setProperty('rate', voice_speed)
            if voice_volume:
                self.tts_engine.setProperty('volume', voice_volume)
            
            # Translate text if needed for non-English languages
            if language != 'english':
                text = await self._translate_for_tts(text, language)
            
            # Speak the text
            self.tts_engine.say(text)
            self.tts_engine.runAndWait()
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            return VoiceResult(
                success=True,
                text=text,
                language=language,
                processing_time_ms=processing_time
            )
            
        except Exception as e:
            logger.error(f"Text-to-speech failed: {str(e)}")
            return VoiceResult(
                success=False,
                error=str(e),
                language=language or self.default_language
            )
    
    async def process_verification_result_voice(
        self,
        verification_result: Dict[str, Any],
        language: str = None
    ) -> VoiceResult:
        """Convert verification result to spoken format"""
        try:
            language = language or self.default_language
            
            # Build spoken response based on verification result
            if verification_result.get('verified'):
                cert_info = verification_result.get('certificate', {})
                confidence = verification_result.get('verification', {}).get('confidence_score', 0)
                
                if language == 'hindi':
                    response_text = f"""
                    प्रमाणपत्र सत्यापित है। 
                    छात्र का नाम: {cert_info.get('student_name', 'अज्ञात')}
                    पाठ्यक्रम: {cert_info.get('course_name', 'अज्ञात')}
                    विश्वसनीयता स्कोर: {confidence * 100:.1f} प्रतिशत
                    """
                else:
                    response_text = f"""
                    Certificate is verified.
                    Student Name: {cert_info.get('student_name', 'Unknown')}
                    Course: {cert_info.get('course_name', 'Unknown')}
                    Confidence Score: {confidence * 100:.1f} percent
                    """
                
                # Check for fraud indicators
                fraud_indicators = verification_result.get('verification', {}).get('fraud_indicators', [])
                if fraud_indicators:
                    if language == 'hindi':
                        response_text += f"चेतावनी: संदिग्ध गतिविधि पाई गई। कृपया मैन्युअल सत्यापन करें।"
                    else:
                        response_text += f"Warning: Suspicious activity detected. Please verify manually."
                        
            else:
                error = verification_result.get('error', 'Verification failed')
                if language == 'hindi':
                    response_text = f"प्रमाणपत्र सत्यापन असफल। कारण: {error}"
                else:
                    response_text = f"Certificate verification failed. Reason: {error}"
            
            # Speak the result
            return await self.speak_text(response_text.strip(), language)
            
        except Exception as e:
            logger.error(f"Voice result processing failed: {str(e)}")
            return VoiceResult(
                success=False,
                error=str(e),
                language=language or self.default_language
            )
    
    async def get_voice_help(self, language: str = None) -> VoiceResult:
        """Provide voice help and available commands"""
        try:
            language = language or self.default_language
            
            if language == 'hindi':
                help_text = """
                आप निम्नलिखित वॉयस कमांड का उपयोग कर सकते हैं:
                1. प्रमाणपत्र सत्यापित करें - प्रमाणपत्र की जांच के लिए
                2. प्रमाणपत्र अपलोड करें - नया प्रमाणपत्र अपलोड करने के लिए
                3. प्रमाणपत्र खोजें - प्रमाणपत्र खोजने के लिए
                4. डैशबोर्ड खोलें - मुख्य डैशबोर्ड पर जाने के लिए
                5. भाषा बदलें - भाषा बदलने के लिए
                6. परिणाम पढ़ें - परिणाम सुनने के लिए
                """
            else:
                help_text = """
                You can use the following voice commands:
                1. Verify Certificate - to check certificate authenticity
                2. Upload Certificate - to submit a new certificate
                3. Search Certificate - to find existing certificates
                4. Go to Dashboard - to navigate to main dashboard
                5. Switch Language - to change interface language
                6. Read Result - to hear verification results
                7. Start Demo - to begin fraud detection demonstration
                """
            
            return await self.speak_text(help_text.strip(), language)
            
        except Exception as e:
            logger.error(f"Voice help failed: {str(e)}")
            return VoiceResult(
                success=False,
                error=str(e),
                language=language or self.default_language
            )
    
    async def start_continuous_listening(
        self,
        language: str = None,
        callback_function=None
    ) -> bool:
        """Start continuous voice command listening"""
        try:
            language = language or self.default_language
            self.is_listening = True
            
            logger.info(f"Starting continuous listening in {language}")
            
            while self.is_listening:
                try:
                    # Listen for wake word or command
                    result = await self.listen_for_command(language, timeout=1)
                    
                    if result.success and result.command_type:
                        # Execute callback if provided
                        if callback_function:
                            await callback_function(result)
                        
                        # Add to command history
                        self.command_history.append({
                            'timestamp': datetime.now().isoformat(),
                            'command': result.text,
                            'action': result.command_type,
                            'language': language,
                            'confidence': result.confidence
                        })
                        
                        # Keep only last 50 commands
                        if len(self.command_history) > 50:
                            self.command_history = self.command_history[-50:]
                    
                    # Small delay to prevent excessive CPU usage
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    logger.error(f"Continuous listening error: {str(e)}")
                    await asyncio.sleep(1)
            
            return True
            
        except Exception as e:
            logger.error(f"Continuous listening failed: {str(e)}")
            return False
    
    def stop_listening(self):
        """Stop continuous voice command listening"""
        self.is_listening = False
        logger.info("Voice listening stopped")
    
    def get_command_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent voice command history"""
        return self.command_history[-limit:] if self.command_history else []
    
    def get_supported_languages(self) -> Dict[str, Dict[str, str]]:
        """Get list of supported languages for voice processing"""
        return self.SUPPORTED_LANGUAGES
    
    # Helper methods
    
    async def _process_voice_command(self, text: str, language: str) -> Dict[str, Any]:
        """Process recognized voice text and extract command"""
        try:
            text_lower = text.lower().strip()
            
            # Check Hindi commands first
            if language == 'hindi':
                for hindi_cmd, action in self.HINDI_COMMANDS.items():
                    if hindi_cmd in text_lower:
                        return {
                            'action': action,
                            'confidence': 0.9,
                            'parameters': self._extract_parameters(text, action)
                        }
            
            # Check English/transliterated commands
            for cmd_id, cmd_def in self.VOICE_COMMANDS.items():
                if re.search(cmd_def.command, text_lower, re.IGNORECASE):
                    return {
                        'action': cmd_def.action,
                        'confidence': cmd_def.confidence_threshold,
                        'parameters': self._extract_parameters(text, cmd_def.action)
                    }
            
            # If no specific command found, try general search
            return {
                'action': 'general_query',
                'confidence': 0.5,
                'parameters': {'query': text}
            }
            
        except Exception as e:
            logger.error(f"Command processing failed: {str(e)}")
            return {'action': 'unknown', 'confidence': 0.0}
    
    def _extract_parameters(self, text: str, action: str) -> Dict[str, Any]:
        """Extract parameters from voice command text"""
        try:
            parameters = {}
            text_lower = text.lower()
            
            # Extract certificate number patterns
            cert_pattern = r'(?:certificate|cert)?\s*(?:number|no\.?|#)?\s*([a-zA-Z0-9-]+)'
            cert_match = re.search(cert_pattern, text, re.IGNORECASE)
            if cert_match:
                parameters['certificate_number'] = cert_match.group(1)
            
            # Extract student name patterns
            name_pattern = r'(?:for|by|student|name)\s+([a-zA-Z\s]+?)(?:\s|$)'
            name_match = re.search(name_pattern, text, re.IGNORECASE)
            if name_match:
                parameters['student_name'] = name_match.group(1).strip()
            
            # Extract language switching
            if 'switch' in text_lower or 'change' in text_lower:
                for lang in self.SUPPORTED_LANGUAGES.keys():
                    if lang in text_lower:
                        parameters['language'] = lang
                        break
            
            return parameters
            
        except Exception as e:
            logger.error(f"Parameter extraction failed: {str(e)}")
            return {}
    
    async def _translate_for_tts(self, text: str, target_language: str) -> str:
        """Translate text for TTS in target language (simplified for demo)"""
        try:
            # Basic translation patterns for common phrases
            translations = {
                'hindi': {
                    'Certificate is verified': 'प्रमाणपत्र सत्यापित है',
                    'Certificate verification failed': 'प्रमाणपत्र सत्यापन असफल',
                    'Student Name': 'छात्र का नाम',
                    'Course': 'पाठ्यक्रम',
                    'Confidence Score': 'विश्वसनीयता स्कोर',
                    'Warning': 'चेतावनी',
                    'Unknown': 'अज्ञात'
                }
            }
            
            if target_language in translations:
                for english, translated in translations[target_language].items():
                    text = text.replace(english, translated)
            
            return text
            
        except Exception as e:
            logger.error(f"Translation failed: {str(e)}")
            return text
    
    async def _simulate_voice_command(self, language: str) -> VoiceResult:
        """Simulate voice command for demo purposes"""
        try:
            import random
            await asyncio.sleep(1)  # Simulate processing time
            
            # Sample voice commands for simulation
            demo_commands = {
                'english': [
                    {'text': 'verify certificate', 'action': 'verify_certificate', 'confidence': 0.9},
                    {'text': 'upload certificate', 'action': 'upload_certificate', 'confidence': 0.85},
                    {'text': 'go to dashboard', 'action': 'navigate', 'confidence': 0.95},
                    {'text': 'start fraud demo', 'action': 'fraud_demo', 'confidence': 0.8}
                ],
                'hindi': [
                    {'text': 'प्रमाणपत्र सत्यापित करें', 'action': 'verify_certificate', 'confidence': 0.9},
                    {'text': 'डैशबोर्ड खोलें', 'action': 'navigate', 'confidence': 0.95},
                    {'text': 'सहायता', 'action': 'help', 'confidence': 0.85}
                ]
            }
            
            commands = demo_commands.get(language, demo_commands['english'])
            selected_command = random.choice(commands)
            
            return VoiceResult(
                success=True,
                text=selected_command['text'],
                confidence=selected_command['confidence'],
                language=language,
                command_type=selected_command['action'],
                processing_time_ms=random.randint(800, 1500),
                audio_duration_ms=random.randint(2000, 5000)
            )
            
        except Exception as e:
            return VoiceResult(
                success=False,
                error=str(e),
                language=language
            )
    
    async def _simulate_tts(self, text: str, language: str) -> VoiceResult:
        """Simulate text-to-speech for demo purposes"""
        try:
            # Simulate TTS processing time based on text length
            processing_time = len(text) * 50  # 50ms per character
            await asyncio.sleep(processing_time / 1000)
            
            logger.info(f"[TTS Simulation] Speaking in {language}: {text[:50]}...")
            
            return VoiceResult(
                success=True,
                text=text,
                language=language,
                processing_time_ms=processing_time
            )
            
        except Exception as e:
            return VoiceResult(
                success=False,
                error=str(e),
                language=language
            )

# Global voice processor instance
voice_processor = VoiceProcessor()
