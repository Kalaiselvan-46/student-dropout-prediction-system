"""
Management command to populate database with demo data.
Usage: python manage.py seed_demo
"""
import random
from datetime import date, timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from dropout_app.models import *


class Command(BaseCommand):
    help = 'Seed database with demo data for hackathon demonstration'

    def handle(self, *args, **options):
        self.stdout.write('🌱 Seeding demo data...')
        self._create_college()
        self._create_users()
        self._create_students()
        self._create_academic_data()
        self._create_calendar()
        self._run_predictions()
        self.stdout.write(self.style.SUCCESS('✅ Demo data seeded successfully!'))
        self.stdout.write('\n🔑 Login Credentials:')
        self.stdout.write('  Admin:   admin / admin123')
        self.stdout.write('  Teacher: teacher1 / teacher123')
        self.stdout.write('  Student: student1 / student123 (High Risk)')
        self.stdout.write('  Student: student5 / student123 (Low Risk)')

    def _create_college(self):
        self.college, _ = College.objects.get_or_create(
            code='SEC',
            defaults={'name': 'Sri Eshwar College of Engineering', 'email': 'info@sece.ac.in', 'phone': '04242351145'}
        )
        depts = [
            ('Computer Science Engineering', 'CSE'),
            ('Electronics and Communication', 'ECE'),
            ('Mechanical Engineering', 'MECH'),
            ('Civil Engineering', 'CIVIL'),
            ('Information Technology', 'IT'),
        ]
        self.departments = {}
        for name, code in depts:
            dept, _ = Department.objects.get_or_create(college=self.college, code=code, defaults={'name': name})
            self.departments[code] = dept

        # Subjects
        cse = self.departments['CSE']
        subject_data = [
            ('Data Structures', 'CS301', 3), ('Algorithms', 'CS302', 3),
            ('Database Systems', 'CS303', 3), ('Operating Systems', 'CS304', 3),
            ('Computer Networks', 'CS305', 5), ('Machine Learning', 'CS401', 5),
        ]
        self.subjects = []
        for name, code, sem in subject_data:
            s, _ = Subject.objects.get_or_create(department=cse, code=code, defaults={'name': name, 'semester': sem})
            self.subjects.append(s)

    def _create_users(self):
        # Admin
        admin_user, created = CustomUser.objects.get_or_create(
            username='admin',
            defaults={'email': 'admin@sece.ac.in', 'role': 'admin', 'college': self.college,
                      'first_name': 'System', 'last_name': 'Admin', 'is_staff': True, 'is_superuser': True}
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()

        # Teachers
        self.teachers = []
        for i in range(1, 4):
            t, created = CustomUser.objects.get_or_create(
                username=f'teacher{i}',
                defaults={'email': f'teacher{i}@sece.ac.in', 'role': 'teacher',
                          'college': self.college, 'first_name': f'Prof.', 'last_name': f'Teacher{i}'}
            )
            if created:
                t.set_password('teacher123')
                t.save()
            self.teachers.append(t)

    def _create_students(self):
        profiles = [
            ('student1', 'Rahul', 'Kumar', 'HIGH', 0.82),
            ('student2', 'Priya', 'Sharma', 'MEDIUM', 0.55),
            ('student3', 'Arun', 'Vijay', 'HIGH', 0.78),
            ('student4', 'Deepa', 'Ravi', 'MEDIUM', 0.45),
            ('student5', 'Karthik', 'Murugan', 'LOW', 0.15),
            ('student6', 'Anitha', 'Devi', 'LOW', 0.10),
            ('student7', 'Suresh', 'Babu', 'HIGH', 0.90),
            ('student8', 'Meena', 'Lakshmi', 'MEDIUM', 0.60),
            ('student9', 'Vijay', 'Mohan', 'LOW', 0.22),
            ('student10', 'Kavya', 'Nair', 'MEDIUM', 0.50),
        ]
        self.students = []
        cse = self.departments['CSE']

        for username, fname, lname, risk, prob in profiles:
            user, created = CustomUser.objects.get_or_create(
                username=username,
                defaults={'email': f'{username}@student.sece.ac.in', 'role': 'student',
                          'college': self.college, 'first_name': fname, 'last_name': lname}
            )
            if created:
                user.set_password('student123')
                user.save()

            roll = f'20CSE{profiles.index((username, fname, lname, risk, prob))+1:03d}'
            student, _ = Student.objects.get_or_create(
                user=user,
                defaults={
                    'roll_number': roll,
                    'department': cse,
                    'semester': random.choice([3, 4, 5, 6]),
                    'batch_year': 2022,
                    'gender': random.choice(['M', 'F']),
                    'parent_phone': f'9{random.randint(100000000, 999999999)}',
                    'parent_email': f'parent_{username}@gmail.com',
                    'socioeconomic_status': 'low' if risk == 'HIGH' else random.choice(['medium', 'high']),
                    'has_scholarship': risk == 'LOW',
                    'part_time_job': risk == 'HIGH',
                    'first_generation': risk == 'HIGH',
                    'distance_from_college': random.uniform(2, 50) if risk == 'HIGH' else random.uniform(1, 15),
                    'dropout_probability': prob * 100,
                    'risk_level': risk.lower(),
                    'engagement_score': 20 if risk == 'HIGH' else (60 if risk == 'MEDIUM' else 85),
                    'mental_health_score': 30 if risk == 'HIGH' else (65 if risk == 'MEDIUM' else 88),
                }
            )
            self.students.append(student)

    def _create_academic_data(self):
        today = timezone.now().date()
        for student in self.students:
            risk = student.risk_level

            # Attendance records (last 60 days)
            for i in range(60):
                day = today - timedelta(days=i)
                if day.weekday() < 5:  # weekdays only
                    for subject in self.subjects[:3]:
                        if not AttendanceRecord.objects.filter(student=student, subject=subject, date=day).exists():
                            att_rate = 0.55 if risk == 'high' else (0.80 if risk == 'medium' else 0.95)
                            status = 'present' if random.random() < att_rate else 'absent'
                            AttendanceRecord.objects.create(
                                student=student, subject=subject, date=day,
                                status=status, marked_by=self.teachers[0]
                            )

            # Academic records
            for subject in self.subjects:
                if not AcademicRecord.objects.filter(student=student, subject=subject, semester=student.semester).exists():
                    if risk == 'high':
                        internal = random.uniform(5, 20)
                        external = random.uniform(10, 35)
                    elif risk == 'medium':
                        internal = random.uniform(15, 28)
                        external = random.uniform(30, 55)
                    else:
                        internal = random.uniform(22, 30)
                        external = random.uniform(50, 70)
                    AcademicRecord.objects.create(
                        student=student, subject=subject,
                        semester=student.semester,
                        internal_marks=internal, external_marks=external, max_marks=100
                    )

            # Arrears for high risk
            if risk == 'high':
                for subject in random.sample(self.subjects, min(3, len(self.subjects))):
                    ArrearRecord.objects.get_or_create(
                        student=student, subject=subject, semester=student.semester - 1
                    )

            # Assignments
            for subj in self.subjects[:2]:
                assign, _ = Assignment.objects.get_or_create(
                    subject=subj,
                    title=f'{subj.name} - Assignment 1',
                    defaults={'due_date': timezone.now() + timedelta(days=7),
                              'created_by': self.teachers[0], 'description': 'Complete the given problems.'}
                )
                if not AssignmentSubmission.objects.filter(assignment=assign, student=student).exists():
                    submitted = risk != 'high' or random.random() > 0.5
                    sub_time = timezone.now() - timedelta(days=random.randint(1, 5)) if submitted else None
                    late = bool(sub_time and sub_time > assign.due_date)
                    AssignmentSubmission.objects.create(
                        assignment=assign, student=student,
                        submitted_at=sub_time, is_late=late
                    )

            # Interventions for high risk
            if risk == 'high':
                Intervention.objects.get_or_create(
                    student=student, intervention_type='counseling',
                    defaults={
                        'teacher': self.teachers[0],
                        'title': 'Academic Counseling Session',
                        'description': 'AI-detected high dropout risk. Schedule counseling immediately.',
                        'ai_suggested': True, 'status': 'pending'
                    }
                )

            # Risk history
            for d in range(5):
                base_prob = student.dropout_probability
                RiskHistory.objects.create(
                    student=student,
                    dropout_probability=max(0, base_prob + random.uniform(-5, 5)),
                    risk_level=student.risk_level,
                    risk_factors={}
                )

            # Notifications for teachers
            if risk == 'high':
                for teacher in self.teachers:
                    Notification.objects.get_or_create(
                        recipient=teacher,
                        student=student,
                        notification_type='risk_alert',
                        defaults={
                            'title': f'🚨 High Risk: {student.user.get_full_name()}',
                            'message': f'{student.roll_number} has {student.dropout_probability:.0f}% dropout probability.',
                        }
                    )

    def _create_calendar(self):
        events = [
            ('Mid Semester Exam', 'exam', date.today() + timedelta(days=15), None),
            ('Annual Day Holiday', 'holiday', date.today() + timedelta(days=20), None),
            ('Project Submission', 'assignment_due', date.today() + timedelta(days=10), None),
            ('Semester End Exam', 'exam', date.today() + timedelta(days=45), date.today() + timedelta(days=55)),
            ('Result Publication', 'result', date.today() + timedelta(days=75), None),
            ('Next Semester Start', 'semester_start', date.today() + timedelta(days=90), None),
            ('Technical Symposium', 'event', date.today() + timedelta(days=30), None),
        ]
        for title, etype, edate, eend in events:
            AcademicCalendar.objects.get_or_create(
                college=self.college, title=title, date=edate,
                defaults={'event_type': etype, 'end_date': eend, 'is_all_departments': True}
            )

    def _run_predictions(self):
        """Run initial predictions for all students."""
        import sys
        sys.path.insert(0, str(__file__).split('management')[0] + '../../')
        try:
            from utils.ml_engine import predict_dropout
            for student in self.students:
                result = predict_dropout(student)
                student.dropout_probability = result['probability']
                student.risk_level = result['risk_level']
                student.risk_factors = result['top_risk_factors']
                student.last_prediction_date = timezone.now()
                student.save(update_fields=['dropout_probability', 'risk_level', 'risk_factors', 'last_prediction_date'])
        except Exception as e:
            self.stdout.write(f'⚠️  Prediction skipped: {e}')
