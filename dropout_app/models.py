from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
import json


class CustomUser(AbstractUser):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('teacher', 'Teacher'),
        ('student', 'Student'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    phone = models.CharField(max_length=15, blank=True)
    college = models.ForeignKey('College', on_delete=models.SET_NULL, null=True, blank=True)
    profile_pic = models.ImageField(upload_to='profiles/', blank=True, null=True)

    def __str__(self):
        return f"{self.username} ({self.role})"

    @property
    def is_admin(self): return self.role == 'admin'
    @property
    def is_teacher(self): return self.role == 'teacher'
    @property
    def is_student_role(self): return self.role == 'student'


class College(models.Model):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, unique=True)
    address = models.TextField(blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=15, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self): return self.name


class Department(models.Model):
    college = models.ForeignKey(College, on_delete=models.CASCADE, related_name='departments')
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10)

    def __str__(self): return f"{self.college.code} - {self.name}"


class Subject(models.Model):
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='subjects')
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20)
    semester = models.IntegerField()
    credits = models.IntegerField(default=3)
    is_lab = models.BooleanField(default=False)

    def __str__(self): return f"{self.code} - {self.name}"


class Student(models.Model):
    GENDER_CHOICES = [('M', 'Male'), ('F', 'Female'), ('O', 'Other')]
    SEMESTER_CHOICES = [(i, f'Semester {i}') for i in range(1, 9)]

    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='student_profile')
    roll_number = models.CharField(max_length=20, unique=True)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True)
    semester = models.IntegerField(choices=SEMESTER_CHOICES, default=1)
    batch_year = models.IntegerField()
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, default='M')
    date_of_birth = models.DateField(null=True, blank=True)
    parent_name = models.CharField(max_length=100, blank=True)
    parent_phone = models.CharField(max_length=15, blank=True)
    parent_email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    socioeconomic_status = models.CharField(max_length=20,
        choices=[('low','Low'),('medium','Medium'),('high','High')], default='medium')
    has_scholarship = models.BooleanField(default=False)
    part_time_job = models.BooleanField(default=False)
    distance_from_college = models.FloatField(default=0)
    first_generation = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Risk fields (updated by ML model)
    dropout_probability = models.FloatField(default=0.0)
    risk_level = models.CharField(max_length=10,
        choices=[('low','Low'),('medium','Medium'),('high','High')], default='low')
    last_prediction_date = models.DateTimeField(null=True, blank=True)
    risk_factors = models.JSONField(default=dict)
    engagement_score = models.FloatField(default=100.0)
    mental_health_score = models.FloatField(default=100.0)

    def __str__(self): return f"{self.roll_number} - {self.user.get_full_name()}"

    @property
    def risk_color(self):
        return {'low': 'success', 'medium': 'warning', 'high': 'danger'}.get(self.risk_level, 'secondary')

    @property
    def attendance_percentage(self):
        records = self.attendance_records.all()
        if not records: return 0
        present = records.filter(status='present').count()
        return round((present / records.count()) * 100, 1)

    @property
    def avg_marks_percentage(self):
        records = self.academic_records.all()
        if not records: return 60.0
        total_pct = sum((r.total_marks / r.max_marks) * 100 for r in records if r.max_marks)
        return round(total_pct / records.count(), 1) if records.count() else 60.0


class AcademicRecord(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='academic_records')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    semester = models.IntegerField()
    internal_marks = models.FloatField(default=0)
    external_marks = models.FloatField(default=0)
    total_marks = models.FloatField(default=0)
    max_marks = models.FloatField(default=100)
    grade = models.CharField(max_length=5, blank=True)
    is_arrear = models.BooleanField(default=False)
    exam_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['student', 'subject', 'semester']

    def __str__(self): return f"{self.student.roll_number} - {self.subject.code} - Sem {self.semester}"

    def save(self, *args, **kwargs):
        self.total_marks = self.internal_marks + self.external_marks
        percentage = (self.total_marks / self.max_marks) * 100
        if percentage >= 90: self.grade = 'O'
        elif percentage >= 80: self.grade = 'A+'
        elif percentage >= 70: self.grade = 'A'
        elif percentage >= 60: self.grade = 'B+'
        elif percentage >= 50: self.grade = 'B'
        elif percentage >= 40: self.grade = 'C'
        else:
            self.grade = 'F'
            self.is_arrear = True
        super().save(*args, **kwargs)


class AttendanceRecord(models.Model):
    STATUS_CHOICES = [('present','Present'),('absent','Absent'),('late','Late'),('excused','Excused')]
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendance_records')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='present')
    marked_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    face_recognized = models.BooleanField(default=False)
    geo_latitude = models.FloatField(null=True, blank=True)
    geo_longitude = models.FloatField(null=True, blank=True)
    remarks = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = ['student', 'subject', 'date']

    def __str__(self): return f"{self.student.roll_number} - {self.date} - {self.status}"


class Assignment(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='assignments')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    due_date = models.DateTimeField()
    max_marks = models.FloatField(default=10)
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    study_material = models.FileField(upload_to='materials/', blank=True, null=True)

    def __str__(self): return f"{self.subject.code} - {self.title}"


class AssignmentSubmission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='submissions')
    submitted_at = models.DateTimeField(null=True, blank=True)
    file = models.FileField(upload_to='submissions/', blank=True, null=True)
    marks_obtained = models.FloatField(null=True, blank=True)
    is_late = models.BooleanField(default=False, null=True)
    feedback = models.TextField(blank=True)

    class Meta:
        unique_together = ['assignment', 'student']

    def save(self, *args, **kwargs):
        if self.submitted_at and self.submitted_at > self.assignment.due_date:
            self.is_late = True
        super().save(*args, **kwargs)


class Intervention(models.Model):
    TYPE_CHOICES = [
        ('counseling', 'Counseling Session'),
        ('extra_class', 'Extra Class'),
        ('mentorship', 'Mentorship'),
        ('parent_meeting', 'Parent Meeting'),
        ('peer_support', 'Peer Support'),
        ('financial_aid', 'Financial Aid'),
        ('medical', 'Medical Support'),
        ('other', 'Other'),
    ]
    STATUS_CHOICES = [('pending','Pending'),('in_progress','In Progress'),('completed','Completed'),('cancelled','Cancelled')]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='interventions')
    teacher = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    intervention_type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    description = models.TextField()
    scheduled_date = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    outcome = models.TextField(blank=True)
    ai_suggested = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self): return f"{self.student.roll_number} - {self.intervention_type}"


class TeacherNote(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='teacher_notes')
    teacher = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    note = models.TextField()
    is_private = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self): return f"Note for {self.student.roll_number} by {self.teacher}"


class StudyPlan(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='study_plans')
    title = models.CharField(max_length=200)
    generated_by_ai = models.BooleanField(default=True)
    plan_data = models.JSONField(default=dict)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self): return f"Study Plan: {self.student.roll_number} - {self.title}"


class Goal(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='goals')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    target_date = models.DateField()
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self): return f"{self.student.roll_number} - {self.title}"


class Notification(models.Model):
    TYPE_CHOICES = [
        ('risk_alert', '🚨 Risk Alert'),
        ('attendance', '📅 Attendance'),
        ('assignment', '📝 Assignment'),
        ('intervention', '🤝 Intervention'),
        ('grade', '📊 Grade'),
        ('system', '⚙️ System'),
        ('emergency', '🆘 Emergency'),
    ]
    recipient = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self): return f"{self.recipient.username} - {self.title}"


class LMSActivity(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='lms_activities')
    activity_type = models.CharField(max_length=50,
        choices=[('login','Login'),('video_watch','Video Watch'),('quiz','Quiz'),
                 ('forum_post','Forum Post'),('resource_download','Resource Download')])
    duration_minutes = models.IntegerField(default=0)
    timestamp = models.DateTimeField(auto_now_add=True)
    session_id = models.CharField(max_length=100, blank=True)

    def __str__(self): return f"{self.student.roll_number} - {self.activity_type}"


class RiskHistory(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='risk_history')
    dropout_probability = models.FloatField()
    risk_level = models.CharField(max_length=10)
    risk_factors = models.JSONField(default=dict)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-recorded_at']

    def __str__(self): return f"{self.student.roll_number} - {self.dropout_probability:.1%} @ {self.recorded_at.date()}"


class AcademicCalendar(models.Model):
    EVENT_TYPES = [
        ('exam', '📝 Exam'),
        ('holiday', '🎉 Holiday'),
        ('assignment_due', '📋 Assignment Due'),
        ('semester_start', '🎓 Semester Start'),
        ('semester_end', '🏁 Semester End'),
        ('result', '📊 Result'),
        ('event', '🎪 Event'),
    ]
    college = models.ForeignKey(College, on_delete=models.CASCADE, related_name='calendar_events')
    title = models.CharField(max_length=200)
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES)
    date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    description = models.TextField(blank=True)
    semester = models.IntegerField(null=True, blank=True)
    is_all_departments = models.BooleanField(default=True)
    departments = models.ManyToManyField(Department, blank=True)

    class Meta:
        ordering = ['date']

    def __str__(self): return f"{self.title} - {self.date}"


class ChatMessage(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='chat_messages')
    message = models.TextField()
    response = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']


class ArrearRecord(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='arrear_records')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    semester = models.IntegerField()
    cleared = models.BooleanField(default=False)
    cleared_date = models.DateField(null=True, blank=True)
    attempt_count = models.IntegerField(default=1)
    study_material = models.FileField(upload_to='arrear_materials/', blank=True, null=True)

    def __str__(self): return f"{self.student.roll_number} - {self.subject.name} - Sem {self.semester}"


class Mentor(models.Model):
    teacher = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='mentees')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='mentors')
    assigned_date = models.DateField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    def __str__(self): return f"{self.teacher.username} mentors {self.student.roll_number}"
