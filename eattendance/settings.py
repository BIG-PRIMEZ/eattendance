import os
from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'fQBSW_RhDYxyBC6%ag#$Fz4u13gBX%kSbX714yNHTlskAyrzuq'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1']

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'attendance',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'eattendance.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'eattendance.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Custom User Model
AUTH_USER_MODEL = 'attendance.Lecturer'

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Lagos'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [
    BASE_DIR / 'attendance' / 'static',
]
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media files (uploaded files)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Ensure media directories exist
import os
os.makedirs(MEDIA_ROOT / 'student_faces', exist_ok=True)

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Login URLs
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'login'

# Messages Framework
from django.contrib.messages import constants as messages
MESSAGE_TAGS = {
    messages.DEBUG: 'alert-info',
    messages.INFO: 'alert-info',
    messages.SUCCESS: 'alert-success',
    messages.WARNING: 'alert-warning',
    messages.ERROR: 'alert-danger',
}

# File Upload Settings
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB

# Face Recognition Settings
FACE_RECOGNITION_TOLERANCE = 0.5  # Lower = more strict (0.4-0.6 range)
FACE_ENCODING_MODEL = 'large'     # Use 'large' for better accuracy
FACE_RECOGNITION_NUM_JITTERS = 10  # More jitters = better accuracy (1-100)
FACE_RECOGNITION_DETECTION_MODEL = 'hog'  # 'hog' is faster, 'cnn' is more accurate

# Enhanced Face Recognition Settings for 90%+ Accuracy
FACE_RECOGNITION_TOLERANCE = 0.45  # Stricter tolerance (default was 0.6)
FACE_RECOGNITION_DETECTION_MODEL = 'cnn'  # CNN model for better accuracy (slower but more accurate)
FACE_ENCODING_MODEL = 'large'  # Always use large model for best quality
FACE_RECOGNITION_NUM_JITTERS = 15  # More jitters for better encoding (default was 10)

# Quality Assessment Settings
MIN_CONFIDENCE_THRESHOLD = 75  # Minimum confidence percentage for acceptance
IMAGE_QUALITY_THRESHOLD = 0.6  # Minimum quality score for enrollment (0-1 scale)
MAX_FACE_ENCODINGS_PER_STUDENT = 5  # Store multiple encodings per student

# Image Processing Settings
MAX_FACE_IMAGE_SIZE = (1024, 768)  # Larger max size for better quality
MIN_FACE_IMAGE_SIZE = (200, 200)  # Larger minimum size
IMAGE_CONTRAST_ALPHA = 1.3  # Contrast enhancement factor
IMAGE_BRIGHTNESS_BETA = 15  # Brightness adjustment

# Enhanced Recognition Algorithm Settings
ENSEMBLE_VOTING_THRESHOLD = 2  # Minimum methods that must agree for recognition
USE_COSINE_SIMILARITY = True  # Enable cosine similarity algorithm
USE_WEIGHTED_COMBINATION = True  # Enable weighted algorithm combination
FACE_ALIGNMENT_ENABLED = True  # Enable face alignment preprocessing

# Quality Metrics Weights (must sum to 1.0)
QUALITY_WEIGHTS = {
    'brightness': 0.15,
    'contrast': 0.20,
    'sharpness': 0.25,
    'face_size': 0.20,
    'face_clarity': 0.20
}

# Recognition Performance Settings
FACE_DETECTION_UPSAMPLING = 2  # Better detection of smaller faces
ENABLE_IMAGE_ENHANCEMENTS = True  # Enable multiple image enhancement techniques
GENERATE_MULTIPLE_ENCODINGS = True  # Generate encodings from enhanced versions

# Logging Configuration for Face Recognition
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'logs' / 'face_recognition.log',
            'formatter': 'verbose',
        },
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
    },
    'loggers': {
        'attendance.utils': {
            'handlers': ['file', 'console'],
            'level': 'INFO',
            'propagate': True,
        },
        'attendance.views': {
            'handlers': ['file', 'console'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}

# Create logs directory if it doesn't exist
LOGS_DIR = BASE_DIR / 'logs'
os.makedirs(LOGS_DIR, exist_ok=True)

# Performance Monitoring
ENABLE_RECOGNITION_ANALYTICS = True  # Track recognition performance
ANALYTICS_RETENTION_DAYS = 90  # Keep analytics data for 90 days

# Cache Settings for Face Recognition
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'face-recognition-cache',
        'TIMEOUT': 300,  # 5 minutes
        'OPTIONS': {
            'MAX_ENTRIES': 1000,
        }
    }
}

# Additional Dependencies for Enhanced Recognition
REQUIRED_PACKAGES = [
    'face-recognition>=1.3.0',
    'opencv-python>=4.5.0',
    'mediapipe>=0.8.0',
    'scikit-learn>=1.0.0',
    'Pillow>=8.0.0',
    'numpy>=1.20.0',
]

# Security Settings for Face Data
FACE_DATA_ENCRYPTION = True  # Encrypt stored face encodings
FACE_DATA_BACKUP_ENABLED = True  # Enable automatic backups
FACE_DATA_RETENTION_DAYS = 365  # Keep face data for 1 year

# Development vs Production Settings
if DEBUG:
    # Development settings - faster but less accurate
    FACE_RECOGNITION_DETECTION_MODEL = 'hog'  # Faster for development
    FACE_RECOGNITION_NUM_JITTERS = 5  # Fewer jitters for speed
    MIN_CONFIDENCE_THRESHOLD = 70  # Lower threshold for testing
else:
    # Production settings - maximum accuracy
    FACE_RECOGNITION_DETECTION_MODEL = 'cnn'  # Best accuracy
    FACE_RECOGNITION_NUM_JITTERS = 20  # Maximum jitters
    MIN_CONFIDENCE_THRESHOLD = 80  # Higher threshold for production

# Model Performance Targets
ACCURACY_TARGETS = {
    'overall_recognition_rate': 0.90,  # 90% target
    'false_positive_rate': 0.02,  # Max 2% false positives
    'false_negative_rate': 0.08,  # Max 8% false negatives
    'avg_processing_time_ms': 2000,  # Max 2 seconds processing
}

# A/B Testing Configuration
AB_TESTING_ENABLED = True
AB_TEST_GROUPS = {
    'control': {
        'tolerance': 0.5,
        'model': 'hog',
        'jitters': 10,
        'weight': 0.3
    },
    'enhanced': {
        'tolerance': 0.45,
        'model': 'cnn',
        'jitters': 15,
        'weight': 0.7
    }
}

# Feature Flags
FEATURE_FLAGS = {
    'enhanced_preprocessing': True,
    'multi_algorithm_voting': True,
    'quality_assessment': True,
    'face_alignment': True,
    'auto_enhancement': True,
    'batch_processing': True,
    'real_time_feedback': True,
}

# Notification Settings for Recognition Events
RECOGNITION_NOTIFICATIONS = {
    'low_quality_enrollment': True,
    'failed_recognition_threshold': 5,  # Alert after 5 failed attempts
    'accuracy_drop_threshold': 0.05,  # Alert if accuracy drops by 5%
}

# Data Export Settings
EXPORT_INCLUDE_CONFIDENCE_SCORES = True
EXPORT_INCLUDE_QUALITY_METRICS = True
EXPORT_INCLUDE_RECOGNITION_METHODS = True

# Mobile Optimization
MOBILE_OPTIMIZATIONS = {
    'enable_camera_compression': True,
    'max_mobile_image_size': (640, 480),
    'mobile_quality_threshold': 0.5,  # Lower threshold for mobile
}

# Integration Settings
INTEGRATION_SETTINGS = {
    'enable_api_access': True,
    'api_rate_limit': '100/hour',
    'webhook_notifications': False,
    'external_validation': False,
}

print("Enhanced Face Recognition Settings Loaded")
print(f"Target Accuracy: {ACCURACY_TARGETS['overall_recognition_rate']*100}%")
print(f"Detection Model: {FACE_RECOGNITION_DETECTION_MODEL}")
print(f"Confidence Threshold: {MIN_CONFIDENCE_THRESHOLD}%")