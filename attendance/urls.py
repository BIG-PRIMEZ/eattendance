# attendance/urls.py - Complete working URL configuration

from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Authentication URLs
    path('', views.login_view, name='login'),
    path('login/', views.login_view, name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Course Management
    path('courses/', views.my_courses, name='my_courses'),
    path('courses/add/', views.add_course, name='add_course'),
    path('courses/<int:course_id>/', views.course_detail, name='course_detail'),
    
    # Session Management
    path('sessions/', views.sessions_view, name='sessions'),
    path('sessions/create/', views.create_session, name='create_session'),
    path('sessions/<int:session_id>/', views.session_detail, name='session_detail'),
    path('sessions/<int:session_id>/start-attendance/', views.start_attendance, name='start_attendance'),
    path('sessions/<int:session_id>/take-attendance/', views.take_attendance, name='take_attendance'),
    path('sessions/<int:session_id>/recognize-face/', views.process_face_recognition, name='process_face_recognition'),
    
    # Student Management - THESE ARE THE KEY ONES FOR EDIT FUNCTIONALITY
    path('students/', views.students_view, name='students'),
    path('students/add/', views.add_student, name='add_student'),
    path('students/<int:student_id>/', views.student_detail, name='student_detail'),
    path('students/<int:student_id>/edit/', views.edit_student, name='edit_student'),  # EDIT STUDENT URL
    path('students/<int:student_id>/export/', views.export_student_data, name='export_student_data'),
    path('students/<int:student_id>/remove/', views.remove_student, name='remove_student'),
    path('students/<int:student_id>/summary/', views.student_attendance_summary, name='student_attendance_summary'),
    path('students/bulk-operations/', views.bulk_student_operations, name='bulk_student_operations'),
    
    # Face Enrollment
    path('enroll-face/', views.enroll_face, name='enroll_face'),
    path('enroll-face/<int:student_id>/', views.enroll_student_face, name='enroll_student_face'),
    path('re-enroll-face/', views.re_enroll_face, name='re_enroll_face'),
    
    # Face Recognition Testing
    path('test-face-recognition/', views.test_face_recognition_view, name='test_face_recognition'),
    path('delete-face-data/', views.delete_face_data_view, name='delete_face_data'),
    
    # Reports & CSV Export
    path('reports/', views.reports_view, name='reports'),
    path('reports/export/attendance/', views.export_attendance_csv, name='export_attendance_csv'),
    path('reports/export/students/', views.export_student_summary_csv, name='export_student_summary_csv'),
    path('reports/export/sessions/', views.export_sessions_csv, name='export_sessions_csv'),

    # Enhanced face recognition URLs
    path('enroll-face-enhanced/<int:student_id>/', 
        views.enroll_student_face_enhanced, 
        name='enroll_student_face_enhanced'),
    path('process-face-enhanced/<int:session_id>/', 
        views.process_face_recognition_enhanced, 
        name='process_face_recognition_enhanced'),
    path('test-recognition-enhanced/', 
        views.test_face_recognition_enhanced, 
        name='test_face_recognition_enhanced'),
    path('recognition-analytics/', 
        views.recognition_analytics, 
        name='recognition_analytics'),
]