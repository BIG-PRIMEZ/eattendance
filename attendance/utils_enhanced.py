"""
Enhanced Face Recognition Utilities for Django Attendance System
Optimized for 90%+ accuracy through multiple improvements
"""

import face_recognition
import cv2
import numpy as np
import json
import logging
from io import BytesIO
from PIL import Image, ImageEnhance, ImageFilter
from django.conf import settings
from django.core.files.storage import default_storage
from typing import List, Dict, Optional, Tuple, Any
import pickle
from sklearn.preprocessing import normalize
from sklearn.metrics.pairwise import cosine_similarity
import mediapipe as mp  #Install mediapipe for full functionality
import base64

logger = logging.getLogger(__name__)


class EnhancedImageProcessor:
    """Advanced image processing for optimal face recognition"""
    
    def __init__(self):
        self.supported_formats = ['JPEG', 'JPG', 'PNG', 'BMP']
        self.optimal_image_size = (800, 600)
        self.min_face_size = (100, 100)
        self.max_image_size = getattr(settings, 'MAX_FACE_IMAGE_SIZE', (800, 600))
        self.min_image_size = getattr(settings, 'MIN_FACE_IMAGE_SIZE', (100, 100))
        
        # Initialize MediaPipe face detection for better preprocessing
        self.mp_face_detection = mp.solutions.face_detection
        self.mp_drawing = mp.solutions.drawing_utils
        self.face_detection = self.mp_face_detection.FaceDetection(
            model_selection=1,  # 0 for close faces, 1 for far faces
            min_detection_confidence=0.5
        )
    
    def preprocess_image_for_recognition(self, image: np.ndarray) -> List[np.ndarray]:
        """
        Advanced preprocessing to generate multiple enhanced versions of the image
        Returns list of processed images for better recognition accuracy
        """
        processed_images = []
        
        try:
            # Original image (baseline)
            processed_images.append(image)
            
            # Enhanced contrast version
            enhanced_contrast = self._enhance_contrast(image)
            processed_images.append(enhanced_contrast)
            
            # Histogram equalized version
            hist_eq = self._histogram_equalization(image)
            processed_images.append(hist_eq)
            
            # Denoised version
            denoised = self._denoise_image(image)
            processed_images.append(denoised)
            
            # Gamma corrected versions
            gamma_bright = self._gamma_correction(image, 1.2)
            gamma_dark = self._gamma_correction(image, 0.8)
            processed_images.extend([gamma_bright, gamma_dark])
            
            # Face-aligned version if face detected
            aligned_face = self._align_face(image)
            if aligned_face is not None:
                processed_images.append(aligned_face)
                
        except Exception as e:
            logger.warning(f"Image preprocessing failed: {str(e)}")
            
        return processed_images
    
    def _enhance_contrast(self, image: np.ndarray) -> np.ndarray:
        """Enhance image contrast using CLAHE"""
        try:
            # Convert to LAB color space
            lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
            l, a, b = cv2.split(lab)
            
            # Apply CLAHE to L channel
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            l = clahe.apply(l)
            
            # Merge channels and convert back
            lab = cv2.merge([l, a, b])
            enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
            
            return enhanced
        except:
            return image
    
    def _histogram_equalization(self, image: np.ndarray) -> np.ndarray:
        """Apply adaptive histogram equalization"""
        try:
            # Convert to YUV and equalize Y channel
            yuv = cv2.cvtColor(image, cv2.COLOR_RGB2YUV)
            yuv[:,:,0] = cv2.equalizeHist(yuv[:,:,0])
            equalized = cv2.cvtColor(yuv, cv2.COLOR_YUV2RGB)
            
            return equalized
        except:
            return image
    
    def _denoise_image(self, image: np.ndarray) -> np.ndarray:
        """Remove noise from image"""
        try:
            # Use bilateral filter to preserve edges while reducing noise
            denoised = cv2.bilateralFilter(image, 9, 75, 75)
            return denoised
        except:
            return image
    
    def _gamma_correction(self, image: np.ndarray, gamma: float) -> np.ndarray:
        """Apply gamma correction for lighting adjustment"""
        try:
            # Build lookup table
            inv_gamma = 1.0 / gamma
            table = np.array([((i / 255.0) ** inv_gamma) * 255
                             for i in np.arange(0, 256)]).astype("uint8")
            
            # Apply gamma correction
            corrected = cv2.LUT(image, table)
            return corrected
        except:
            return image
    
    def _align_face(self, image: np.ndarray) -> Optional[np.ndarray]:
        """Align face using facial landmarks"""
        try:
            # Detect face landmarks
            face_locations = face_recognition.face_locations(image, model="cnn")
            if not face_locations:
                return None
                
            face_landmarks = face_recognition.face_landmarks(image, face_locations)
            if not face_landmarks:
                return None
                
            # Get eye coordinates for alignment
            landmarks = face_landmarks[0]
            if 'left_eye' not in landmarks or 'right_eye' not in landmarks:
                return None
                
            left_eye = np.mean(landmarks['left_eye'], axis=0)
            right_eye = np.mean(landmarks['right_eye'], axis=0)
            
            # Calculate angle between eyes
            dy = right_eye[1] - left_eye[1]
            dx = right_eye[0] - left_eye[0]
            angle = np.degrees(np.arctan2(dy, dx))
            
            # Rotate image to align eyes horizontally
            h, w = image.shape[:2]
            center = (w // 2, h // 2)
            matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
            aligned = cv2.warpAffine(image, matrix, (w, h), flags=cv2.INTER_CUBIC)
            
            return aligned
            
        except Exception as e:
            logger.debug(f"Face alignment failed: {str(e)}")
            return None
   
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


class AdvancedFaceRecognitionService:
    """Enhanced face recognition with improved accuracy algorithms"""
    
    def __init__(self):
        # Improved parameters for higher accuracy
        self.tolerance = getattr(settings, 'FACE_RECOGNITION_TOLERANCE', 0.45)  # Stricter tolerance
        self.detection_model = getattr(settings, 'FACE_RECOGNITION_DETECTION_MODEL', 'cnn')  # CNN for accuracy
        self.encoding_model = 'large'  # Always use large model for best accuracy
        self.num_jitters = 15  # More jitters for better encoding
        self.min_confidence_threshold = 0.75  # Minimum confidence for acceptance
        
        self.image_processor = EnhancedImageProcessor()
        
        # Initialize face quality assessor
        self.quality_assessor = FaceQualityAssessor()
        
    def enroll_student_face_enhanced(self, student, image_file) -> Dict[str, Any]:
        """
        Enhanced face enrollment with quality assessment and multiple encodings
        """
        try:
            if not image_file:
                return {'success': False, 'message': 'No image file provided'}
            
            # Process and validate image
            image_array, pil_image = self.image_processor.process_uploaded_image(image_file)
            
            # Assess image quality
            quality_score = self.quality_assessor.assess_image_quality(image_array)
            if quality_score < 0.6:
                return {
                    'success': False, 
                    'message': f'Image quality too low ({quality_score:.1%}). Please use a clearer image.',
                    'quality_score': quality_score
                }
            
            # Generate multiple processed versions
            processed_images = self.image_processor.preprocess_image_for_recognition(image_array)
            
            # Extract encodings from all processed versions
            all_encodings = []
            for img in processed_images:
                encodings = self._extract_face_encodings_enhanced(img)
                all_encodings.extend(encodings)
            
            if not all_encodings:
                return {'success': False, 'message': 'No face detected in any processed version'}
            
            # Select best encodings using quality metrics
            best_encodings = self._select_best_encodings(all_encodings, max_encodings=5)
            
            # Save enhanced face data
            self._save_enhanced_face_data(student, best_encodings, image_file, quality_score)
            
            logger.info(f"Enhanced face enrollment successful for student {student.id}")
            return {
                'success': True, 
                'message': 'Face enrolled successfully with enhanced accuracy',
                'quality_score': quality_score,
                'encodings_count': len(best_encodings)
            }
            
        except Exception as e:
            logger.error(f"Enhanced face enrollment failed for student {student.id}: {str(e)}")
            return {'success': False, 'message': f'Enrollment failed: {str(e)}'}
    
    def recognize_faces_enhanced(self, test_image: np.ndarray, students) -> Dict[str, Any]:
        """
        Enhanced face recognition with multiple algorithms and voting
        """
        try:
            # Generate multiple processed versions of test image
            processed_images = self.image_processor.preprocess_image_for_recognition(test_image)
            
            # Extract encodings from all versions
            test_encodings = []
            for img in processed_images:
                encodings = self._extract_face_encodings_enhanced(img)
                test_encodings.extend(encodings)
            
            if not test_encodings:
                return {
                    'success': False,
                    'message': 'No face detected in image',
                    'recognized_students': []
                }
            
            # Perform recognition with each encoding
            recognition_results = []
            
            for test_encoding in test_encodings:
                # Method 1: Standard Euclidean distance
                euclidean_result = self._recognize_euclidean(test_encoding, students)
                if euclidean_result:
                    recognition_results.append({**euclidean_result, 'method': 'euclidean'})
                
                # Method 2: Cosine similarity
                cosine_result = self._recognize_cosine(test_encoding, students)
                if cosine_result:
                    recognition_results.append({**cosine_result, 'method': 'cosine'})
                
                # Method 3: Weighted combination
                weighted_result = self._recognize_weighted(test_encoding, students)
                if weighted_result:
                    recognition_results.append({**weighted_result, 'method': 'weighted'})
            
            # Apply ensemble voting to determine final result
            final_results = self._ensemble_voting(recognition_results)
            
            return {
                'success': len(final_results) > 0,
                'recognized_students': final_results,
                'message': f'{len(final_results)} student(s) recognized with high confidence'
            }
            
        except Exception as e:
            logger.error(f"Enhanced face recognition failed: {str(e)}")
            return {
                'success': False,
                'message': f'Recognition failed: {str(e)}',
                'recognized_students': []
            }
    
    def _extract_face_encodings_enhanced(self, image: np.ndarray) -> List[np.ndarray]:
        """Extract face encodings with enhanced parameters"""
        try:
            # Use CNN model for better detection
            face_locations = face_recognition.face_locations(
                image, 
                model=self.detection_model,
                number_of_times_to_upsample=2  # Better detection of smaller faces
            )
            
            if not face_locations:
                return []
            
            # Filter faces by size (remove too small faces)
            valid_locations = []
            for location in face_locations:
                top, right, bottom, left = location
                face_height = bottom - top
                face_width = right - left
                if face_height >= 50 and face_width >= 50:  # Minimum face size
                    valid_locations.append(location)
            
            if not valid_locations:
                return []
            
            # Extract encodings with enhanced parameters
            encodings = face_recognition.face_encodings(
                image,
                valid_locations,
                num_jitters=self.num_jitters,
                model=self.encoding_model
            )
            
            return encodings
            
        except Exception as e:
            logger.error(f"Enhanced encoding extraction failed: {str(e)}")
            return []
    
    def _recognize_euclidean(self, test_encoding: np.ndarray, students) -> Optional[Dict]:
        """Recognition using standard Euclidean distance"""
        best_match = None
        best_distance = float('inf')
        
        for student in students:
            distances = self._calculate_all_distances(test_encoding, student)
            if distances:
                min_distance = min(distances)
                if min_distance < self.tolerance and min_distance < best_distance:
                    confidence = max(0, (1 - min_distance / self.tolerance) * 100)
                    if confidence >= self.min_confidence_threshold:
                        best_match = {
                            'student': student,
                            'confidence': round(confidence, 2),
                            'distance': min_distance
                        }
                        best_distance = min_distance
        
        return best_match
    
    def _recognize_cosine(self, test_encoding: np.ndarray, students) -> Optional[Dict]:
        """Recognition using cosine similarity"""
        best_match = None
        best_similarity = -1
        
        # Normalize test encoding
        test_normalized = normalize([test_encoding])[0]
        
        for student in students:
            similarities = self._calculate_cosine_similarities(test_normalized, student)
            if similarities:
                max_similarity = max(similarities)
                if max_similarity > best_similarity:
                    # Convert similarity to confidence percentage
                    confidence = max_similarity * 100
                    if confidence >= self.min_confidence_threshold:
                        best_match = {
                            'student': student,
                            'confidence': round(confidence, 2),
                            'similarity': max_similarity
                        }
                        best_similarity = max_similarity
        
        return best_match
    
    def _recognize_weighted(self, test_encoding: np.ndarray, students) -> Optional[Dict]:
        """Recognition using weighted combination of multiple metrics"""
        best_match = None
        best_score = -1
        
        test_normalized = normalize([test_encoding])[0]
        
        for student in students:
            # Get both distance and similarity metrics
            distances = self._calculate_all_distances(test_encoding, student)
            similarities = self._calculate_cosine_similarities(test_normalized, student)
            
            if distances and similarities:
                # Combine metrics with weights
                min_distance = min(distances)
                max_similarity = max(similarities)
                
                # Convert distance to similarity (invert and normalize)
                distance_similarity = max(0, 1 - min_distance / self.tolerance)
                
                # Weighted combination (favor cosine similarity slightly)
                combined_score = (0.4 * distance_similarity + 0.6 * max_similarity)
                confidence = combined_score * 100
                
                if confidence >= self.min_confidence_threshold and combined_score > best_score:
                    best_match = {
                        'student': student,
                        'confidence': round(confidence, 2),
                        'combined_score': combined_score
                    }
                    best_score = combined_score
        
        return best_match
    
    def _ensemble_voting(self, recognition_results: List[Dict]) -> List[Dict]:
        """Apply ensemble voting to combine results from multiple methods"""
        if not recognition_results:
            return []
        
        # Group results by student
        student_votes = {}
        
        for result in recognition_results:
            student_id = result['student'].id
            if student_id not in student_votes:
                student_votes[student_id] = {
                    'student': result['student'],
                    'votes': [],
                    'total_confidence': 0,
                    'method_count': 0
                }
            
            student_votes[student_id]['votes'].append(result)
            student_votes[student_id]['total_confidence'] += result['confidence']
            student_votes[student_id]['method_count'] += 1
        
        # Calculate final scores and filter
        final_results = []
        
        for student_id, vote_data in student_votes.items():
            # Require consensus from multiple methods
            if vote_data['method_count'] >= 2:  # At least 2 methods agree
                avg_confidence = vote_data['total_confidence'] / vote_data['method_count']
                
                # Additional boost for unanimous agreement
                if vote_data['method_count'] >= 3:
                    avg_confidence = min(99.9, avg_confidence * 1.1)
                
                if avg_confidence >= self.min_confidence_threshold:
                    final_results.append({
                        'student': vote_data['student'],
                        'student_name': vote_data['student'].get_full_name(),
                        'matric_number': vote_data['student'].matric_number,
                        'confidence': round(avg_confidence, 2),
                        'method_agreement': vote_data['method_count']
                    })
        
        # Sort by confidence (highest first)
        final_results.sort(key=lambda x: x['confidence'], reverse=True)
        
        return final_results
    
    def _calculate_all_distances(self, test_encoding: np.ndarray, student) -> List[float]:
        """Calculate distances to all stored encodings for a student"""
        distances = []
        
        # Primary encoding
        primary_encoding = student.get_face_encoding()
        if primary_encoding is not None:
            distance = face_recognition.face_distance([primary_encoding], test_encoding)[0]
            distances.append(distance)
        
        # Additional encodings
        try:
            if hasattr(student, 'additional_face_encodings') and student.additional_face_encodings:
                additional_encodings = json.loads(student.additional_face_encodings)
                for encoding_list in additional_encodings:
                    encoding = np.array(encoding_list)
                    distance = face_recognition.face_distance([encoding], test_encoding)[0]
                    distances.append(distance)
        except (json.JSONDecodeError, ValueError, TypeError):
            pass
        
        return distances
    
    def _calculate_cosine_similarities(self, test_encoding: np.ndarray, student) -> List[float]:
        """Calculate cosine similarities to all stored encodings for a student"""
        similarities = []
        
        # Primary encoding
        primary_encoding = student.get_face_encoding()
        if primary_encoding is not None:
            primary_normalized = normalize([primary_encoding])[0]
            similarity = cosine_similarity([test_encoding], [primary_normalized])[0][0]
            similarities.append(similarity)
        
        # Additional encodings
        try:
            if hasattr(student, 'additional_face_encodings') and student.additional_face_encodings:
                additional_encodings = json.loads(student.additional_face_encodings)
                for encoding_list in additional_encodings:
                    encoding = np.array(encoding_list)
                    encoding_normalized = normalize([encoding])[0]
                    similarity = cosine_similarity([test_encoding], [encoding_normalized])[0][0]
                    similarities.append(similarity)
        except (json.JSONDecodeError, ValueError, TypeError):
            pass
        
        return similarities
    
    def _select_best_encodings(self, encodings: List[np.ndarray], max_encodings: int = 5) -> List[np.ndarray]:
        """Select the best encodings based on quality metrics"""
        if len(encodings) <= max_encodings:
            return encodings
        
        # Calculate diversity scores to select diverse but high-quality encodings
        encoding_scores = []
        
        for i, encoding in enumerate(encodings):
            # Calculate average distance to other encodings (diversity score)
            diversity_score = 0
            for j, other_encoding in enumerate(encodings):
                if i != j:
                    distance = face_recognition.face_distance([encoding], other_encoding)[0]
                    diversity_score += distance
            
            diversity_score /= (len(encodings) - 1)
            encoding_scores.append((i, diversity_score))
        
        # Sort by diversity and select top encodings
        encoding_scores.sort(key=lambda x: x[1], reverse=True)
        selected_indices = [score[0] for score in encoding_scores[:max_encodings]]
        
        return [encodings[i] for i in selected_indices]
    
    def _save_enhanced_face_data(self, student, encodings: List[np.ndarray], image_file, quality_score: float):
        """Save enhanced face data with multiple encodings"""
        if not encodings:
            return
        
        # Save primary encoding (best quality)
        primary_encoding = encodings[0]
        student.save_face_encoding(primary_encoding)
        
        # Save additional encodings
        if len(encodings) > 1:
            additional_encodings = [enc.tolist() for enc in encodings[1:]]
            if hasattr(student, 'additional_face_encodings'):
                student.additional_face_encodings = json.dumps(additional_encodings)
        
        # Save quality score
        if hasattr(student, 'face_quality_score'):
            student.face_quality_score = quality_score
        
        student.face_image = image_file
        student.face_enrolled = True
        student.save()


class FaceQualityAssessor:
    """Assess face image quality for enrollment"""
    
    def assess_image_quality(self, image: np.ndarray) -> float:
        """
        Assess overall image quality for face recognition
        Returns score between 0 and 1
        """
        try:
            # Individual quality metrics
            brightness_score = self._assess_brightness(image)
            contrast_score = self._assess_contrast(image)
            sharpness_score = self._assess_sharpness(image)
            face_size_score = self._assess_face_size(image)
            face_clarity_score = self._assess_face_clarity(image)
            
            # Weighted combination
            weights = {
                'brightness': 0.15,
                'contrast': 0.20,
                'sharpness': 0.25,
                'face_size': 0.20,
                'face_clarity': 0.20
            }
            
            total_score = (
                weights['brightness'] * brightness_score +
                weights['contrast'] * contrast_score +
                weights['sharpness'] * sharpness_score +
                weights['face_size'] * face_size_score +
                weights['face_clarity'] * face_clarity_score
            )
            
            return max(0, min(1, total_score))
            
        except Exception as e:
            logger.warning(f"Quality assessment failed: {str(e)}")
            return 0.5  # Default moderate score
    
    def _assess_brightness(self, image: np.ndarray) -> float:
        """Assess image brightness"""
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            mean_brightness = np.mean(gray)
            
            # Optimal brightness range: 80-180
            if 80 <= mean_brightness <= 180:
                return 1.0
            elif mean_brightness < 80:
                return max(0, mean_brightness / 80)
            else:  # > 180
                return max(0, (255 - mean_brightness) / 75)
        except:
            return 0.5
    
    def _assess_contrast(self, image: np.ndarray) -> float:
        """Assess image contrast"""
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            contrast = np.std(gray)
            
            # Good contrast > 40
            return min(1.0, contrast / 60)
        except:
            return 0.5
    
    def _assess_sharpness(self, image: np.ndarray) -> float:
        """Assess image sharpness using Laplacian variance"""
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            
            # Good sharpness > 100
            return min(1.0, laplacian_var / 200)
        except:
            return 0.5
    
    def _assess_face_size(self, image: np.ndarray) -> float:
        """Assess if face is appropriately sized"""
        try:
            face_locations = face_recognition.face_locations(image)
            if not face_locations:
                return 0.0
            
            # Get largest face
            largest_face = max(face_locations, key=lambda loc: (loc[2] - loc[0]) * (loc[1] - loc[3]))
            top, right, bottom, left = largest_face
            
            face_height = bottom - top
            face_width = right - left
            image_height, image_width = image.shape[:2]
            
            # Face should occupy 20-60% of image area
            face_area_ratio = (face_height * face_width) / (image_height * image_width)
            
            if 0.2 <= face_area_ratio <= 0.6:
                return 1.0
            elif face_area_ratio < 0.2:
                return face_area_ratio / 0.2
            else:  # > 0.6
                return max(0, (1.0 - face_area_ratio) / 0.4)
        except:
            return 0.3
    
    def _assess_face_clarity(self, image: np.ndarray) -> float:
        """Assess face region clarity specifically"""
        try:
            face_locations = face_recognition.face_locations(image)
            if not face_locations:
                return 0.0
            
            # Extract face region
            top, right, bottom, left = face_locations[0]
            face_region = image[top:bottom, left:right]
            
            if face_region.size == 0:
                return 0.0
            
            # Convert to grayscale and assess sharpness
            gray_face = cv2.cvtColor(face_region, cv2.COLOR_RGB2GRAY)
            face_sharpness = cv2.Laplacian(gray_face, cv2.CV_64F).var()
            
            return min(1.0, face_sharpness / 150)
        except:
            return 0.4


# Enhanced settings for optimal performance
ENHANCED_FACE_RECOGNITION_SETTINGS = {
    'FACE_RECOGNITION_TOLERANCE': 0.45,  # Stricter tolerance
    'FACE_RECOGNITION_DETECTION_MODEL': 'cnn',  # Better accuracy
    'FACE_ENCODING_MODEL': 'large',  # Best quality
    'FACE_RECOGNITION_NUM_JITTERS': 15,  # More variations
    'MIN_CONFIDENCE_THRESHOLD': 75,  # Minimum confidence percentage
    'MAX_FACE_ENCODINGS_PER_STUDENT': 5,  # Multiple encodings per student
    'IMAGE_QUALITY_THRESHOLD': 0.6,  # Minimum quality for enrollment
    'ENSEMBLE_VOTING_THRESHOLD': 2,  # Minimum methods that must agree
}