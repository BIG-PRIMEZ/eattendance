"""
Utility classes for face recognition and image processing
in the Django attendance system.
"""

import face_recognition
import cv2
import numpy as np
import base64
import json
import os
import logging
from io import BytesIO
from PIL import Image, ImageEnhance
from django.conf import settings
from django.core.files.storage import default_storage
from typing import List, Dict, Optional, Tuple, Any

logger = logging.getLogger(__name__)


class ImageProcessor:
    """Handle image processing operations for face recognition."""
    
    def __init__(self):
        self.supported_formats = ['JPEG', 'JPG', 'PNG', 'BMP']
        self.max_image_size = getattr(settings, 'MAX_FACE_IMAGE_SIZE', (800, 600))
        self.min_image_size = getattr(settings, 'MIN_FACE_IMAGE_SIZE', (100, 100))
    
    def decode_base64_image(self, image_data: str) -> np.ndarray:
        """
        Decode base64 image data to numpy array.
        
        Args:
            image_data: Base64 encoded image string
            
        Returns:
            numpy array representation of the image
            
        Raises:
            ValueError: If image data is invalid
        """
        try:
            # Remove data URL prefix if present
            if ',' in image_data:
                image_data = image_data.split(',')[1]
            
            # Decode base64
            image_bytes = base64.b64decode(image_data)
            
            # Convert to PIL Image
            pil_image = Image.open(BytesIO(image_bytes))
            
            # Validate and process
            processed_image = self._validate_and_process_image(pil_image)
            
            # Convert to numpy array
            return np.array(processed_image)
            
        except Exception as e:
            logger.error(f"Error decoding base64 image: {str(e)}")
            raise ValueError(f"Invalid image data: {str(e)}")
    
    def process_uploaded_image(self, image_file) -> Tuple[np.ndarray, Image.Image]:
        """
        Process uploaded image file.
        
        Args:
            image_file: Django uploaded file object
            
        Returns:
            Tuple of (numpy_array, PIL_Image)
            
        Raises:
            ValueError: If image is invalid or processing fails
        """
        try:
            # Open and validate image
            pil_image = Image.open(image_file)
            processed_image = self._validate_and_process_image(pil_image)
            
            # Convert to numpy array
            image_array = np.array(processed_image)
            
            return image_array, processed_image
            
        except Exception as e:
            logger.error(f"Error processing uploaded image: {str(e)}")
            raise ValueError(f"Invalid image file: {str(e)}")
    
    def _validate_and_process_image(self, image: Image.Image) -> Image.Image:
        """
        Validate and process PIL image.
        
        Args:
            image: PIL Image object
            
        Returns:
            Processed PIL Image
            
        Raises:
            ValueError: If image validation fails
        """
        # Check format
        if image.format not in self.supported_formats:
            raise ValueError(f"Unsupported image format: {image.format}")
        
        # Convert to RGB if necessary
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Check size constraints
        width, height = image.size
        min_w, min_h = self.min_image_size
        max_w, max_h = self.max_image_size
        
        if width < min_w or height < min_h:
            raise ValueError(f"Image too small. Minimum size: {min_w}x{min_h}")
        
        # Resize if too large
        if width > max_w or height > max_h:
            image.thumbnail(self.max_image_size, Image.Resampling.LANCZOS)
        
        # Enhance image quality
        enhanced_image = self._enhance_image_quality(image)
        
        return enhanced_image
    
    def _enhance_image_quality(self, image: Image.Image) -> Image.Image:
        """
        Enhance image quality for better face recognition.
        
        Args:
            image: PIL Image object
            
        Returns:
            Enhanced PIL Image
        """
        try:
            # Convert to numpy array for OpenCV processing
            image_array = np.array(image)
            
            # Apply OpenCV enhancements if available
            if self._is_opencv_available():
                enhanced_array = self._apply_opencv_enhancements(image_array)
                enhanced_image = Image.fromarray(enhanced_array)
            else:
                # Fallback to PIL enhancements
                enhanced_image = self._apply_pil_enhancements(image)
            
            return enhanced_image
            
        except Exception as e:
            logger.warning(f"Image enhancement failed, using original: {str(e)}")
            return image
    
    def _apply_opencv_enhancements(self, image_array: np.ndarray) -> np.ndarray:
        """Apply OpenCV-based image enhancements."""
        # Convert RGB to BGR for OpenCV
        image_bgr = cv2.cvtColor(image_array, cv2.COLOR_RGB2BGR)
        
        # Improve contrast and brightness
        alpha = getattr(settings, 'IMAGE_CONTRAST_ALPHA', 1.2)
        beta = getattr(settings, 'IMAGE_BRIGHTNESS_BETA', 10)
        enhanced = cv2.convertScaleAbs(image_bgr, alpha=alpha, beta=beta)
        
        # Reduce noise
        denoised = cv2.fastNlMeansDenoisingColored(enhanced, None, 10, 10, 7, 21)
        
        # Sharpen image
        kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
        sharpened = cv2.filter2D(denoised, -1, kernel)
        
        # Convert back to RGB
        enhanced_rgb = cv2.cvtColor(sharpened, cv2.COLOR_BGR2RGB)
        
        return enhanced_rgb
    
    def _apply_pil_enhancements(self, image: Image.Image) -> Image.Image:
        """Apply PIL-based image enhancements."""
        # Enhance contrast
        contrast_enhancer = ImageEnhance.Contrast(image)
        enhanced = contrast_enhancer.enhance(1.2)
        
        # Enhance brightness
        brightness_enhancer = ImageEnhance.Brightness(enhanced)
        enhanced = brightness_enhancer.enhance(1.1)
        
        # Enhance sharpness
        sharpness_enhancer = ImageEnhance.Sharpness(enhanced)
        enhanced = sharpness_enhancer.enhance(1.1)
        
        return enhanced
    
    def _is_opencv_available(self) -> bool:
        """Check if OpenCV is available."""
        try:
            import cv2
            return True
        except ImportError:
            return False


class FaceRecognitionService:
    """Handle face recognition operations."""
    
    def __init__(self):
        self.tolerance = getattr(settings, 'FACE_RECOGNITION_TOLERANCE', 0.6)
        self.detection_model = getattr(settings, 'FACE_RECOGNITION_DETECTION_MODEL', 'hog')
        self.encoding_model = getattr(settings, 'FACE_ENCODING_MODEL', 'large')
        self.num_jitters = getattr(settings, 'FACE_RECOGNITION_NUM_JITTERS', 10)
        self.image_processor = ImageProcessor()
    
    def enroll_student_face(self, student, image_file) -> bool:
        """
        Enroll a student's face for recognition.
        
        Args:
            student: Student model instance
            image_file: Uploaded image file
            
        Returns:
            bool: True if enrollment successful, False otherwise
        """
        try:
            if not image_file:
                logger.warning(f"No image file provided for student {student.id}")
                return False
            
            # Process image
            image_array, pil_image = self.image_processor.process_uploaded_image(image_file)
            
            # Extract face encodings
            face_encodings = self._extract_face_encodings(image_array)
            
            if not face_encodings:
                logger.warning(f"No face detected in image for student {student.id}")
                return False
            
            # Save face data
            self._save_student_face_data(student, face_encodings, image_file)
            
            logger.info(f"Face enrolled successfully for student {student.id}")
            return True
            
        except Exception as e:
            logger.error(f"Face enrollment failed for student {student.id}: {str(e)}")
            return False
    
    def recognize_faces(self, test_encodings: List[np.ndarray], students) -> List[Dict[str, Any]]:
        """
        Recognize faces from test encodings against enrolled students.
        
        Args:
            test_encodings: List of face encodings to test
            students: QuerySet of students with enrolled faces
            
        Returns:
            List of recognized student data
        """
        recognized_students = []
        
        for test_encoding in test_encodings:
            best_match = self._find_best_match(test_encoding, students)
            
            if best_match:
                recognized_students.append(best_match)
        
        return recognized_students
    
    def test_recognition(self, student, test_image: np.ndarray) -> Dict[str, Any]:
        """
        Test face recognition for a specific student.
        
        Args:
            student: Student model instance
            test_image: Test image as numpy array
            
        Returns:
            Dictionary with test results
        """
        try:
            # Extract face encodings from test image
            face_encodings = self._extract_face_encodings(test_image)
            
            if not face_encodings:
                return {
                    'success': False,
                    'message': 'No face detected in image'
                }
            
            # Get student's known encoding
            known_encoding = student.get_face_encoding()
            if known_encoding is None:
                return {
                    'success': False,
                    'message': 'Student face encoding not found'
                }
            
            # Calculate distance and confidence
            test_encoding = face_encodings[0]
            distance = self._calculate_enhanced_distance(test_encoding, student)
            confidence = round((1 - distance) * 100, 2)
            
            # Check if match is within tolerance
            is_match = distance < self.tolerance
            
            return {
                'success': is_match,
                'confidence': confidence,
                'message': f'Recognition {"successful" if is_match else "failed"} with {confidence}% confidence'
            }
            
        except Exception as e:
            logger.error(f"Face recognition test failed: {str(e)}")
            return {
                'success': False,
                'message': f'Test failed: {str(e)}'
            }
    
    def delete_face_data(self, student) -> bool:
        """
        Delete all face data for a student.
        
        Args:
            student: Student model instance
            
        Returns:
            bool: True if deletion successful
        """
        try:
            # Delete face image file if exists
            if student.face_image:
                if default_storage.exists(student.face_image.name):
                    default_storage.delete(student.face_image.name)
            
            # Clear face data fields
            student.face_image = None
            student.face_encoding = None
            student.face_enrolled = False
            
            # Clear additional encodings if field exists
            if hasattr(student, 'additional_face_encodings'):
                student.additional_face_encodings = None
            
            student.save()
            
            logger.info(f"Face data deleted for student {student.id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete face data for student {student.id}: {str(e)}")
            return False
    
    def _extract_face_encodings(self, image: np.ndarray) -> List[np.ndarray]:
        """
        Extract face encodings from image.
        
        Args:
            image: Image as numpy array
            
        Returns:
            List of face encodings
        """
        try:
            # Detect face locations
            face_locations = face_recognition.face_locations(
                image,
                model=self.detection_model
            )
            
            if not face_locations:
                return []
            
            # Extract encodings
            face_encodings = face_recognition.face_encodings(
                image,
                face_locations,
                num_jitters=self.num_jitters,
                model=self.encoding_model
            )
            
            return face_encodings
            
        except Exception as e:
            logger.error(f"Error extracting face encodings: {str(e)}")
            return []
    
    def _find_best_match(self, test_encoding: np.ndarray, students) -> Optional[Dict[str, Any]]:
        """
        Find the best matching student for a test encoding.
        
        Args:
            test_encoding: Face encoding to match
            students: QuerySet of students to match against
            
        Returns:
            Dictionary with student and confidence, or None if no match
        """
        best_match = None
        best_distance = float('inf')
        
        for student in students:
            distance = self._calculate_enhanced_distance(test_encoding, student)
            
            if distance < self.tolerance and distance < best_distance:
                best_match = {
                    'student': student,
                    'confidence': round((1 - distance) * 100, 2),
                    'distance': distance
                }
                best_distance = distance
        
        return best_match
    
    def _calculate_enhanced_distance(self, test_encoding: np.ndarray, student) -> float:
        """
        Calculate enhanced face distance using multiple encodings.
        
        Args:
            test_encoding: Test face encoding
            student: Student model instance
            
        Returns:
            Minimum distance found
        """
        distances = []
        
        # Get primary encoding
        known_encoding = student.get_face_encoding()
        if known_encoding is not None:
            distance = face_recognition.face_distance([known_encoding], test_encoding)[0]
            distances.append(distance)
        
        # Get additional encodings if available
        try:
            if hasattr(student, 'additional_face_encodings') and student.additional_face_encodings:
                additional_encodings = json.loads(student.additional_face_encodings)
                for encoding_list in additional_encodings:
                    encoding = np.array(encoding_list)
                    distance = face_recognition.face_distance([encoding], test_encoding)[0]
                    distances.append(distance)
        except (json.JSONDecodeError, ValueError, TypeError):
            # If additional encodings are corrupted, ignore them
            pass
        
        # Return the best (lowest) distance
        return min(distances) if distances else float('inf')
    
    def _save_student_face_data(self, student, face_encodings: List[np.ndarray], image_file):
        """
        Save face data for a student.
        
        Args:
            student: Student model instance
            face_encodings: List of face encodings
            image_file: Original image file
        """
        if not face_encodings:
            return
        
        # Save primary encoding
        primary_encoding = face_encodings[0]
        student.save_face_encoding(primary_encoding)
        
        # Save additional encodings if multiple found
        if len(face_encodings) > 1:
            additional_encodings = [enc.tolist() for enc in face_encodings[1:]]
            if hasattr(student, 'additional_face_encodings'):
                student.additional_face_encodings = json.dumps(additional_encodings)
        
        # Save image file
        student.face_image = image_file
        student.face_enrolled = True
        
        # Generate multiple encodings for better accuracy
        self._generate_additional_encodings(student, np.array(Image.open(image_file)))
        
        student.save()
    
    def _generate_additional_encodings(self, student, image: np.ndarray):
        """
        Generate additional encodings using different parameters.
        
        Args:
            student: Student model instance
            image: Image as numpy array
        """
        try:
            additional_encodings = []
            
            # Try different detection models
            for model in ['hog', 'cnn']:
                try:
                    face_locations = face_recognition.face_locations(image, model=model)
                    if face_locations:
                        encodings = face_recognition.face_encodings(
                            image,
                            face_locations,
                            num_jitters=5,  # Fewer jitters for additional encodings
                            model=self.encoding_model
                        )
                        additional_encodings.extend(encodings)
                except Exception:
                    continue
            
            # Save additional encodings
            if additional_encodings and hasattr(student, 'additional_face_encodings'):
                existing_additional = []
                if student.additional_face_encodings:
                    try:
                        existing_additional = json.loads(student.additional_face_encodings)
                    except json.JSONDecodeError:
                        pass
                
                # Combine with new encodings
                all_additional = existing_additional + [enc.tolist() for enc in additional_encodings]
                
                # Limit total additional encodings to prevent bloat
                max_additional = getattr(settings, 'MAX_ADDITIONAL_FACE_ENCODINGS', 5)
                if len(all_additional) > max_additional:
                    all_additional = all_additional[:max_additional]
                
                student.additional_face_encodings = json.dumps(all_additional)
                
        except Exception as e:
            logger.warning(f"Failed to generate additional encodings for student {student.id}: {str(e)}")


class FaceRecognitionManager:
    """High-level manager for face recognition operations."""
    
    def __init__(self):
        self.face_service = FaceRecognitionService()
        self.image_processor = ImageProcessor()
    
    def bulk_enroll_faces(self, student_image_pairs: List[Tuple]) -> Dict[str, int]:
        """
        Enroll faces for multiple students in bulk.
        
        Args:
            student_image_pairs: List of (student, image_file) tuples
            
        Returns:
            Dictionary with success/failure counts
        """
        results = {
            'success': 0,
            'failed': 0,
            'errors': []
        }
        
        for student, image_file in student_image_pairs:
            try:
                if self.face_service.enroll_student_face(student, image_file):
                    results['success'] += 1
                else:
                    results['failed'] += 1
                    results['errors'].append(f"Failed to enroll {student.get_full_name()}")
            except Exception as e:
                results['failed'] += 1
                results['errors'].append(f"Error enrolling {student.get_full_name()}: {str(e)}")
        
        return results
    
    def validate_face_data_integrity(self, students) -> Dict[str, Any]:
        """
        Validate integrity of face data for students.
        
        Args:
            students: QuerySet of students to validate
            
        Returns:
            Dictionary with validation results
        """
        results = {
            'valid': 0,
            'invalid': 0,
            'missing_files': 0,
            'corrupted_encodings': 0,
            'issues': []
        }
        
        for student in students:
            if not student.face_enrolled:
                continue
                
            issues = []
            
            # Check if image file exists
            if student.face_image:
                if not default_storage.exists(student.face_image.name):
                    issues.append("Image file missing")
                    results['missing_files'] += 1
            else:
                issues.append("No image file")
            
            # Check if encoding is valid
            try:
                encoding = student.get_face_encoding()
                if encoding is None:
                    issues.append("No face encoding")
                    results['corrupted_encodings'] += 1
                elif len(encoding) != 128:  # Standard face_recognition encoding length
                    issues.append("Invalid encoding length")
                    results['corrupted_encodings'] += 1
            except Exception:
                issues.append("Corrupted encoding")
                results['corrupted_encodings'] += 1
            
            if issues:
                results['invalid'] += 1
                results['issues'].append({
                    'student': student,
                    'issues': issues
                })
            else:
                results['valid'] += 1
        
        return results