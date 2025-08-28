from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Lecturer, Course, Student, Session

class LecturerRegistrationForm(UserCreationForm):
    """Registration form for lecturers"""
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    email = forms.EmailField(required=True)
    employee_id = forms.CharField(max_length=20, required=False)
    department = forms.CharField(max_length=100, required=False)
    phone_number = forms.CharField(max_length=15, required=False)

    class Meta:
        model = Lecturer
        fields = ('username', 'first_name', 'last_name', 'email', 'employee_id', 
                 'department', 'phone_number', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'

class CourseForm(forms.ModelForm):
    """Form for creating/editing courses"""
    
    class Meta:
        model = Course
        fields = ['course_code', 'course_title', 'course_unit', 'level', 
                 'semester', 'description']
        widgets = {
            'course_code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., CSC301'
            }),
            'course_title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Data Structures and Algorithms'
            }),
            'course_unit': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 6,
                'value': 3
            }),
            'level': forms.Select(attrs={'class': 'form-select'}),
            'semester': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Course description (optional)'
            }),
        }

    def clean_course_code(self):
        course_code = self.cleaned_data['course_code'].upper()
        if Course.objects.filter(course_code=course_code).exists():
            if not self.instance.pk or self.instance.course_code != course_code:
                raise forms.ValidationError("A course with this code already exists.")
        return course_code

class StudentForm(forms.ModelForm):
    """Form for creating/editing students"""
    
    def __init__(self, *args, **kwargs):
        lecturer = kwargs.pop('lecturer', None)
        super().__init__(*args, **kwargs)
        
        # Filter courses to only those taught by the lecturer
        if lecturer:
            self.fields['courses'].queryset = lecturer.courses.all()
        
        # Add form classes
        for field_name, field in self.fields.items():
            if field_name == 'courses':
                field.widget.attrs['class'] = 'form-select'
            else:
                field.widget.attrs['class'] = 'form-control'

    class Meta:
        model = Student
        fields = ['matric_number', 'first_name', 'last_name', 'email', 
                 'phone_number', 'level', 'department', 'courses']
        widgets = {
            'matric_number': forms.TextInput(attrs={
                'placeholder': 'e.g., 2021/1/12345'
            }),
            'first_name': forms.TextInput(attrs={
                'placeholder': 'First name'
            }),
            'last_name': forms.TextInput(attrs={
                'placeholder': 'Last name'
            }),
            'email': forms.EmailInput(attrs={
                'placeholder': 'student@example.com'
            }),
            'phone_number': forms.TextInput(attrs={
                'placeholder': '+234xxxxxxxxx'
            }),
            'level': forms.Select(),
            'department': forms.TextInput(attrs={
                'placeholder': 'e.g., Computer Science'
            }),
            'courses': forms.SelectMultiple(attrs={
                'size': 5
            }),
        }

    def clean_matric_number(self):
        matric_number = self.cleaned_data['matric_number'].upper()
        if Student.objects.filter(matric_number=matric_number).exists():
            if not self.instance.pk or self.instance.matric_number != matric_number:
                raise forms.ValidationError("A student with this matric number already exists.")
        return matric_number

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if Student.objects.filter(email=email).exists():
            if not self.instance.pk or self.instance.email != email:
                raise forms.ValidationError("A student with this email already exists.")
        return email

class SessionForm(forms.ModelForm):
    """Form for creating/editing sessions"""
    
    def __init__(self, *args, **kwargs):
        lecturer = kwargs.pop('lecturer', None)
        super().__init__(*args, **kwargs)
        
        # Filter courses to only those taught by the lecturer
        if lecturer:
            self.fields['course'].queryset = lecturer.courses.all()
        
        # Add form classes
        for field_name, field in self.fields.items():
            if field_name == 'course':
                field.widget.attrs['class'] = 'form-select'
            elif field_name in ['session_date']:
                field.widget.attrs['class'] = 'form-control'
                field.widget.attrs['type'] = 'date'
            elif field_name in ['start_time', 'end_time']:
                field.widget.attrs['class'] = 'form-control'
                field.widget.attrs['type'] = 'time'
            elif field_name == 'description':
                field.widget.attrs['class'] = 'form-control'
                field.widget.attrs['rows'] = 3
            else:
                field.widget.attrs['class'] = 'form-control'

    class Meta:
        model = Session
        fields = ['course', 'session_title', 'session_date', 'start_time', 
                 'end_time', 'location', 'description']
        widgets = {
            'session_title': forms.TextInput(attrs={
                'placeholder': 'e.g., Introduction to Python'
            }),
            'location': forms.TextInput(attrs={
                'placeholder': 'e.g., Room 101, Computer Lab'
            }),
            'description': forms.Textarea(attrs={
                'placeholder': 'Session description (optional)'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')

        if start_time and end_time and start_time >= end_time:
            raise forms.ValidationError("End time must be after start time.")

        return cleaned_data

class FaceEnrollmentForm(forms.ModelForm):
    """Form for enrolling student faces"""
    
    class Meta:
        model = Student
        fields = ['face_image']
        widgets = {
            'face_image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
                'capture': 'camera'  # This enables camera capture on mobile devices
            })
        }

    def clean_face_image(self):
        image = self.cleaned_data.get('face_image')
        
        if image:
            # Check file size (limit to 5MB)
            if image.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Image file too large. Maximum size is 5MB.")
            
            # Check file type
            allowed_types = ['image/jpeg', 'image/jpg', 'image/png']
            if hasattr(image, 'content_type') and image.content_type not in allowed_types:
                raise forms.ValidationError("Invalid image format. Please upload JPEG or PNG files only.")
        
        return image

class AttendanceForm(forms.Form):
    """Form for manual attendance marking"""
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('excused', 'Excused'),
    ]
    
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Additional notes (optional)'
        })
    )

class ReportFilterForm(forms.Form):
    """Form for filtering reports"""
    course = forms.ModelChoiceField(
        queryset=Course.objects.none(),
        required=False,
        empty_label="All Courses",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    level = forms.ChoiceField(
        choices=[('', 'All Levels')] + Student.LEVEL_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    def __init__(self, *args, **kwargs):
        lecturer = kwargs.pop('lecturer', None)
        super().__init__(*args, **kwargs)
        
        if lecturer:
            self.fields['course'].queryset = lecturer.courses.all()

class SearchForm(forms.Form):
    """General search form"""
    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search...'
        })
    )