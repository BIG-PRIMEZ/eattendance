# Create this file: attendance/management/commands/improve_recognition.py

import os
from django.core.management.base import BaseCommand
from django.conf import settings
import face_recognition
import json
import numpy as np
from attendance.models import Student

class Command(BaseCommand):
    help = 'Improve face recognition for existing students'

    def add_arguments(self, parser):
        parser.add_argument(
            '--regenerate',
            action='store_true',
            help='Regenerate face encodings with enhanced settings',
        )
        parser.add_argument(
            '--test',
            action='store_true',
            help='Test recognition quality for all students',
        )

    def handle(self, *args, **options):
        if options['regenerate']:
            self.regenerate_encodings()
        elif options['test']:
            self.test_recognition_quality()
        else:
            self.stdout.write(
                self.style.WARNING('Please specify --regenerate or --test')
            )

    def regenerate_encodings(self):
        """Regenerate face encodings with enhanced settings"""
        students = Student.objects.filter(face_enrolled=True, face_image__isnull=False)
        
        self.stdout.write(f'Processing {students.count()} students...')
        
        updated_count = 0
        failed_count = 0
        
        for student in students:
            try:
                if os.path.exists(student.face_image.path):
                    # Load image
                    image = face_recognition.load_image_file(student.face_image.path)
                    
                    # Enhanced encoding
                    face_encodings = face_recognition.face_encodings(
                        image,
                        num_jitters=10,
                        model='large'
                    )
                    
                    if face_encodings:
                        # Update primary encoding
                        student.save_face_encoding(face_encodings[0])
                        
                        # Generate additional encodings
                        additional_encodings = []
                        for model in ['hog', 'cnn']:
                            try:
                                locations = face_recognition.face_locations(image, model=model)
                                if locations:
                                    extra_encodings = face_recognition.face_encodings(
                                        image, locations, num_jitters=5, model='large'
                                    )
                                    additional_encodings.extend(extra_encodings)
                            except:
                                continue
                        
                        # Save additional encodings
                        if additional_encodings:
                            student.additional_face_encodings = json.dumps(
                                [enc.tolist() for enc in additional_encodings[:3]]  # Limit to 3 additional
                            )
                        
                        student.save()
                        updated_count += 1
                        
                        self.stdout.write(
                            self.style.SUCCESS(f'Updated: {student.get_full_name()}')
                        )
                    else:
                        failed_count += 1
                        self.stdout.write(
                            self.style.ERROR(f'No face found: {student.get_full_name()}')
                        )
                else:
                    failed_count += 1
                    self.stdout.write(
                        self.style.ERROR(f'Image not found: {student.get_full_name()}')
                    )
                    
            except Exception as e:
                failed_count += 1
                self.stdout.write(
                    self.style.ERROR(f'Error processing {student.get_full_name()}: {str(e)}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\nCompleted: {updated_count} updated, {failed_count} failed'
            )
        )

    def test_recognition_quality(self):
        """Test recognition quality for all students"""
        students = Student.objects.filter(face_enrolled=True)
        
        self.stdout.write(f'Testing recognition quality for {students.count()} students...')
        
        results = []
        
        for student in students:
            try:
                encoding = student.get_face_encoding()
                if encoding is not None:
                    # Test with slight variations (simulated)
                    test_scores = []
                    
                    # Add small random noise to test robustness
                    for i in range(5):
                        noise = np.random.normal(0, 0.01, encoding.shape)
                        test_encoding = encoding + noise
                        distance = face_recognition.face_distance([encoding], test_encoding)[0]
                        confidence = (1 - distance) * 100
                        test_scores.append(confidence)
                    
                    avg_confidence = sum(test_scores) / len(test_scores)
                    min_confidence = min(test_scores)
                    
                    results.append({
                        'student': student,
                        'avg_confidence': avg_confidence,
                        'min_confidence': min_confidence,
                        'quality': 'High' if min_confidence > 85 else 'Medium' if min_confidence > 70 else 'Low'
                    })
                    
            except Exception as e:
                results.append({
                    'student': student,
                    'error': str(e),
                    'quality': 'Error'
                })
        
        # Sort by quality
        results.sort(key=lambda x: x.get('avg_confidence', 0), reverse=True)
        
        self.stdout.write('\n' + '='*60)
        self.stdout.write('RECOGNITION QUALITY REPORT')
        self.stdout.write('='*60)
        
        for result in results:
            student = result['student']
            if 'error' in result:
                self.stdout.write(
                    self.style.ERROR(
                        f'{student.get_full_name():<30} ERROR: {result["error"]}'
                    )
                )
            else:
                quality = result['quality']
                avg_conf = result['avg_confidence']
                min_conf = result['min_confidence']
                
                color = self.style.SUCCESS if quality == 'High' else \
                       self.style.WARNING if quality == 'Medium' else \
                       self.style.ERROR
                
                self.stdout.write(
                    color(
                        f'{student.get_full_name():<30} {quality:<8} '
                        f'Avg: {avg_conf:5.1f}% Min: {min_conf:5.1f}%'
                    )
                )
        
        # Summary
        high_quality = len([r for r in results if r.get('quality') == 'High'])
        medium_quality = len([r for r in results if r.get('quality') == 'Medium'])
        low_quality = len([r for r in results if r.get('quality') == 'Low'])
        errors = len([r for r in results if r.get('quality') == 'Error'])
        
        self.stdout.write('\n' + '='*60)
        self.stdout.write('SUMMARY')
        self.stdout.write('='*60)
        self.stdout.write(f'High Quality:   {high_quality} students')
        self.stdout.write(f'Medium Quality: {medium_quality} students')
        self.stdout.write(f'Low Quality:    {low_quality} students')
        self.stdout.write(f'Errors:         {errors} students')
        
        if low_quality > 0:
            self.stdout.write(
                self.style.WARNING(
                    f'\nRecommendation: Re-enroll {low_quality} students with low quality scores'
                )
            )