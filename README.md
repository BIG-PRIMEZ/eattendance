# Electronic Attendance System with Face Recognition

A Django-based electronic attendance system that uses advanced face recognition technology to automatically track student attendance. The system provides lecturers with an efficient way to manage courses, students, and attendance records through facial recognition.

## Features

### 🎯 Core Features
- **Face Recognition Attendance**: Automated attendance marking using computer vision
- **Course Management**: Create and manage academic courses with levels and semesters
- **Student Management**: Comprehensive student profiles with face enrollment
- **Session Management**: Schedule and conduct class sessions with real-time attendance
- **Reports & Analytics**: Generate attendance reports and recognition performance analytics

### 🚀 Advanced Face Recognition
- **Enhanced Accuracy**: CNN/HOG detection models with configurable tolerance levels
- **Multiple Encodings**: Store multiple face encodings per student for improved recognition
- **Quality Assessment**: Image quality scoring and confidence thresholds (90%+ target accuracy)
- **Real-time Processing**: Live camera integration for face capture and recognition
- **Ensemble Methods**: Multiple algorithm voting for better accuracy
- **Performance Monitoring**: Built-in analytics and A/B testing framework

### 📊 Management Features
- **Dashboard**: Comprehensive overview of courses, students, and attendance statistics
- **User Authentication**: Secure lecturer authentication with custom user model
- **Export Capabilities**: CSV export of attendance data with confidence scores
- **Logging System**: Comprehensive logging of recognition attempts and system events
- **Custom Commands**: Management commands for improving recognition quality

## Requirements

- Python 3.8+
- Django 4.2.7
- OpenCV 4.8+
- face-recognition 1.3.0
- dlib (pre-compiled wheel included)
- PIL/Pillow 10.1.0
- NumPy 1.26.0

## Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd eattendance
```

### 2. Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Set up the Database
```bash
python3 manage.py migrate
```

### 5. Create a Superuser
```bash
python3 manage.py createsuperuser
```

### 6. Run the Development Server
```bash
python3 manage.py runserver
```

The application will be available at `http://127.0.0.1:8000/`

## Usage

### Initial Setup

1. **Login** as the superuser at `/admin/` or `/login/`
2. **Create Courses** - Add academic courses with course codes, titles, and details
3. **Add Students** - Register students with personal information
4. **Enroll Student Faces** - Capture and enroll student faces for recognition
5. **Create Sessions** - Schedule class sessions for attendance tracking

### Taking Attendance

1. Navigate to the **Sessions** page
2. Select the session you want to take attendance for
3. Click **"Take Attendance"**
4. Use the camera interface to capture faces
5. The system will automatically recognize and mark attendance

### Managing Recognition Quality

```bash
# Test recognition quality for all enrolled students
python3 manage.py improve_recognition --test

# Regenerate face encodings with enhanced settings
python3 manage.py improve_recognition --regenerate
```

## Configuration

### Face Recognition Settings

The system includes comprehensive face recognition configuration in `settings.py`:

```python
# Basic settings
FACE_RECOGNITION_TOLERANCE = 0.45  # Stricter tolerance for higher accuracy
FACE_RECOGNITION_DETECTION_MODEL = 'cnn'  # CNN for accuracy, HOG for speed
FACE_ENCODING_MODEL = 'large'  # Always use large model for best quality
FACE_RECOGNITION_NUM_JITTERS = 15  # More jitters for better encoding

# Quality thresholds
MIN_CONFIDENCE_THRESHOLD = 75  # Minimum confidence percentage
IMAGE_QUALITY_THRESHOLD = 0.6  # Minimum quality score for enrollment
MAX_FACE_ENCODINGS_PER_STUDENT = 5  # Store multiple encodings per student
```

### Performance Targets
- Overall Recognition Rate: 90%+
- False Positive Rate: <2%
- False Negative Rate: <8%
- Processing Time: <2 seconds per recognition

## Project Structure

```
eattendance/
├── attendance/                 # Main Django app
│   ├── management/
│   │   └── commands/
│   │       └── improve_recognition.py  # Custom management commands
│   ├── migrations/            # Database migrations
│   ├── static/               # Static files (CSS, JS)
│   ├── templates/            # HTML templates
│   ├── models.py             # Database models
│   ├── views.py              # View functions
│   ├── utils.py              # Face recognition utilities
│   ├── utils_enhanced.py     # Enhanced recognition algorithms
│   ├── forms.py              # Django forms
│   └── admin.py              # Admin interface
├── eattendance/              # Django project settings
│   ├── settings.py           # Configuration
│   ├── urls.py               # URL routing
│   └── wsgi.py               # WSGI configuration
├── media/                    # Uploaded files
│   ├── student_faces/        # Student face images
│   ├── lecturer_photos/      # Lecturer profile pictures
│   └── recognition_attempts/ # Recognition attempt logs
├── logs/                     # Application logs
├── manage.py                 # Django management script
└── requirements.txt          # Python dependencies
```

## Database Models

- **Lecturer**: Custom user model with additional fields
- **Course**: Academic courses with level and semester information
- **Student**: Student records with face recognition capabilities
- **Session**: Class sessions with attendance tracking
- **Attendance**: Individual attendance records with confidence scores
- **FaceRecognitionLog**: Detailed logging of recognition attempts

## Security Considerations

⚠️ **Important**: Before deploying to production:

1. **Change SECRET_KEY**: Use environment variables for sensitive settings
2. **Set DEBUG=False**: Disable debug mode in production
3. **Configure ALLOWED_HOSTS**: Set appropriate allowed hosts
4. **Database Security**: Use PostgreSQL or MySQL instead of SQLite
5. **Media Files**: Secure file uploads and storage
6. **HTTPS**: Use HTTPS in production for camera access

## Development

### Running Tests
```bash
python3 manage.py test attendance
```

### Collecting Static Files
```bash
python3 manage.py collectstatic
```

### Development vs Production Settings
- **Development**: Uses HOG model for faster processing
- **Production**: Automatically switches to CNN model for maximum accuracy

## Troubleshooting

### Common Issues

1. **Camera not working**: Ensure HTTPS is enabled for camera access
2. **Low recognition accuracy**: Use the improve_recognition command to regenerate encodings
3. **Slow performance**: Adjust face recognition settings based on hardware capabilities
4. **Import errors**: Ensure all dependencies are installed in virtual environment

### Performance Optimization

- Adjust `FACE_RECOGNITION_NUM_JITTERS` based on hardware
- Use HOG model for faster processing on lower-end hardware
- Enable caching for better performance with multiple users
- Monitor recognition analytics to identify optimization opportunities

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

This project is licensed under the MIT License. See LICENSE file for details.

## Support

For support and questions:
- Check the troubleshooting section
- Review the comprehensive logging in `logs/face_recognition.log`
- Use the built-in recognition quality testing tools