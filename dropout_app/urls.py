from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),

    # Students
    path('students/', views.student_list, name='student_list'),
    path('students/<int:student_id>/', views.student_detail, name='student_detail'),
    path('students/<int:student_id>/predict/', views.predict_student, name='predict_student'),
    path('students/<int:student_id>/study-plan/', views.generate_study_plan_view, name='generate_study_plan'),
    path('students/<int:student_id>/intervene/', views.add_intervention, name='add_intervention'),
    path('students/<int:student_id>/note/', views.add_teacher_note, name='add_teacher_note'),
    path('students/<int:student_id>/goal/', views.add_goal, name='add_goal'),

    # Analytics
    path('analytics/', views.analytics, name='analytics'),

    # Reports
    path('reports/pdf/', views.export_report_pdf, name='export_pdf_all'),
    path('reports/pdf/<int:student_id>/', views.export_report_pdf, name='export_pdf_student'),
    path('reports/excel/', views.export_report_excel, name='export_excel'),

    # Notifications
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/<int:notif_id>/read/', views.mark_notification_read, name='mark_read'),
    path('api/notifications/count/', views.unread_notifications_count, name='notif_count'),

    # AI Features
    path('chat/', views.ai_chat, name='ai_chat'),
    path('voice/', views.voice_assistant, name='voice_assistant'),

    # Calendar
    path('calendar/', views.academic_calendar, name='academic_calendar'),

    # 🔥 NEW: Calendar Day Data API
    path('day-data/', views.day_data, name='day_data'),

    # Student features
    path('arrears/', views.arrear_portal, name='arrear_portal'),
    path('profile/', views.my_profile, name='my_profile'),

    # Interventions
    path('intervention/<int:intervention_id>/update/', views.update_intervention, name='update_intervention'),
    path('goals/<int:goal_id>/complete/', views.complete_goal, name='complete_goal'),

    # Admin API
    path('api/retrain/', views.retrain_model, name='retrain_model'),
    path('api/bulk-predict/', views.bulk_predict, name='bulk_predict'),
    path('api/stats/', views.api_dashboard_stats, name='api_stats'),
    path('upload-students/', views.bulk_upload_students, name='upload_students'),
    
    path('what-if/', views.what_if_api, name='what_if_api'),
    path('students/<int:student_id>/counterfactual/', views.counterfactual_api, name='counterfactual_api'),
]