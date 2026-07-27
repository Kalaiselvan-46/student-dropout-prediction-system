from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import *


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'first_name', 'last_name', 'role', 'college']
    list_filter = ['role', 'college']
    fieldsets = UserAdmin.fieldsets + (
        ('Custom Fields', {'fields': ('role', 'phone', 'college', 'profile_pic')}),
    )


@admin.register(College)
class CollegeAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'email', 'phone']


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'college']


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['roll_number', 'user', 'department', 'semester', 'risk_level', 'dropout_probability']
    list_filter = ['risk_level', 'department', 'semester']
    search_fields = ['roll_number', 'user__first_name', 'user__last_name']
    readonly_fields = ['dropout_probability', 'risk_level', 'last_prediction_date']


@admin.register(AcademicRecord)
class AcademicRecordAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'semester', 'total_marks', 'grade', 'is_arrear']
    list_filter = ['semester', 'grade', 'is_arrear']


@admin.register(AttendanceRecord)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'date', 'status']
    list_filter = ['status', 'date']


@admin.register(Intervention)
class InterventionAdmin(admin.ModelAdmin):
    list_display = ['student', 'intervention_type', 'status', 'teacher', 'created_at']
    list_filter = ['status', 'intervention_type']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['recipient', 'title', 'notification_type', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read']


@admin.register(AcademicCalendar)
class AcademicCalendarAdmin(admin.ModelAdmin):
    list_display = ['title', 'event_type', 'date', 'college', 'semester']
    list_filter = ['event_type', 'college']


admin.site.register(Subject)
admin.site.register(Assignment)
admin.site.register(AssignmentSubmission)
admin.site.register(StudyPlan)
admin.site.register(Goal)
admin.site.register(TeacherNote)
admin.site.register(LMSActivity)
admin.site.register(RiskHistory)
admin.site.register(ArrearRecord)
admin.site.register(Mentor)
