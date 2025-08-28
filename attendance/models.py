from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.utils import timezone
import json
import os

class Lecturer(AbstractUser):
    """Custom User model for Lecturers"""
    employee_id = models.CharField(max_length=20, unique=True, null=True, blank=True)
    department = models.CharField(max_length=100, null=True, blank=True)
    phone_number = models.CharField(
        max_length=15,
        validators=[RegexValidator(regex=r'^\+?1?\d{9,15}$')],
        null=True, blank=True
    )
    profile_picture = models.ImageField(upload_to='lecturer_photos/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}" if self.first_name else self.username

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.username

class Course(models.Model):
    """Course model"""
    LEVEL_CHOICES = [
        ('100', '100 Level'),
        ('200', '200 Level'),
        ('300', '300 Level'),
        ('400', '400 Level'),
        ('500', '500 Level'),
    ]
    
    SEMESTER_CHOICES = [
        ('1', 'First Semester'),
        ('2', 'Second Semester'),
    ]

    course_code = models.CharField(max_length=20, unique=True)
    course_title = models.CharField(max_length=200)
    course_unit = models.IntegerField(default=3)
    level = models.CharField(max_length=3, choices=LEVEL_CHOICES)
    semester = models.CharField(max_length=1, choices=SEMESTER_CHOICES)
    lecturers = models.ManyToManyField(Lecturer, related_name='courses')
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['course_code']

    def __str__(self):
        return f"{self.course_code} - {self.course_title}"

    def get_enrolled_students_count(self):
        return self.enrolled_students.count()

    def get_total_sessions(self):
        return self.sessions.count()

class Student(models.Model):
    """Student model"""
    LEVEL_CHOICES = [
        ('100', '100 Level'),
        ('200', '200 Level'),
        ('300', '300 Level'),
        ('400', '400 Level'),
        ('500', '500 Level'),
    ]

    matric_number = models.CharField(max_length=20, unique=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(
        max_length=15,
        validators=[RegexValidator(regex=r'^\+?1?\d{9,15}$')],
        null=True, blank=True
    )
    level = models.CharField(max_length=3, choices=LEVEL_CHOICES)
    department = models.CharField(max_length=100)
    courses = models.ManyToManyField(Course, related_name='enrolled_students', blank=True)
    
    # Face recognition fields
    face_image = models.ImageField(upload_to='student_faces/', null=True, blank=True)
    face_encoding = models.TextField(null=True, blank=True)  # JSON encoded face features
    additional_face_encodings = models.TextField(null=True, blank=True)  # Additional encodings for better accuracy
    face_enrolled = models.BooleanField(default=False)
    face_quality_score = models.FloatField(null=True, blank=True)  # Quality score for enrolled face
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['matric_number']

    def __str__(self):
        return f"{self.matric_number} - {self.get_full_name()}"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

    def save_face_encoding(self, encoding_array):
        """Save face encoding as JSON"""
        if encoding_array is not None:
            self.face_encoding = json.dumps(encoding_array.tolist())
            self.face_enrolled = True

    def get_face_encoding(self):
        """Get face encoding as numpy array"""
        if self.face_encoding:
            import numpy as np
            return np.array(json.loads(self.face_encoding))
        return None

    def get_attendance_percentage(self, course=None):
        """Calculate attendance percentage for a course or overall"""
        if course:
            total_sessions = Session.objects.filter(course=course).count()
            attended_sessions = Attendance.objects.filter(
                student=self, session__course=course, status='present'
            ).count()
        else:
            total_sessions = Session.objects.filter(course__in=self.courses.all()).count()
            attended_sessions = Attendance.objects.filter(
                student=self, status='present'
            ).count()
        
        if total_sessions == 0:
            return 0
        return round((attended_sessions / total_sessions) * 100, 2)

class Session(models.Model):
    """Class Session model"""
    SESSION_STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('ongoing', 'Ongoing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='sessions')
    lecturer = models.ForeignKey(Lecturer, on_delete=models.CASCADE, related_name='sessions')
    session_title = models.CharField(max_length=200)
    session_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    location = models.CharField(max_length=100, null=True, blank=True)
    description = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=SESSION_STATUS_CHOICES, default='scheduled')
    attendance_started = models.BooleanField(default=False)
    attendance_ended = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-session_date', '-start_time']

    def __str__(self):
        return f"{self.course.course_code} - {self.session_title} ({self.session_date})"

    def is_today(self):
        return self.session_date == timezone.now().date()

    def get_attendance_count(self):
        return self.attendances.filter(status='present').count()

    def get_total_students(self):
        return self.course.enrolled_students.count()

    def get_attendance_percentage(self):
        total = self.get_total_students()
        if total == 0:
            return 0
        present = self.get_attendance_count()
        return round((present / total) * 100, 2)

class Attendance(models.Model):
    """Attendance record model"""
    ATTENDANCE_STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('excused', 'Excused'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendances')
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='attendances')
    status = models.CharField(max_length=20, choices=ATTENDANCE_STATUS_CHOICES, default='absent')
    marked_at = models.DateTimeField(auto_now_add=True)
    marked_by_face_recognition = models.BooleanField(default=False)
    confidence_score = models.FloatField(null=True, blank=True)  # Face recognition confidence
    notes = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ['student', 'session']
        ordering = ['-marked_at']

    def __str__(self):
        return f"{self.student.matric_number} - {self.session.session_title} ({self.status})"

class FaceRecognitionLog(models.Model):
    """Log for face recognition attempts"""
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='recognition_logs')
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True)
    image = models.ImageField(upload_to='recognition_attempts/')
    confidence_score = models.FloatField(null=True, blank=True)
    success = models.BooleanField(default=False)
    error_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Recognition attempt - {self.created_at} ({'Success' if self.success else 'Failed'})"