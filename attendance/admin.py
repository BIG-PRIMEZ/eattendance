from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from .models import Lecturer, Course, Student, Session, Attendance, FaceRecognitionLog

@admin.register(Lecturer)
class LecturerAdmin(UserAdmin):
    """Admin configuration for Lecturer model"""
    list_display = ('username', 'get_full_name', 'email', 'employee_id', 'department', 'is_active', 'date_joined')
    list_filter = ('is_active', 'is_staff', 'is_superuser', 'department', 'date_joined')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'employee_id')
    ordering = ('-date_joined',)
    
    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {
            'fields': ('employee_id', 'department', 'phone_number', 'profile_picture')
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Additional Info', {
            'fields': ('first_name', 'last_name', 'email', 'employee_id', 'department', 'phone_number')
        }),
    )

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    """Admin configuration for Course model"""
    list_display = ('course_code', 'course_title', 'course_unit', 'level', 'semester', 'get_lecturers_display', 'get_students_count', 'is_active')
    list_filter = ('level', 'semester', 'course_unit', 'is_active', 'created_at')
    search_fields = ('course_code', 'course_title', 'description')
    filter_horizontal = ('lecturers',)
    ordering = ('course_code',)
    
    def get_lecturers_display(self, obj):
        """Display lecturers for the course"""
        lecturers = obj.lecturers.all()
        if lecturers.count() <= 2:
            return ', '.join([lecturer.get_full_name() for lecturer in lecturers])
        else:
            return f"{lecturers.first().get_full_name()} + {lecturers.count() - 1} more"
    get_lecturers_display.short_description = 'Lecturers'
    
    def get_students_count(self, obj):
        """Display number of enrolled students"""
        return obj.enrolled_students.count()
    get_students_count.short_description = 'Students'

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    """Admin configuration for Student model"""
    list_display = ('matric_number', 'get_full_name', 'email', 'level', 'department', 'face_enrolled', 'is_active')
    list_filter = ('level', 'department', 'face_enrolled', 'is_active', 'created_at')
    search_fields = ('matric_number', 'first_name', 'last_name', 'email')
    filter_horizontal = ('courses',)
    ordering = ('matric_number',)
    readonly_fields = ('face_encoding', 'created_at', 'updated_at')
    
    fieldsets = (
        ('Personal Information', {
            'fields': ('matric_number', 'first_name', 'last_name', 'email', 'phone_number')
        }),
        ('Academic Information', {
            'fields': ('level', 'department', 'courses', 'is_active')
        }),
        ('Face Recognition', {
            'fields': ('face_image', 'face_enrolled', 'face_encoding'),
            'description': 'Face encoding is automatically generated when a face image is uploaded.'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_attendance_rate(self, obj):
        """Display attendance percentage"""
        rate = obj.get_attendance_percentage()
        try:
            rate_float = float(rate)
        except Exception:
            rate_float = 0.0
        if rate_float >= 80:
            color = 'green'
        elif rate_float >= 60:
            color = 'orange'
        else:
            color = 'red'
        return format_html(
            '<span style="color: {};">{:.1f}%</span>',
            color, rate_float
        )
    get_attendance_rate.short_description = 'Attendance Rate'

@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    """Admin configuration for Session model"""
    list_display = ('course', 'session_title', 'lecturer', 'session_date', 'start_time', 'status', 'attendance_started')
    list_filter = ('status', 'session_date', 'course__level', 'attendance_started', 'attendance_ended')
    search_fields = ('session_title', 'course__course_code', 'course__course_title', 'lecturer__username')
    ordering = ('-session_date', '-start_time')
    date_hierarchy = 'session_date'
    
    fieldsets = (
        ('Session Information', {
            'fields': ('course', 'lecturer', 'session_title', 'description')
        }),
        ('Schedule', {
            'fields': ('session_date', 'start_time', 'end_time', 'location')
        }),
        ('Status', {
            'fields': ('status', 'attendance_started', 'attendance_ended')
        }),
    )
    
    def get_attendance_summary(self, obj):
        """Display attendance summary"""
        present = obj.get_attendance_count()
        total = obj.get_total_students()
        percentage = obj.get_attendance_percentage()
        
        if percentage >= 80:
            color = 'green'
        elif percentage >= 60:
            color = 'orange'
        else:
            color = 'red'
            
        return format_html(
            '<span style="color: {};">{}/{} ({:.1f}%)</span>',
            color, present, total, float(percentage)
        )
    get_attendance_summary.short_description = 'Attendance'

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    """Admin configuration for Attendance model"""
    list_display = ('student', 'session', 'status', 'marked_by_face_recognition', 'confidence_score', 'marked_at')
    list_filter = ('status', 'marked_by_face_recognition', 'marked_at', 'session__course')
    search_fields = ('student__matric_number', 'student__first_name', 'student__last_name', 'session__session_title')
    ordering = ('-marked_at',)
    date_hierarchy = 'marked_at'
    
    fieldsets = (
        ('Attendance Record', {
            'fields': ('student', 'session', 'status', 'notes')
        }),
        ('Recognition Details', {
            'fields': ('marked_by_face_recognition', 'confidence_score'),
            'description': 'These fields are automatically filled when using face recognition.'
        }),
    )
    
    def get_readonly_fields(self, request, obj=None):
        """Make certain fields readonly for existing objects"""
        if obj:  # Editing existing object
            return ('student', 'session', 'marked_by_face_recognition', 'confidence_score')
        return ()

@admin.register(FaceRecognitionLog)
class FaceRecognitionLogAdmin(admin.ModelAdmin):
    """Admin configuration for FaceRecognitionLog model"""
    list_display = ('session', 'student', 'success', 'confidence_score', 'created_at')
    list_filter = ('success', 'created_at', 'session__course')
    search_fields = ('student__matric_number', 'student__first_name', 'student__last_name', 'session__session_title')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at',)
    
    fieldsets = (
        ('Recognition Attempt', {
            'fields': ('session', 'student', 'image', 'success')
        }),
        ('Results', {
            'fields': ('confidence_score', 'error_message')
        }),
        ('Timestamp', {
            'fields': ('created_at',)
        }),
    )
    
    def has_add_permission(self, request):
        """Disable manual creation of recognition logs"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Make logs read-only"""
        return False

# Customize admin site headers
admin.site.site_header = "E-Attendance Administration"
admin.site.site_title = "E-Attendance Admin"
admin.site.index_title = "Welcome to E-Attendance Administration"