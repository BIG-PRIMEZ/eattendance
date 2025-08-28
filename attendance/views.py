from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg
from django.utils import timezone
from django.conf import settings
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
import face_recognition
import cv2
import numpy as np
import base64
import json
import os
import logging
from io import BytesIO
from PIL import Image

from .models import Lecturer, Course, Student, Session, Attendance, FaceRecognitionLog
from .forms import CourseForm, StudentForm, SessionForm, FaceEnrollmentForm
from .utils import FaceRecognitionService, ImageProcessor
import csv
from django.http import HttpResponse
from datetime import datetime

import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.core.serializers import serialize
from django.db import transaction
import csv
from datetime import datetime
from .utils_enhanced import (
    AdvancedFaceRecognitionService, 
    EnhancedImageProcessor, 
    FaceQualityAssessor
)

logger = logging.getLogger(__name__)

# ===========================
# AUTHENTICATION VIEWS
# ===========================

def login_view(request):
    """Login view for lecturers"""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        
        if not username or not password:
            messages.error(request, 'Please provide both username and password.')
            return render(request, 'attendance/login.html')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.get_full_name()}!')
            next_url = request.GET.get('next', 'dashboard')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'attendance/login.html')

# ===========================
# DASHBOARD & MAIN VIEWS
# ===========================

@login_required
def dashboard(request):
    """Dashboard view with statistics"""
    try:
        lecturer = request.user
        courses = lecturer.courses.all()
        
        # Calculate statistics
        stats = {
            'total_courses': courses.count(),
            'total_students': Student.objects.filter(courses__in=courses).distinct().count(),
            'today_sessions': Session.objects.filter(
                lecturer=lecturer,
                session_date=timezone.now().date()
            ).count(),
            'attendance_rate': _calculate_attendance_rate(lecturer),
            'recent_sessions': Session.objects.filter(lecturer=lecturer).order_by('-created_at')[:5]
        }
        
        return render(request, 'attendance/dashboard.html', stats)
    except Exception as e:
        logger.error(f"Dashboard error for user {request.user.id}: {str(e)}")
        messages.error(request, "An error occurred loading the dashboard.")
        return render(request, 'attendance/dashboard.html', {})

def _calculate_attendance_rate(lecturer):
    """Calculate overall attendance rate for a lecturer"""
    total_sessions = Session.objects.filter(lecturer=lecturer).count()
    if total_sessions == 0:
        return 0
    
    total_students = Student.objects.filter(courses__lecturers=lecturer).distinct().count()
    if total_students == 0:
        return 0
    
    total_possible_attendances = total_sessions * total_students
    total_present_attendances = Attendance.objects.filter(
        session__lecturer=lecturer,
        status='present'
    ).count()
    
    return round((total_present_attendances / total_possible_attendances) * 100, 2)

# ===========================
# COURSE MANAGEMENT VIEWS
# ===========================

@login_required
def my_courses(request):
    """View lecturer's courses"""
    courses = request.user.courses.all().order_by('course_code')
    
    # Annotate with counts for efficiency
    courses = courses.annotate(
        student_count=Count('enrolled_students', distinct=True),
        session_count=Count('sessions', distinct=True)
    )
    
    return render(request, 'attendance/my_courses.html', {'courses': courses})

@login_required
def course_detail(request, course_id):
    """Course detail view"""
    course = get_object_or_404(Course, id=course_id, lecturers=request.user)
    
    context = {
        'course': course,
        'students': course.enrolled_students.all().order_by('matric_number'),
        'sessions': course.sessions.all().order_by('-session_date')[:10]
    }
    
    return render(request, 'attendance/course_detail.html', context)

@login_required
def add_course(request):
    """Add new course"""
    if request.method == 'POST':
        form = CourseForm(request.POST)
        if form.is_valid():
            try:
                course = form.save()
                course.lecturers.add(request.user)
                messages.success(request, f'Course {course.course_code} added successfully!')
                return redirect('my_courses')
            except Exception as e:
                logger.error(f"Error adding course: {str(e)}")
                messages.error(request, 'An error occurred while adding the course.')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = CourseForm()
    
    return render(request, 'attendance/add_course.html', {'form': form})

# ===========================
# SESSION MANAGEMENT VIEWS
# ===========================

@login_required
def sessions_view(request):
    """View all sessions with filtering and pagination"""
    sessions = Session.objects.filter(lecturer=request.user).order_by('-session_date', '-start_time')
    
    # Apply filters
    course_id = request.GET.get('course')
    if course_id:
        sessions = sessions.filter(course_id=course_id)
    
    status = request.GET.get('status')
    if status:
        sessions = sessions.filter(status=status)
    
    # Pagination
    paginator = Paginator(sessions, 15)
    page_number = request.GET.get('page')
    sessions_page = paginator.get_page(page_number)
    
    context = {
        'sessions': sessions_page,
        'courses': request.user.courses.all(),
        'selected_course': course_id,
        'selected_status': status,
    }
    
    return render(request, 'attendance/sessions.html', context)

@login_required
def create_session(request):
    """Create new session"""
    if request.method == 'POST':
        form = SessionForm(request.POST, lecturer=request.user)
        if form.is_valid():
            try:
                session = form.save(commit=False)
                session.lecturer = request.user
                session.save()
                messages.success(request, f'Session "{session.session_title}" created successfully!')
                return redirect('sessions')
            except Exception as e:
                logger.error(f"Error creating session: {str(e)}")
                messages.error(request, 'An error occurred while creating the session.')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = SessionForm(lecturer=request.user)
    
    return render(request, 'attendance/create_session.html', {'form': form})

@login_required
@require_http_methods(["GET", "POST"])
def session_detail(request, session_id):
    """Session detail with attendance management"""
    session = get_object_or_404(Session, id=session_id, lecturer=request.user)
    
    if request.method == 'POST':
        return _handle_attendance_actions(request, session)
    
    # Get attendance data
    students = session.course.enrolled_students.all().order_by('matric_number')
    attendances = Attendance.objects.filter(session=session)
    attendance_dict = {att.student_id: att for att in attendances}
    
    student_attendance = [
        {
            'student': student,
            'attendance': attendance_dict.get(student.id),
            'status': attendance_dict.get(student.id).status if attendance_dict.get(student.id) else 'absent'
        }
        for student in students
    ]
    
    context = {
        'session': session,
        'student_attendance': student_attendance,
        'attendance_percentage': session.get_attendance_percentage(),
    }
    
    return render(request, 'attendance/session_detail.html', context)

def _handle_attendance_actions(request, session):
    """Handle POST actions for attendance marking"""
    action = request.POST.get('action')
    
    try:
        if action == 'mark_attendance':
            return _mark_individual_attendance(request, session)
        elif action == 'mark_all_present':
            return _mark_all_present(session)
        elif action == 'end_attendance':
            return _end_attendance_session(session)
        else:
            return JsonResponse({'success': False, 'error': 'Invalid action'})
    except Exception as e:
        logger.error(f"Attendance action error: {str(e)}")
        return JsonResponse({'success': False, 'error': 'An error occurred'})

def _mark_individual_attendance(request, session):
    """Mark attendance for individual student"""
    student_id = request.POST.get('student_id')
    status = request.POST.get('status')
    
    if not student_id or not status:
        return JsonResponse({'success': False, 'error': 'Missing required data'})
    
    student = get_object_or_404(Student, id=student_id)
    
    if not student.courses.filter(id=session.course.id).exists():
        return JsonResponse({'success': False, 'error': 'Student not enrolled in this course'})
    
    attendance, created = Attendance.objects.update_or_create(
        student=student,
        session=session,
        defaults={
            'status': status,
            'marked_by_face_recognition': False
        }
    )
    
    return JsonResponse({
        'success': True,
        'message': f'{student.get_full_name()} marked as {status}.'
    })

def _mark_all_present(session):
    """Mark all enrolled students as present"""
    students = session.course.enrolled_students.all()
    marked_count = 0
    
    for student in students:
        attendance, created = Attendance.objects.update_or_create(
            student=student,
            session=session,
            defaults={
                'status': 'present',
                'marked_by_face_recognition': False
            }
        )
        
        if created or attendance.status != 'present':
            marked_count += 1
    
    return JsonResponse({
        'success': True,
        'message': f'{marked_count} students marked as present.'
    })

def _end_attendance_session(session):
    """End attendance session"""
    session.status = 'completed'
    session.attendance_ended = True
    session.save()
    
    return JsonResponse({
        'success': True,
        'message': 'Attendance session ended.'
    })

@login_required
def start_attendance(request, session_id):
    """Start taking attendance for a session"""
    session = get_object_or_404(Session, id=session_id, lecturer=request.user)
    
    if session.session_date > timezone.now().date():
        messages.error(request, 'Cannot start attendance for future sessions.')
        return redirect('session_detail', session_id=session.id)
    
    session.attendance_started = True
    session.status = 'ongoing'
    session.save()
    
    messages.success(request, f'Attendance started for "{session.session_title}"!')
    return redirect('take_attendance', session_id=session.id)

@login_required
def take_attendance(request, session_id):
    """Take attendance using facial recognition"""
    session = get_object_or_404(Session, id=session_id, lecturer=request.user)
    
    if not session.attendance_started:
        messages.error(request, 'Please start attendance first!')
        return redirect('session_detail', session_id=session.id)
    
    students_with_faces = session.course.enrolled_students.filter(face_enrolled=True).count()
    
    context = {
        'session': session,
        'students_count': students_with_faces,
    }
    
    return render(request, 'attendance/take_attendance.html', context)

@login_required
@require_http_methods(["POST"])
def process_face_recognition(request, session_id):
    """Process face recognition from camera feed"""
    session = get_object_or_404(Session, id=session_id, lecturer=request.user)
    
    try:
        # Get and validate image data
        image_data = request.POST.get('image')
        if not image_data:
            return JsonResponse({'error': 'No image data received'}, status=400)
        
        # Initialize face recognition service
        face_service = FaceRecognitionService()
        image_processor = ImageProcessor()
        
        # Process image
        image_array = image_processor.decode_base64_image(image_data)
        
        # Detect faces
        face_locations = face_recognition.face_locations(
            image_array,
            model=getattr(settings, 'FACE_RECOGNITION_DETECTION_MODEL', 'hog')
        )
        
        face_encodings = face_recognition.face_encodings(
            image_array,
            face_locations,
            num_jitters=getattr(settings, 'FACE_RECOGNITION_NUM_JITTERS', 10),
            model=getattr(settings, 'FACE_ENCODING_MODEL', 'large')
        )
        
        if not face_encodings:
            _log_recognition_failure(session, 'No face detected in image')
            return JsonResponse({'error': 'No face detected in image'}, status=400)
        
        # Recognize faces
        recognized_students = face_service.recognize_faces(
            face_encodings, session.course.enrolled_students.filter(face_enrolled=True)
        )
        
        # Mark attendance for recognized students
        marked_students = []
        for student_data in recognized_students:
            student = student_data['student']
            confidence = student_data['confidence']
            
            attendance, created = Attendance.objects.get_or_create(
                student=student,
                session=session,
                defaults={
                    'status': 'present',
                    'marked_by_face_recognition': True,
                    'confidence_score': confidence
                }
            )
            
            if created:
                marked_students.append({
                    'student_name': student.get_full_name(),
                    'matric_number': student.matric_number,
                    'confidence': confidence
                })
                
                _log_recognition_success(session, student, confidence)
        
        if marked_students:
            return JsonResponse({
                'success': True,
                'recognized_students': marked_students,
                'message': f'{len(marked_students)} student(s) recognized and marked present'
            })
        else:
            _log_recognition_failure(session, 'No registered students recognized in the image')
            return JsonResponse({
                'success': False,
                'message': 'No registered students recognized in the image'
            })
    
    except Exception as e:
        logger.error(f"Face recognition error: {str(e)}")
        _log_recognition_failure(session, str(e))
        return JsonResponse({'error': f'Recognition failed: {str(e)}'}, status=500)

def _log_recognition_success(session, student, confidence):
    """Log successful face recognition"""
    FaceRecognitionLog.objects.create(
        session=session,
        student=student,
        confidence_score=confidence,
        success=True
    )

def _log_recognition_failure(session, error_message):
    """Log failed face recognition attempt"""
    FaceRecognitionLog.objects.create(
        session=session,
        error_message=error_message,
        success=False
    )

# ===========================
# STUDENT MANAGEMENT VIEWS
# ===========================

@login_required
def students_view(request):
    """View all students with filtering and search"""
    students = Student.objects.filter(
        courses__lecturers=request.user
    ).distinct().order_by('matric_number')
    
    # Apply filters
    search_query = request.GET.get('search', '').strip()
    if search_query:
        students = students.filter(
            Q(matric_number__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    course_id = request.GET.get('course')
    if course_id:
        students = students.filter(courses__id=course_id)
    
    level = request.GET.get('level')
    if level:
        students = students.filter(level=level)
    
    # Pagination
    paginator = Paginator(students, 20)
    page_number = request.GET.get('page')
    students_page = paginator.get_page(page_number)
    
    context = {
        'students': students_page,
        'courses': request.user.courses.all(),
        'levels': Student.LEVEL_CHOICES,
        'search_query': search_query,
        'selected_course': course_id,
        'selected_level': level,
    }
    
    return render(request, 'attendance/students.html', context)

@login_required
def add_student(request):
    """Add new student"""
    if request.method == 'POST':
        form = StudentForm(request.POST, lecturer=request.user)
        if form.is_valid():
            try:
                student = form.save()
                messages.success(request, f'Student {student.get_full_name()} added successfully!')
                return redirect('students')
            except Exception as e:
                logger.error(f"Error adding student: {str(e)}")
                messages.error(request, 'An error occurred while adding the student.')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = StudentForm(lecturer=request.user)
    
    return render(request, 'attendance/add_student.html', {'form': form})

@login_required
def student_detail(request, student_id):
    """Student detail view"""
    student = get_object_or_404(Student, id=student_id)
    
    # Check if lecturer teaches any of the student's courses
    if not student.courses.filter(lecturers=request.user).exists():
        messages.error(request, 'You are not authorized to view this student.')
        return redirect('students')
    
    # Get student's courses taught by this lecturer
    courses = student.courses.filter(lecturers=request.user)
    
    # Get attendance records
    attendances = Attendance.objects.filter(
        student=student,
        session__lecturer=request.user
    ).order_by('-marked_at')[:10]
    
    context = {
        'student': student,
        'courses': courses,
        'attendances': attendances,
    }
    return render(request, 'attendance/student_detail.html', context)

# ===========================
# FACE ENROLLMENT VIEWS
# ===========================

@login_required
def enroll_face(request):
    """Face enrollment page"""
    students = Student.objects.filter(
        courses__lecturers=request.user,
        face_enrolled=False
    ).distinct().order_by('matric_number')
    
    return render(request, 'attendance/enroll_face.html', {'students': students})

@login_required
def enroll_student_face(request, student_id):
    """Enhanced face enrollment with quality assessment"""
    student = get_object_or_404(Student, id=student_id)
    
    # Authorization check
    if not student.courses.filter(lecturers=request.user).exists():
        messages.error(request, 'You are not authorized to enroll this student.')
        return redirect('enroll_face')
    
    if request.method == 'POST':
        form = FaceEnrollmentForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            try:
                # Use enhanced face recognition service
                face_service = AdvancedFaceRecognitionService()
                result = face_service.enroll_student_face_enhanced(
                    student, 
                    form.cleaned_data.get('face_image')
                )
                
                if result['success']:
                    messages.success(
                        request, 
                        f"Face enrolled successfully! Quality Score: {result.get('quality_score', 0):.1%}, "
                        f"Encodings: {result.get('encodings_count', 1)}"
                    )
                    return redirect('enroll_face')
                else:
                    messages.error(request, result['message'])
                    
            except Exception as e:
                logger.error(f"Enhanced face enrollment error: {str(e)}")
                messages.error(request, 'An error occurred during face enrollment.')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = FaceEnrollmentForm(instance=student)
    
    context = {
        'form': form,
        'student': student,
        'enhanced_mode': True,
    }
    
    return render(request, 'attendance/enroll_student_face.html', context)

@login_required
def re_enroll_face(request):
    """Face re-enrollment page with advanced management"""
    students = Student.objects.filter(
        courses__lecturers=request.user
    ).distinct().order_by('matric_number')
    
    return render(request, 'attendance/re_enroll_face.html', {'students': students})

@login_required
@require_http_methods(["POST"])
def test_face_recognition_view(request):
    """Test face recognition for a specific student"""
    try:
        student_id = request.POST.get('student_id')
        image_data = request.POST.get('image')
        
        if not student_id or not image_data:
            return JsonResponse({'error': 'Missing data'}, status=400)
        
        student = get_object_or_404(Student, id=student_id)
        
        # Authorization check
        if not student.courses.filter(lecturers=request.user).exists():
            return JsonResponse({'error': 'Unauthorized'}, status=403)
        
        if not student.face_enrolled:
            return JsonResponse({
                'success': False,
                'message': 'Student has no face data enrolled'
            })
        
        # Test face recognition using the service
        face_service = FaceRecognitionService()
        image_processor = ImageProcessor()
        
        image_array = image_processor.decode_base64_image(image_data)
        result = face_service.test_recognition(student, image_array)
        
        return JsonResponse(result)
        
    except Exception as e:
        logger.error(f"Face recognition test error: {str(e)}")
        return JsonResponse({'error': f'Test failed: {str(e)}'}, status=500)

@login_required
@require_http_methods(["POST"])
def delete_face_data_view(request):
    """Delete face data for a student"""
    try:
        student_id = request.POST.get('student_id')
        if not student_id:
            return JsonResponse({'error': 'Missing student ID'}, status=400)
        
        student = get_object_or_404(Student, id=student_id)
        
        # Authorization check
        if not student.courses.filter(lecturers=request.user).exists():
            return JsonResponse({'error': 'Unauthorized'}, status=403)
        
        # Delete face data using the service
        face_service = FaceRecognitionService()
        success = face_service.delete_face_data(student)
        
        if success:
            return JsonResponse({
                'success': True,
                'message': f'Face data deleted for {student.get_full_name()}'
            })
        else:
            return JsonResponse({'error': 'Failed to delete face data'}, status=500)
        
    except Exception as e:
        logger.error(f"Face data deletion error: {str(e)}")
        return JsonResponse({'error': f'Deletion failed: {str(e)}'}, status=500)

# ===========================
# REPORTS & ANALYTICS VIEWS
# ===========================

@login_required
def reports_view(request):
    """Reports and analytics view"""
    lecturer = request.user
    
    # Course selection
    selected_course_id = request.GET.get('course')
    courses = lecturer.courses.all()
    
    if selected_course_id:
        selected_course = get_object_or_404(Course, id=selected_course_id, lecturers=lecturer)
        sessions = Session.objects.filter(course=selected_course, lecturer=lecturer)
        students = selected_course.enrolled_students.all()
    else:
        selected_course = None
        sessions = Session.objects.filter(lecturer=lecturer)
        students = Student.objects.filter(courses__lecturers=lecturer).distinct()
    
    # Calculate statistics
    stats = _calculate_report_statistics(sessions, students, selected_course)
    
    context = {
        'courses': courses,
        'selected_course': selected_course,
        **stats
    }
    
    return render(request, 'attendance/reports.html', context)

def _calculate_report_statistics(sessions, students, selected_course=None):
    """Calculate statistics for reports"""
    total_sessions = sessions.count()
    completed_sessions = sessions.filter(status='completed').count()
    total_students = students.count()
    
    # Attendance statistics
    attendances = Attendance.objects.filter(session__in=sessions)
    total_attendances = attendances.count()
    present_attendances = attendances.filter(status='present').count()
    
    overall_attendance_rate = 0
    if total_attendances > 0:
        overall_attendance_rate = round((present_attendances / total_attendances) * 100, 2)
    
    # Student performance data
    student_performance = []
    for student in students.order_by('matric_number')[:20]:
        if selected_course:
            attendance_percentage = student.get_attendance_percentage(selected_course)
        else:
            attendance_percentage = student.get_attendance_percentage()
        
        student_performance.append({
            'student': student,
            'attendance_percentage': attendance_percentage
        })
    
    # Sort by attendance percentage
    student_performance.sort(key=lambda x: x['attendance_percentage'], reverse=True)
    
    return {
        'total_sessions': total_sessions,
        'completed_sessions': completed_sessions,
        'total_students': total_students,
        'overall_attendance_rate': overall_attendance_rate,
        'student_performance': student_performance,
    }

@login_required
def export_attendance_csv(request):
    """Export attendance data as CSV"""
    lecturer = request.user
    
    # Get filter parameters
    selected_course_id = request.GET.get('course')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # Filter data based on parameters
    if selected_course_id:
        selected_course = get_object_or_404(Course, id=selected_course_id, lecturers=lecturer)
        sessions = Session.objects.filter(course=selected_course, lecturer=lecturer)
        students = selected_course.enrolled_students.all()
        filename_prefix = f"{selected_course.course_code}_"
    else:
        selected_course = None
        sessions = Session.objects.filter(lecturer=lecturer)
        students = Student.objects.filter(courses__lecturers=lecturer).distinct()
        filename_prefix = "All_Courses_"
    
    # Apply date filters if provided
    if date_from:
        sessions = sessions.filter(session_date__gte=date_from)
    if date_to:
        sessions = sessions.filter(session_date__lte=date_to)
    
    # Get attendance records
    attendances = Attendance.objects.filter(
        session__in=sessions
    ).select_related('student', 'session', 'session__course').order_by(
        'session__session_date', 'student__matric_number'
    )
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f'{filename_prefix}Attendance_Report_{timestamp}.csv'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # Create CSV writer
    writer = csv.writer(response)
    
    # Write header row
    writer.writerow([
        'Session Date',
        'Course Code',
        'Course Title',
        'Session Title',
        'Student Name',
        'Matric Number',
        'Level',
        'Department',
        'Status',
        'Marked By',
        'Confidence Score',
        'Time Marked',
        'Notes'
    ])
    
    # Write data rows
    for attendance in attendances:
        marked_by = 'Face Recognition' if attendance.marked_by_face_recognition else 'Manual'
        confidence = f"{attendance.confidence_score}%" if attendance.confidence_score else 'N/A'
        
        writer.writerow([
            attendance.session.session_date.strftime('%Y-%m-%d'),
            attendance.session.course.course_code,
            attendance.session.course.course_title,
            attendance.session.session_title,
            attendance.student.get_full_name(),
            attendance.student.matric_number,
            attendance.student.get_level_display(),
            attendance.student.department,
            attendance.get_status_display(),
            marked_by,
            confidence,
            attendance.marked_at.strftime('%Y-%m-%d %H:%M:%S'),
            attendance.notes or ''
        ])
    
    return response

@login_required
def export_student_summary_csv(request):
    """Export student summary report as CSV"""
    lecturer = request.user
    
    # Get filter parameters
    selected_course_id = request.GET.get('course')
    
    if selected_course_id:
        selected_course = get_object_or_404(Course, id=selected_course_id, lecturers=lecturer)
        students = selected_course.enrolled_students.all()
        sessions = Session.objects.filter(course=selected_course, lecturer=lecturer)
        filename_prefix = f"{selected_course.course_code}_"
    else:
        selected_course = None
        students = Student.objects.filter(courses__lecturers=lecturer).distinct()
        sessions = Session.objects.filter(lecturer=lecturer)
        filename_prefix = "All_Courses_"
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f'{filename_prefix}Student_Summary_{timestamp}.csv'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # Create CSV writer
    writer = csv.writer(response)
    
    # Write header row
    writer.writerow([
        'Rank',
        'Student Name',
        'Matric Number',
        'Level',
        'Department',
        'Email',
        'Phone',
        'Total Sessions',
        'Sessions Present',
        'Sessions Absent',
        'Sessions Late',
        'Sessions Excused',
        'Attendance Percentage',
        'Performance Rating',
        'Face Enrolled',
        'Last Attendance'
    ])
    
    # Calculate student performance
    student_performance = []
    for student in students:
        if selected_course:
            student_attendances = Attendance.objects.filter(
                student=student,
                session__course=selected_course,
                session__lecturer=lecturer
            )
            total_sessions = sessions.filter(course=selected_course).count()
            attendance_percentage = student.get_attendance_percentage(selected_course)
        else:
            student_attendances = Attendance.objects.filter(
                student=student,
                session__lecturer=lecturer
            )
            total_sessions = sessions.count()
            attendance_percentage = student.get_attendance_percentage()
        
        # Count attendance by status
        present_count = student_attendances.filter(status='present').count()
        absent_count = student_attendances.filter(status='absent').count()
        late_count = student_attendances.filter(status='late').count()
        excused_count = student_attendances.filter(status='excused').count()
        
        # Get last attendance
        last_attendance = student_attendances.order_by('-marked_at').first()
        last_attendance_date = last_attendance.marked_at.strftime('%Y-%m-%d') if last_attendance else 'Never'
        
        # Performance rating
        if attendance_percentage >= 80:
            performance = 'Excellent'
        elif attendance_percentage >= 60:
            performance = 'Good'
        elif attendance_percentage >= 40:
            performance = 'Fair'
        else:
            performance = 'Poor'
        
        student_performance.append({
            'student': student,
            'total_sessions': total_sessions,
            'present_count': present_count,
            'absent_count': absent_count,
            'late_count': late_count,
            'excused_count': excused_count,
            'attendance_percentage': attendance_percentage,
            'performance': performance,
            'last_attendance': last_attendance_date
        })
    
    # Sort by attendance percentage (descending)
    student_performance.sort(key=lambda x: x['attendance_percentage'], reverse=True)
    
    # Write data rows
    for rank, item in enumerate(student_performance, 1):
        student = item['student']
        writer.writerow([
            rank,
            student.get_full_name(),
            student.matric_number,
            student.get_level_display(),
            student.department,
            student.email,
            student.phone_number or '',
            item['total_sessions'],
            item['present_count'],
            item['absent_count'],
            item['late_count'],
            item['excused_count'],
            f"{item['attendance_percentage']}%",
            item['performance'],
            'Yes' if student.face_enrolled else 'No',
            item['last_attendance']
        ])
    
    return response

@login_required
def export_sessions_csv(request):
    """Export sessions summary as CSV"""
    lecturer = request.user
    
    # Get filter parameters
    selected_course_id = request.GET.get('course')
    
    if selected_course_id:
        selected_course = get_object_or_404(Course, id=selected_course_id, lecturers=lecturer)
        sessions = Session.objects.filter(course=selected_course, lecturer=lecturer)
        filename_prefix = f"{selected_course.course_code}_"
    else:
        sessions = Session.objects.filter(lecturer=lecturer)
        filename_prefix = "All_Courses_"
    
    sessions = sessions.order_by('-session_date', '-start_time')
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f'{filename_prefix}Sessions_Report_{timestamp}.csv'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # Create CSV writer
    writer = csv.writer(response)
    
    # Write header row
    writer.writerow([
        'Session Date',
        'Course Code',
        'Course Title',
        'Session Title',
        'Start Time',
        'End Time',
        'Location',
        'Status',
        'Total Students',
        'Students Present',
        'Students Absent',
        'Students Late',
        'Students Excused',
        'Attendance Percentage',
        'Face Recognition Used',
        'Created Date'
    ])
    
    # Write data rows
    for session in sessions:
        attendances = Attendance.objects.filter(session=session)
        total_students = session.get_total_students()
        present_count = attendances.filter(status='present').count()
        absent_count = attendances.filter(status='absent').count()
        late_count = attendances.filter(status='late').count()
        excused_count = attendances.filter(status='excused').count()
        face_recognition_count = attendances.filter(marked_by_face_recognition=True).count()
        
        writer.writerow([
            session.session_date.strftime('%Y-%m-%d'),
            session.course.course_code,
            session.course.course_title,
            session.session_title,
            session.start_time.strftime('%H:%M'),
            session.end_time.strftime('%H:%M'),
            session.location or '',
            session.get_status_display(),
            total_students,
            present_count,
            absent_count,
            late_count,
            excused_count,
            f"{session.get_attendance_percentage()}%",
            f"{face_recognition_count} students" if face_recognition_count > 0 else 'No',
            session.created_at.strftime('%Y-%m-%d %H:%M:%S')
        ])
    
    return response

@login_required
def edit_student(request, student_id):
    """Edit student information"""
    student = get_object_or_404(Student, id=student_id)
    
    # Authorization check
    if not student.courses.filter(lecturers=request.user).exists():
        messages.error(request, 'You are not authorized to edit this student.')
        return redirect('students')
    
    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES, instance=student, lecturer=request.user)
        if form.is_valid():
            try:
                updated_student = form.save()
                messages.success(request, f'Student {updated_student.get_full_name()} updated successfully!')
                return redirect('student_detail', student_id=student.id)
            except Exception as e:
                logger.error(f"Error updating student {student_id}: {str(e)}")
                messages.error(request, 'An error occurred while updating the student.')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = StudentForm(instance=student, lecturer=request.user)
    
    context = {
        'form': form,
        'student': student,
        'is_editing': True,
    }
    
    return render(request, 'attendance/edit_student.html', context)

@login_required
def export_student_data(request, student_id):
    """Export individual student data as CSV"""
    student = get_object_or_404(Student, id=student_id)
    
    # Authorization check
    if not student.courses.filter(lecturers=request.user).exists():
        messages.error(request, 'You are not authorized to export this student data.')
        return redirect('students')
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f'{student.matric_number}_Student_Data_{timestamp}.csv'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    writer = csv.writer(response)
    
    # Student Basic Information
    writer.writerow(['STUDENT INFORMATION'])
    writer.writerow(['Field', 'Value'])
    writer.writerow(['Full Name', student.get_full_name()])
    writer.writerow(['Matric Number', student.matric_number])
    writer.writerow(['Email', student.email])
    writer.writerow(['Phone', student.phone_number or 'Not provided'])
    writer.writerow(['Level', student.get_level_display()])
    writer.writerow(['Department', student.department])
    writer.writerow(['Face Enrolled', 'Yes' if student.face_enrolled else 'No'])
    writer.writerow(['Status', 'Active' if student.is_active else 'Inactive'])
    writer.writerow(['Joined Date', student.created_at.strftime('%Y-%m-%d')])
    writer.writerow([''])  # Empty row
    
    # Course Enrollment
    courses = student.courses.filter(lecturers=request.user)
    writer.writerow(['COURSE ENROLLMENT'])
    writer.writerow(['Course Code', 'Course Title', 'Units', 'Level', 'Semester'])
    for course in courses:
        writer.writerow([
            course.course_code,
            course.course_title,
            course.course_unit,
            course.get_level_display(),
            course.get_semester_display()
        ])
    writer.writerow([''])  # Empty row
    
    # Attendance Records
    attendances = Attendance.objects.filter(
        student=student,
        session__lecturer=request.user
    ).select_related('session', 'session__course').order_by('-session__session_date')
    
    writer.writerow(['ATTENDANCE RECORDS'])
    writer.writerow([
        'Date',
        'Course',
        'Session Title',
        'Status',
        'Marked By',
        'Confidence',
        'Time Marked',
        'Notes'
    ])
    
    for attendance in attendances:
        marked_by = 'Face Recognition' if attendance.marked_by_face_recognition else 'Manual'
        confidence = f"{attendance.confidence_score}%" if attendance.confidence_score else 'N/A'
        
        writer.writerow([
            attendance.session.session_date.strftime('%Y-%m-%d'),
            f"{attendance.session.course.course_code} - {attendance.session.course.course_title}",
            attendance.session.session_title,
            attendance.get_status_display(),
            marked_by,
            confidence,
            attendance.marked_at.strftime('%Y-%m-%d %H:%M:%S'),
            attendance.notes or ''
        ])
    
    writer.writerow([''])  # Empty row
    
    # Attendance Statistics
    writer.writerow(['ATTENDANCE STATISTICS'])
    for course in courses:
        course_attendances = attendances.filter(session__course=course)
        total_sessions = course_attendances.count()
        present_count = course_attendances.filter(status='present').count()
        absent_count = course_attendances.filter(status='absent').count()
        late_count = course_attendances.filter(status='late').count()
        excused_count = course_attendances.filter(status='excused').count()
        
        percentage = (present_count / total_sessions * 100) if total_sessions > 0 else 0
        
        writer.writerow([f'Course: {course.course_code}'])
        writer.writerow(['Total Sessions', total_sessions])
        writer.writerow(['Present', present_count])
        writer.writerow(['Absent', absent_count])
        writer.writerow(['Late', late_count])
        writer.writerow(['Excused', excused_count])
        writer.writerow(['Attendance Rate', f'{percentage:.2f}%'])
        writer.writerow([''])  # Empty row
    
    return response

@login_required
@require_http_methods(["POST"])
def remove_student(request, student_id):
    """Remove student from courses (soft delete)"""
    if request.headers.get('Content-Type') == 'application/json':
        data = json.loads(request.body)
        action = data.get('action', 'remove_from_courses')
    else:
        action = request.POST.get('action', 'remove_from_courses')
    
    student = get_object_or_404(Student, id=student_id)
    
    # Authorization check
    lecturer_courses = request.user.courses.all()
    student_lecturer_courses = student.courses.filter(lecturers=request.user)
    
    if not student_lecturer_courses.exists():
        return JsonResponse({
            'success': False,
            'error': 'You are not authorized to remove this student.'
        })
    
    try:
        with transaction.atomic():
            if action == 'remove_from_courses':
                # Remove student from lecturer's courses only
                for course in student_lecturer_courses:
                    student.courses.remove(course)
                
                # Check if student is still enrolled in any courses
                if not student.courses.exists():
                    # If not enrolled in any courses, deactivate the student
                    student.is_active = False
                    student.save()
                
                message = f'Student {student.get_full_name()} removed from your courses.'
                
            elif action == 'deactivate':
                # Deactivate student (soft delete)
                student.is_active = False
                student.save()
                message = f'Student {student.get_full_name()} has been deactivated.'
                
            elif action == 'delete_permanently':
                # Hard delete (be very careful with this)
                student_name = student.get_full_name()
                student.delete()
                message = f'Student {student_name} has been permanently deleted.'
            
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid action specified.'
                })
        
        return JsonResponse({
            'success': True,
            'message': message,
            'redirect_url': '/students/' if action == 'delete_permanently' else None
        })
        
    except Exception as e:
        logger.error(f"Error removing student {student_id}: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'An error occurred while removing the student.'
        })

@login_required
def bulk_student_operations(request):
    """Handle bulk operations on students"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'})
    
    try:
        data = json.loads(request.body)
        action = data.get('action')
        student_ids = data.get('student_ids', [])
        
        if not student_ids:
            return JsonResponse({'success': False, 'error': 'No students selected'})
        
        # Get students that belong to lecturer's courses
        students = Student.objects.filter(
            id__in=student_ids,
            courses__lecturers=request.user
        ).distinct()
        
        if not students.exists():
            return JsonResponse({'success': False, 'error': 'No authorized students found'})
        
        success_count = 0
        
        with transaction.atomic():
            for student in students:
                try:
                    if action == 'remove_from_courses':
                        # Remove from lecturer's courses
                        lecturer_courses = student.courses.filter(lecturers=request.user)
                        for course in lecturer_courses:
                            student.courses.remove(course)
                        
                        # Deactivate if no courses left
                        if not student.courses.exists():
                            student.is_active = False
                            student.save()
                            
                    elif action == 'deactivate':
                        student.is_active = False
                        student.save()
                        
                    elif action == 'activate':
                        student.is_active = True
                        student.save()
                        
                    elif action == 'export_data':
                        # This would be handled differently, return list for download
                        pass
                    
                    success_count += 1
                    
                except Exception as e:
                    logger.error(f"Error in bulk operation for student {student.id}: {str(e)}")
                    continue
        
        return JsonResponse({
            'success': True,
            'message': f'Operation completed successfully for {success_count} students.'
        })
        
    except Exception as e:
        logger.error(f"Bulk operation error: {str(e)}")
        return JsonResponse({'success': False, 'error': 'Operation failed'})

@login_required
def student_attendance_summary(request, student_id):
    """Get student attendance summary for AJAX requests"""
    student = get_object_or_404(Student, id=student_id)
    
    # Authorization check
    if not student.courses.filter(lecturers=request.user).exists():
        return JsonResponse({'success': False, 'error': 'Unauthorized'})
    
    # Get attendance data
    lecturer_courses = student.courses.filter(lecturers=request.user)
    summary_data = []
    
    for course in lecturer_courses:
        attendances = Attendance.objects.filter(
            student=student,
            session__course=course,
            session__lecturer=request.user
        )
        
        total_sessions = Session.objects.filter(
            course=course,
            lecturer=request.user
        ).count()
        
        present_count = attendances.filter(status='present').count()
        absent_count = attendances.filter(status='absent').count()
        late_count = attendances.filter(status='late').count()
        excused_count = attendances.filter(status='excused').count()
        
        percentage = (present_count / total_sessions * 100) if total_sessions > 0 else 0
        
        summary_data.append({
            'course_code': course.course_code,
            'course_title': course.course_title,
            'total_sessions': total_sessions,
            'present': present_count,
            'absent': absent_count,
            'late': late_count,
            'excused': excused_count,
            'percentage': round(percentage, 2)
        })
    
    overall_percentage = student.get_attendance_percentage()
    
    return JsonResponse({
        'success': True,
        'student': {
            'name': student.get_full_name(),
            'matric_number': student.matric_number,
            'overall_percentage': overall_percentage
        },
        'course_summary': summary_data
    })


# Replace the existing face enrollment view
@login_required
def enroll_student_face_enhanced(request, student_id):
    """Enhanced face enrollment with quality assessment"""
    student = get_object_or_404(Student, id=student_id)
    
    # Authorization check
    if not student.courses.filter(lecturers=request.user).exists():
        messages.error(request, 'You are not authorized to enroll this student.')
        return redirect('enroll_face')
    
    if request.method == 'POST':
        form = FaceEnrollmentForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            try:
                # Use enhanced face recognition service
                face_service = AdvancedFaceRecognitionService()
                result = face_service.enroll_student_face_enhanced(
                    student, 
                    form.cleaned_data.get('face_image')
                )
                
                if result['success']:
                    messages.success(
                        request, 
                        f"Face enrolled successfully! Quality Score: {result.get('quality_score', 0):.1%}, "
                        f"Encodings: {result.get('encodings_count', 1)}"
                    )
                    return redirect('enroll_face')
                else:
                    messages.error(request, result['message'])
                    
            except Exception as e:
                logger.error(f"Enhanced face enrollment error: {str(e)}")
                messages.error(request, 'An error occurred during face enrollment.')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = FaceEnrollmentForm(instance=student)
    
    context = {
        'form': form,
        'student': student,
        'enhanced_mode': True,
    }
    
    return render(request, 'attendance/enroll_student_face_enhanced.html', context)


# Enhanced face recognition processing
@login_required
@require_http_methods(["POST"])
def process_face_recognition_enhanced(request, session_id):
    """Enhanced face recognition processing with multi-algorithm approach"""
    session = get_object_or_404(Session, id=session_id, lecturer=request.user)
    
    try:
        # Get and validate image data
        image_data = request.POST.get('image')
        if not image_data:
            return JsonResponse({'error': 'No image data received'}, status=400)
        
        # Initialize enhanced services
        face_service = AdvancedFaceRecognitionService()
        image_processor = EnhancedImageProcessor()
        
        # Process image with enhancements
        image_array = image_processor.decode_base64_image(image_data)
        
        # Assess image quality
        quality_assessor = FaceQualityAssessor()
        quality_score = quality_assessor.assess_image_quality(image_array)
        
        # Warn if quality is low but still process
        quality_warning = None
        if quality_score < 0.7:
            quality_warning = f"Image quality is suboptimal ({quality_score:.1%}). Consider better lighting."
        
        # Perform enhanced recognition
        result = face_service.recognize_faces_enhanced(
            image_array, 
            session.course.enrolled_students.filter(face_enrolled=True)
        )
        
        if not result['success']:
            _log_recognition_failure(session, result['message'])
            return JsonResponse({
                'error': result['message'],
                'quality_score': round(quality_score * 100, 1),
                'quality_warning': quality_warning
            }, status=400)
        
        # Mark attendance for recognized students
        marked_students = []
        for student_data in result['recognized_students']:
            student = student_data['student']
            confidence = student_data['confidence']
            
            # Only mark if confidence meets threshold
            if confidence >= getattr(settings, 'MIN_CONFIDENCE_THRESHOLD', 75):
                attendance, created = Attendance.objects.get_or_create(
                    student=student,
                    session=session,
                    defaults={
                        'status': 'present',
                        'marked_by_face_recognition': True,
                        'confidence_score': confidence
                    }
                )
                
                if created:
                    marked_students.append({
                        'student_name': student.get_full_name(),
                        'matric_number': student.matric_number,
                        'confidence': confidence,
                        'method_agreement': student_data.get('method_agreement', 1)
                    })
                    
                    _log_recognition_success(session, student, confidence)
                else:
                    # Update confidence if higher
                    if confidence > (attendance.confidence_score or 0):
                        attendance.confidence_score = confidence
                        attendance.save()
        
        if marked_students:
            return JsonResponse({
                'success': True,
                'recognized_students': marked_students,
                'message': f'{len(marked_students)} student(s) recognized with enhanced accuracy',
                'quality_score': round(quality_score * 100, 1),
                'quality_warning': quality_warning,
                'total_methods_used': len(result.get('methods_used', ['enhanced']))
            })
        else:
            _log_recognition_failure(session, 'No students recognized with sufficient confidence')
            return JsonResponse({
                'success': False,
                'message': 'No registered students recognized with sufficient confidence',
                'quality_score': round(quality_score * 100, 1),
                'quality_warning': quality_warning,
                'min_confidence_required': getattr(settings, 'MIN_CONFIDENCE_THRESHOLD', 75)
            })
    
    except Exception as e:
        logger.error(f"Enhanced face recognition error: {str(e)}")
        _log_recognition_failure(session, str(e))
        return JsonResponse({'error': f'Recognition failed: {str(e)}'}, status=500)


# Enhanced face recognition testing
@login_required
@require_http_methods(["POST"])
def test_face_recognition_enhanced(request):
    """Enhanced face recognition testing with detailed metrics"""
    try:
        student_id = request.POST.get('student_id')
        image_data = request.POST.get('image')
        
        if not student_id or not image_data:
            return JsonResponse({'error': 'Missing data'}, status=400)
        
        student = get_object_or_404(Student, id=student_id)
        
        # Authorization check
        if not student.courses.filter(lecturers=request.user).exists():
            return JsonResponse({'error': 'Unauthorized'}, status=403)
        
        if not student.face_enrolled:
            return JsonResponse({
                'success': False,
                'message': 'Student has no face data enrolled'
            })
        
        # Use enhanced recognition
        face_service = AdvancedFaceRecognitionService()
        image_processor = EnhancedImageProcessor()
        quality_assessor = FaceQualityAssessor()
        
        # Process image
        image_array = image_processor.decode_base64_image(image_data)
        
        # Assess quality
        quality_score = quality_assessor.assess_image_quality(image_array)
        
        # Test with enhanced recognition
        test_result = face_service.recognize_faces_enhanced(image_array, [student])
        
        if test_result['success'] and test_result['recognized_students']:
            recognized_student = test_result['recognized_students'][0]
            
            return JsonResponse({
                'success': True,
                'confidence': recognized_student['confidence'],
                'quality_score': round(quality_score * 100, 1),
                'method_agreement': recognized_student.get('method_agreement', 1),
                'message': f"Recognition successful! Confidence: {recognized_student['confidence']:.1f}%, "
                          f"Quality: {quality_score:.1%}"
            })
        else:
            return JsonResponse({
                'success': False,
                'quality_score': round(quality_score * 100, 1),
                'message': f"Recognition failed. Quality: {quality_score:.1%}. "
                          f"Try better lighting or positioning."
            })
        
    except Exception as e:
        logger.error(f"Enhanced face recognition test error: {str(e)}")
        return JsonResponse({'error': f'Test failed: {str(e)}'}, status=500)


# Batch processing for improved accuracy
@login_required
@require_http_methods(["POST"])
def batch_improve_accuracy(request):
    """Batch process to improve recognition accuracy for all enrolled students"""
    try:
        if not request.user.is_staff:  # Only allow staff to run this
            return JsonResponse({'error': 'Unauthorized'}, status=403)
        
        face_service = AdvancedFaceRecognitionService()
        students = Student.objects.filter(
            face_enrolled=True,
            courses__lecturers=request.user
        ).distinct()
        
        improved_count = 0
        error_count = 0
        
        for student in students:
            try:
                if student.face_image:
                    # Re-process with enhanced algorithms
                    result = face_service.enroll_student_face_enhanced(
                        student, 
                        student.face_image
                    )
                    
                    if result['success']:
                        improved_count += 1
                    else:
                        error_count += 1
                        logger.warning(f"Failed to improve student {student.id}: {result['message']}")
                        
            except Exception as e:
                error_count += 1
                logger.error(f"Error improving student {student.id}: {str(e)}")
        
        return JsonResponse({
            'success': True,
            'message': f'Accuracy improvement completed. {improved_count} students improved, {error_count} errors.',
            'improved_count': improved_count,
            'error_count': error_count,
            'total_processed': improved_count + error_count
        })
        
    except Exception as e:
        logger.error(f"Batch accuracy improvement error: {str(e)}")
        return JsonResponse({'error': f'Batch processing failed: {str(e)}'}, status=500)


# Recognition analytics view
@login_required
def recognition_analytics(request):
    """View recognition accuracy analytics"""
    try:
        lecturer = request.user
        
        # Get recognition logs
        logs = FaceRecognitionLog.objects.filter(
            session__lecturer=lecturer
        ).order_by('-created_at')[:100]
        
        # Calculate statistics
        total_attempts = logs.count()
        successful_attempts = logs.filter(success=True).count()
        
        overall_accuracy = (successful_attempts / total_attempts * 100) if total_attempts > 0 else 0
        
        # Accuracy by confidence ranges
        high_confidence = logs.filter(success=True, confidence_score__gte=90).count()
        medium_confidence = logs.filter(success=True, confidence_score__gte=75, confidence_score__lt=90).count()
        low_confidence = logs.filter(success=True, confidence_score__lt=75).count()
        
        # Recent accuracy trend (last 30 days)
        from django.utils import timezone
        from datetime import timedelta
        
        thirty_days_ago = timezone.now() - timedelta(days=30)
        recent_logs = logs.filter(created_at__gte=thirty_days_ago)
        recent_success = recent_logs.filter(success=True).count()
        recent_total = recent_logs.count()
        recent_accuracy = (recent_success / recent_total * 100) if recent_total > 0 else 0
        
        context = {
            'total_attempts': total_attempts,
            'successful_attempts': successful_attempts,
            'overall_accuracy': round(overall_accuracy, 2),
            'recent_accuracy': round(recent_accuracy, 2),
            'high_confidence_count': high_confidence,
            'medium_confidence_count': medium_confidence,
            'low_confidence_count': low_confidence,
            'recent_logs': recent_logs[:20],  # Show latest 20
        }
        
        return render(request, 'attendance/recognition_analytics.html', context)
        
    except Exception as e:
        logger.error(f"Recognition analytics error: {str(e)}")
        messages.error(request, 'Error loading analytics data.')
        return redirect('dashboard')