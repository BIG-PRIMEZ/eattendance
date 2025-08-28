# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Django-based electronic attendance system with facial recognition capabilities. The system allows lecturers to take attendance using face recognition technology, manage courses and students, and generate attendance reports.

**Key Components:**
- **Backend**: Django 4.2.7 with SQLite database
- **Face Recognition**: Uses `face-recognition` library with OpenCV for computer vision
- **Authentication**: Custom user model (`Lecturer`) extending Django's `AbstractUser`
- **Main App**: `attendance` - contains all core functionality

## Development Commands

### Setup and Dependencies
```bash
# Install dependencies (requires virtual environment)
pip install -r requirements.txt

# Apply database migrations
python3 manage.py migrate

# Create superuser
python3 manage.py createsuperuser

# Run development server
python3 manage.py runserver
```

### Testing and Management
```bash
# Run tests
python3 manage.py test attendance

# Collect static files
python3 manage.py collectstatic

# Custom management commands
python3 manage.py improve_recognition --regenerate  # Regenerate face encodings with enhanced settings
python3 manage.py improve_recognition --test        # Test recognition quality for all students
```

## Architecture

### Core Models (`attendance/models.py`)
- **Lecturer**: Custom user model with additional fields (employee_id, department, phone_number)
- **Course**: Academic courses with level, semester, and lecturer assignments
- **Student**: Student records with face recognition fields (face_encoding, additional_face_encodings)
- **Session**: Class sessions with attendance tracking capabilities
- **Attendance**: Individual attendance records with confidence scores
- **FaceRecognitionLog**: Logging for face recognition attempts

### Key Features
- **Enhanced Face Recognition**: Configurable accuracy settings with CNN/HOG models
- **Multiple Face Encodings**: Stores primary + additional encodings per student for better accuracy
- **Quality Assessment**: Face quality scoring and confidence thresholds
- **Real-time Attendance**: Camera-based attendance taking during sessions
- **Comprehensive Logging**: Face recognition attempts and system events

### Configuration (`settings.py`)
The system has extensive face recognition configuration:
- **Accuracy Settings**: Tolerance levels, detection models (CNN/HOG), num_jitters
- **Quality Thresholds**: Minimum confidence (75%), quality scores (0.6)
- **Performance Tuning**: Different settings for development vs production
- **A/B Testing**: Built-in framework for testing recognition algorithms

### Face Recognition Service (`utils.py` & `utils_enhanced.py`)
- **ImageProcessor**: Handles image preprocessing and quality assessment
- **FaceRecognitionService**: Core recognition logic with multiple algorithms
- **AdvancedFaceRecognitionService**: Enhanced recognition with ensemble methods
- **FaceQualityAssessor**: Evaluates image quality for enrollment

### Media Files
- **Student faces**: Stored in `media/student_faces/`
- **Lecturer photos**: Stored in `media/lecturer_photos/`
- **Recognition attempts**: Logged in `media/recognition_attempts/`

### Templates Structure
- Base template: `attendance/templates/attendance/base.html`
- Dashboard and management views
- Face enrollment interfaces with real-time camera access

## Development Notes

### Face Recognition Dependencies
- Requires `dlib` compiled wheel (included in requirements.txt)
- OpenCV for computer vision operations
- Pillow for image processing
- Face-recognition library with models

### Settings Configuration
- **DEBUG=True** in development (uses HOG model for speed)
- **Production settings** automatically switch to CNN model for accuracy
- Time zone set to 'Africa/Lagos'
- Custom media directories auto-created

### Database
- Uses SQLite for development
- Custom AUTH_USER_MODEL points to `attendance.Lecturer`
- Migrations handle face recognition field additions

### Security Considerations
- SECRET_KEY exposed in settings (should use environment variables in production)
- Face data encryption enabled via FACE_DATA_ENCRYPTION setting
- File upload size limits set (10MB)

### Logging
- Configured logging to `logs/face_recognition.log`
- Console and file handlers for face recognition events
- Recognition analytics enabled with 90-day retention