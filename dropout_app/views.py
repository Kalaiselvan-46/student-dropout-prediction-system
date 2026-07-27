"""
Views for Dropout Prediction System
"""
import json
import io
import os
from datetime import datetime, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse, FileResponse
from django.db.models import Avg, Count, Q, F
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.core.mail import send_mail
from django.conf import settings

from .models import *
from utils.ml_engine import predict_dropout, generate_study_plan, calculate_engagement_score, train_model
from utils.suggestion_engine import suggest

import sys
sys.path.insert(0, str(settings.BASE_DIR))


# ─── AUTH VIEWS ───────────────────────────────────────────────────────────────

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')
        messages.error(request, 'Invalid username or password')
    return render(request, 'dropout_app/login.html')


@login_required
def logout_view(request):
    logout(request)
    return redirect('login')


# ─── DASHBOARD ────────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    user = request.user
    ctx = {'user': user}

    if user.is_admin:
        students = Student.objects.all()
        ctx.update({
            'total_students': students.count(),
            'high_risk': students.filter(risk_level='high').count(),
            'medium_risk': students.filter(risk_level='medium').count(),
            'low_risk': students.filter(risk_level='low').count(),
            'recent_alerts': Notification.objects.filter(
                notification_type='risk_alert').order_by('-created_at')[:10],
            'departments': Department.objects.annotate(
                student_count=Count('student'),
                high_risk_count=Count('student', filter=Q(student__risk_level='high'))
            ),
            'recent_interventions': Intervention.objects.order_by('-created_at')[:5],
        })

    elif user.is_teacher:
        # Teacher sees their department/assigned students
        my_students = Student.objects.filter(department__college=user.college)
        ctx.update({
            'my_students': my_students.count(),
            'high_risk': my_students.filter(risk_level='high').count(),
            'medium_risk': my_students.filter(risk_level='medium').count(),
            'priority_students': my_students.filter(risk_level='high').order_by('-dropout_probability')[:10],
            'pending_interventions': Intervention.objects.filter(
                teacher=user, status='pending').count(),
            'unread_notifications': user.notifications.filter(is_read=False).count(),
        })

    elif user.is_student_role:
        try:
            student = user.student_profile
            upcoming_events = AcademicCalendar.objects.filter(
                date__gte=timezone.now().date()).order_by('date')[:5]
            assignments_due = Assignment.objects.filter(
                subject__department=student.department,
                due_date__gte=timezone.now()
            ).order_by('due_date')[:5]
            ctx.update({
                'student': student,
                'upcoming_events': upcoming_events,
                'assignments_due': assignments_due,
                'goals': student.goals.filter(is_completed=False),
                'arrears': student.arrear_records.filter(cleared=False),
                'study_plans': student.study_plans.filter(is_active=True).first(),
                'notifications': user.notifications.filter(is_read=False)[:5],
            })
        except Student.DoesNotExist:
            pass

    return render(request, 'dropout_app/dashboard.html', ctx)


# ─── STUDENT VIEWS ────────────────────────────────────────────────────────────

@login_required
def student_list(request):
    students = Student.objects.select_related('user', 'department').all()

    # Filters
    risk = request.GET.get('risk')
    dept = request.GET.get('department')
    sem = request.GET.get('semester')
    search = request.GET.get('search')

    if risk:
        students = students.filter(risk_level=risk)
    if dept:
        students = students.filter(department_id=dept)
    if sem:
        students = students.filter(semester=sem)
    if search:
        students = students.filter(
            Q(user__first_name__icontains=search) |
            Q(user__last_name__icontains=search) |
            Q(roll_number__icontains=search)
        )

    departments = Department.objects.all()
    return render(request, 'dropout_app/student_list.html', {
        'students': students,
        'departments': departments,
        'risk_filter': risk,
        'search': search,
    })


@login_required
def student_detail(request, student_id):
    student = get_object_or_404(Student, id=student_id)

    # Check permissions
    if request.user.is_student_role:
        if not hasattr(request.user, 'student_profile') or request.user.student_profile != student:
            return redirect('my_profile')

    # Academic records
    records = student.academic_records.select_related('subject').order_by('semester', 'subject__name')
    semester_stats = records.values('semester').annotate(avg_marks=Avg('total_marks'))

    # Attendance by subject
    att_by_subject = student.attendance_records.values('subject__name').annotate(
        total=Count('id'),
        present=Count('id', filter=Q(status='present'))
    )

    # Risk history for trend chart
    risk_history = student.risk_history.order_by('recorded_at')[:20]

    # Interventions
    interventions = student.interventions.order_by('-created_at')[:10]
    teacher_notes = student.teacher_notes.order_by('-created_at')[:10]

    # Arrear records
    arrears = student.arrear_records.filter(cleared=False)

    # Academic calendar
    if student.department and student.department.college:
        calendar_events = AcademicCalendar.objects.filter(
            college=student.department.college,
            date__gte=timezone.now().date()
        ).order_by('date')[:10]
    else:
        calendar_events = []

    ctx = {
        'student': student,
        'records': records,
        'semester_stats': list(semester_stats),
        'att_by_subject': list(att_by_subject),
        'risk_history': list(risk_history.values('dropout_probability', 'risk_level', 'recorded_at')),
        'interventions': interventions,
        'teacher_notes': teacher_notes,
        'arrears': arrears,
        'calendar_events': calendar_events,
    }
    return render(request, 'dropout_app/student_detail.html', ctx)


@login_required
def predict_student(request, student_id):
    """Run ML prediction for a student."""
    student = get_object_or_404(Student, id=student_id)

    result = predict_dropout(student)

    # Update student record
    student.dropout_probability = result['probability']
    student.risk_level = result['risk_level']
    student.risk_factors = result['top_risk_factors']
    student.last_prediction_date = timezone.now()
    student.save()

    # Save to history
    RiskHistory.objects.create(
        student=student,
        dropout_probability=result['probability'],
        risk_level=result['risk_level'],
        risk_factors=result['top_risk_factors']
    )

    # 🔥 HANDLE ALERTS (SAFE)
    if result['risk_level'] == 'high':
        try:
            _send_high_risk_alert(student, result)
        except Exception as e:
            print("Alert error:", e)

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'result': result})

    messages.success(
        request,
        f'Prediction updated: {result["risk_level"].upper()} risk ({result["probability"]}%)'
    )
    return redirect('student_detail', student_id=student_id)

def _send_high_risk_alert(student, result):
    """Send notifications and email alerts safely."""

    # 🔔 In-app notification for teachers
    teachers = CustomUser.objects.filter(
        role='teacher',
        college=student.department.college if student.department else None
    )

    for teacher in teachers:
        Notification.objects.create(
            recipient=teacher,
            notification_type='risk_alert',
            title=f'🚨 High Risk Alert: {student.user.get_full_name()}',
            message=f'Student {student.roll_number} has a dropout probability of {result["probability"]}%. Immediate intervention recommended.',
            student=student
        )

    # 🔔 Notification for student (NEW 🔥)
    Notification.objects.create(
        recipient=student.user,
        notification_type='risk_alert',
        title='⚠️ High Dropout Risk',
        message=f'Your dropout probability is {result["probability"]}%. Please take action.'
    )

    # 📩 EMAIL (SAFE + REAL EMAIL)
    if settings.EMAIL_HOST_USER and student.user.email:
        try:
            send_mail(
                subject=f'🚨 High Dropout Risk Alert',
                message=(
                    f'Hello {student.user.get_full_name()},\n\n'
                    f'Your dropout probability is {result["probability"]}%.\n\n'
                    f'Top Risk Factors:\n' +
                    '\n'.join([f['factor'] for f in result.get('explanations', [])])
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[student.user.email],  # 🔥 REAL STUDENT EMAIL
                fail_silently=True,
            )
        except Exception as e:
            print("Email failed:", e)

# ─── ANALYTICS ────────────────────────────────────────────────────────────────

@login_required
def analytics(request):
    students = Student.objects.all()

    # Risk distribution
    risk_dist = {
        'low': students.filter(risk_level='low').count(),
        'medium': students.filter(risk_level='medium').count(),
        'high': students.filter(risk_level='high').count(),
    }

    # Department-wise analysis
    dept_analysis = Department.objects.annotate(
        total=Count('student'),
        high_risk=Count('student', filter=Q(student__risk_level='high')),
        avg_prob=Avg('student__dropout_probability')
    )

    # Semester-wise
    sem_analysis = Student.objects.values('semester').annotate(
        count=Count('id'),
        avg_risk=Avg('dropout_probability')
    ).order_by('semester')

    # Attendance vs marks correlation data
    scatter_data = list(students.values('dropout_probability',
                                         'engagement_score',
                                         'risk_level')[:100])

    ctx = {
        'risk_dist': risk_dist,
        'dept_analysis': dept_analysis,
        'sem_analysis': list(sem_analysis),
        'scatter_data': json.dumps(scatter_data),
        'total_students': students.count(),
        'avg_risk': students.aggregate(avg=Avg('dropout_probability'))['avg'] or 0,
    }
    return render(request, 'dropout_app/analytics.html', ctx)


# ─── INTERVENTION ─────────────────────────────────────────────────────────────

@login_required
def add_intervention(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    if request.method == 'POST':
        Intervention.objects.create(
            student=student,
            teacher=request.user,
            intervention_type=request.POST.get('type'),
            title=request.POST.get('title'),
            description=request.POST.get('description'),
            scheduled_date=request.POST.get('scheduled_date') or None,
        )
        messages.success(request, 'Intervention added successfully.')
    return redirect('student_detail', student_id=student_id)


@login_required
def update_intervention(request, intervention_id):
    intervention = get_object_or_404(Intervention, id=intervention_id)
    if request.method == 'POST':
        intervention.status = request.POST.get('status', intervention.status)
        intervention.outcome = request.POST.get('outcome', '')
        intervention.save()
        return JsonResponse({'success': True})
    return JsonResponse({'error': 'Invalid method'}, status=405)


@login_required
def add_teacher_note(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    if request.method == 'POST':
        TeacherNote.objects.create(
            student=student,
            teacher=request.user,
            note=request.POST.get('note'),
            is_private=request.POST.get('is_private') == 'on'
        )
        messages.success(request, 'Note added.')
    return redirect('student_detail', student_id=student_id)


# ─── STUDY PLAN & GOALS ────────────────────────────────────────────────────────

@login_required
def generate_study_plan_view(request, student_id):
    student = get_object_or_404(Student, id=student_id)

    weak_subjects = list(
        student.academic_records.filter(grade='F').values_list('subject__name', flat=True)[:5]
    )
    if not weak_subjects:
        weak_subjects = ['Mathematics', 'Physics', 'English']

    plan_data = generate_study_plan(student, weak_subjects)

    from datetime import date
    plan = StudyPlan.objects.create(
        student=student,
        title=f'AI Study Plan - {date.today().strftime("%B %Y")}',
        generated_by_ai=True,
        plan_data=plan_data,
        start_date=date.today(),
        end_date=date.today() + timedelta(days=30),
    )

    return JsonResponse({'success': True, 'plan': plan_data, 'plan_id': plan.id})


@login_required
def add_goal(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    if request.method == 'POST':
        Goal.objects.create(
            student=student,
            title=request.POST.get('title'),
            description=request.POST.get('description', ''),
            target_date=request.POST.get('target_date'),
        )
        messages.success(request, 'Goal added!')
    return redirect('student_detail', student_id=student_id)


@login_required
def complete_goal(request, goal_id):
    goal = get_object_or_404(Goal, id=goal_id)
    goal.is_completed = True
    goal.completed_at = timezone.now()
    goal.save()
    return JsonResponse({'success': True})


# ─── REPORTS ──────────────────────────────────────────────────────────────────

@login_required
def export_report_pdf(request, student_id=None):
    """Export student or all-students PDF report."""
    try:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
        from reportlab.lib.enums import TA_CENTER, TA_LEFT

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=0.5*inch)
        styles = getSampleStyleSheet()
        story = []

        title_style = ParagraphStyle('Title', parent=styles['Title'],
            fontSize=18, textColor=colors.HexColor('#1a237e'), alignment=TA_CENTER)
        heading_style = ParagraphStyle('Heading', parent=styles['Heading2'],
            fontSize=12, textColor=colors.HexColor('#283593'))
        normal_style = styles['Normal']

        story.append(Paragraph('🎓 Dropout Prediction System', title_style))
        story.append(Paragraph(f'Generated: {datetime.now().strftime("%d %B %Y, %I:%M %p")}', normal_style))
        story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#1a237e')))
        story.append(Spacer(1, 0.2*inch))

        if student_id:
            student = get_object_or_404(Student, id=student_id)
            story.append(Paragraph(f'Student Report: {student.user.get_full_name()}', heading_style))

            data = [
                ['Roll Number', student.roll_number],
                ['Name', student.user.get_full_name()],
                ['Department', str(student.department)],
                ['Semester', str(student.semester)],
                ['Risk Level', student.risk_level.upper()],
                ['Dropout Probability', f'{student.dropout_probability:.1f}%'],
                ['Attendance', f'{student.attendance_percentage}%'],
                ['Engagement Score', f'{student.engagement_score}/100'],
            ]
            t = Table(data, colWidths=[2*inch, 4*inch])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#e8eaf6')),
                ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
                ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (1,0), (1,-1), [colors.white, colors.HexColor('#f5f5f5')]),
            ]))
            story.append(t)
        else:
            story.append(Paragraph('All Students Risk Report', heading_style))
            story.append(Spacer(1, 0.1*inch))

            students = Student.objects.select_related('user', 'department').all()
            headers = ['Roll No', 'Name', 'Department', 'Sem', 'Risk', 'Probability', 'Attendance']
            rows = [headers]
            for s in students:
                risk_label = s.risk_level.upper()
                rows.append([
                    s.roll_number,
                    s.user.get_full_name()[:20],
                    str(s.department)[:15] if s.department else '-',
                    str(s.semester),
                    risk_label,
                    f'{s.dropout_probability:.1f}%',
                    f'{s.attendance_percentage}%',
                ])

            t = Table(rows)
            t.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a237e')),
                ('TEXTCOLOR', (0,0), (-1,0), colors.white),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('GRID', (0,0), (-1,-1), 0.25, colors.grey),
                ('FONTSIZE', (0,0), (-1,-1), 8),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f5f5f5')]),
            ]))
            story.append(t)

        doc.build(story)
        buffer.seek(0)

        fname = f'student_{student_id}_report.pdf' if student_id else 'all_students_report.pdf'
        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{fname}"'
        return response

    except ImportError:
        return HttpResponse('ReportLab not installed. Run: pip install reportlab', status=500)


@login_required
def export_report_excel(request):
    """Export all students data to Excel."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Student Risk Report'

        headers = ['Roll No', 'Name', 'Department', 'Semester', 'Risk Level',
                   'Dropout %', 'Attendance %', 'Engagement Score', 'Arrears', 'Last Updated']
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(start_color='1a237e', end_color='1a237e', fill_type='solid')
            cell.alignment = Alignment(horizontal='center')

        students = Student.objects.select_related('user', 'department').all()
        color_map = {'high': 'FFCDD2', 'medium': 'FFF9C4', 'low': 'C8E6C9'}

        for row, s in enumerate(students, 2):
            data = [
                s.roll_number, s.user.get_full_name(),
                str(s.department) if s.department else '-',
                s.semester, s.risk_level.upper(),
                f'{s.dropout_probability:.1f}', f'{s.attendance_percentage}',
                s.engagement_score,
                s.arrear_records.filter(cleared=False).count(),
                s.last_prediction_date.strftime('%Y-%m-%d') if s.last_prediction_date else '-'
            ]
            fill = PatternFill(start_color=color_map.get(s.risk_level, 'FFFFFF'),
                               end_color=color_map.get(s.risk_level, 'FFFFFF'), fill_type='solid')
            for col, val in enumerate(data, 1):
                cell = ws.cell(row=row, column=col, value=val)
                cell.fill = fill

        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = 18

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        response = HttpResponse(buffer,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="dropout_report.xlsx"'
        return response

    except ImportError:
        return HttpResponse('openpyxl not installed', status=500)


# ─── NOTIFICATIONS ────────────────────────────────────────────────────────────

@login_required
def notifications_view(request):
    notifs = request.user.notifications.all()
    notifs.filter(is_read=False).update(is_read=True)
    return render(request, 'dropout_app/notifications.html', {'notifications': notifs})


@login_required
def mark_notification_read(request, notif_id):
    Notification.objects.filter(id=notif_id, recipient=request.user).update(is_read=True)
    return JsonResponse({'success': True})


@login_required
def unread_notifications_count(request):
    count = request.user.notifications.filter(is_read=False).count()
    return JsonResponse({'count': count})


# ─── AI CHATBOT ───────────────────────────────────────────────────────────────

@login_required
@require_POST
def ai_chat(request):
    data = json.loads(request.body)
    user_message = data.get('message', '')

    try:
        student = request.user.student_profile
    except Exception:
        student = None

    # Build context-aware response without external API
    response = _rule_based_chatbot(user_message, student)

    if student:
        ChatMessage.objects.create(
            student=student,
            message=user_message,
            response=response
        )

    return JsonResponse({'response': response})


def _rule_based_chatbot(message, student=None):
    """Rule-based chatbot for student support."""
    msg = message.lower()

    if any(w in msg for w in ['attendance', 'absent', 'present']):
        if student:
            return f"Your current attendance is {student.attendance_percentage}%. You need at least 75% to be eligible for exams. {'You are on track! ✅' if student.attendance_percentage >= 75 else '⚠️ Please attend more classes!'}"
        return "Attendance should be maintained above 75% to be eligible for exams. Contact your teacher if you've missed classes due to medical reasons."

    elif any(w in msg for w in ['arrear', 'fail', 'backlogs']):
        if student:
            arrears = student.arrear_records.filter(cleared=False).count()
            return f"You have {arrears} active arrear(s). Check your student portal to access study materials for arrear subjects. Focus on these first — clearing arrears reduces your dropout risk significantly!"
        return "Arrears are subjects where you scored below the passing mark. You need to appear in the supplementary exam to clear them."

    elif any(w in msg for w in ['study plan', 'how to study', 'study tips']):
        return "📚 Here are some personalized tips:\n1. Use Pomodoro technique: 25 min study + 5 min break\n2. Review your weakest subjects daily\n3. Form a study group with 2-3 friends\n4. Complete assignments before the due date\n5. Ask your teacher for extra materials if needed!"

    elif any(w in msg for w in ['stress', 'anxiety', 'mental', 'depressed', 'sad', 'help']):
        return "💙 I hear you. It's okay to feel stressed during exams. Please talk to your college counselor — they're there to help! Also: take breaks, sleep 7-8 hours, eat well, and talk to friends/family. You're not alone! 🌟"

    elif any(w in msg for w in ['assignment', 'due', 'deadline', 'submit']):
        return "📋 Check the 'My Dashboard' for upcoming assignment deadlines. Set up reminders 2 days before the due date. Submit even an incomplete assignment on time — late submissions reduce your engagement score!"

    elif any(w in msg for w in ['exam', 'schedule', 'timetable', 'date']):
        return "📅 Exam schedules are posted on the Academic Calendar. Check your dashboard for upcoming dates. Start revision at least 2 weeks before exams for best results!"

    elif any(w in msg for w in ['marks', 'grade', 'score', 'result']):
        if student:
            records = student.academic_records.order_by('-semester').first()
            if records:
                return f"Your latest academic record shows {records.grade} grade in {records.subject.name}. Keep pushing — consistency is key! 💪"
        return "Check your academic records in the 'My Profile' section for detailed marks and grades."

    elif any(w in msg for w in ['scholarship', 'fee', 'financial']):
        return "💰 For financial support, contact the college administrative office. Scholarships are available for students with good academic performance. Check the college notice board or website for current schemes."

    else:
        return f"👋 Hello! I'm your AI study assistant. I can help you with:\n• 📅 Attendance queries\n• 📚 Study planning\n• 📊 Understanding your marks\n• ⚠️ Arrear guidance\n• 💙 Mental wellness tips\n\nWhat would you like to know?"


# ─── VOICE SUPPORT ────────────────────────────────────────────────────────────

@login_required
def voice_assistant(request):
    """Returns TTS text for voice response."""
    student = getattr(request.user, 'student_profile', None)
    if not student:
        return JsonResponse({'text': 'Voice assistant is available for students only.'})

    quick_info = (
        f"Hello {request.user.first_name}. "
        f"Your current attendance is {student.attendance_percentage} percent. "
        f"Your dropout risk level is {student.risk_level}. "
        f"You have {student.arrear_records.filter(cleared=False).count()} pending arrears. "
        f"Keep up the good work!"
    )
    return JsonResponse({'text': quick_info})


# ─── ACADEMIC CALENDAR ────────────────────────────────────────────────────────

@login_required
def academic_calendar(request):
    college = request.user.college
    if not college and request.user.is_student_role:
        try:
            college = request.user.student_profile.department.college
        except Exception:
            pass

    events = AcademicCalendar.objects.filter(college=college) if college else AcademicCalendar.objects.all()
    events_json = []
    color_map = {
        'exam': '#e53935',
        'holiday': '#43a047',
        'assignment_due': '#fb8c00',
        'semester_start': '#1e88e5',
        'semester_end': '#8e24aa',
        'result': '#00897b',
        'event': '#6d4c41',
    }
    for e in events:
        events_json.append({
            'title': e.title,
            'start': e.date.isoformat(),
            'end': e.end_date.isoformat() if e.end_date else e.date.isoformat(),
            'color': color_map.get(e.event_type, '#1e88e5'),
            'description': e.description,
        })

    return render(request, 'dropout_app/calendar.html', {
        'events_json': json.dumps(events_json),
        'upcoming': AcademicCalendar.objects.filter(date__gte=timezone.now().date()).order_by('date')[:10]
    })


# ─── ARREAR PORTAL ────────────────────────────────────────────────────────────

@login_required
def arrear_portal(request):
    """Student arrear portal with study materials."""
    if not request.user.is_student_role:
        return redirect('dashboard')
    student = request.user.student_profile
    arrears = student.arrear_records.filter(cleared=False).select_related('subject')
    cleared = student.arrear_records.filter(cleared=True).select_related('subject')
    return render(request, 'dropout_app/arrear_portal.html', {
        'student': student,
        'arrears': arrears,
        'cleared': cleared,
    })


# ─── MY PROFILE (student) ────────────────────────────────────────────────────

@login_required
def my_profile(request):
    if not request.user.is_student_role:
        return redirect('dashboard')
    try:
        student = request.user.student_profile
        return redirect('student_detail', student_id=student.id)
    except Student.DoesNotExist:
        return render(request, 'dropout_app/no_profile.html')


# ─── ADMIN API ────────────────────────────────────────────────────────────────

@login_required
def retrain_model(request):
    if not request.user.is_admin:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    train_model()
    return JsonResponse({'success': True, 'message': 'Model retrained successfully!'})


@login_required
def bulk_predict(request):
    """Run predictions for all students."""
    if not request.user.is_admin:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    students = Student.objects.all()
    updated = 0
    for student in students:
        try:
            result = predict_dropout(student)
            student.dropout_probability = result['probability']
            student.risk_level = result['risk_level']
            student.risk_factors = result['top_risk_factors']
            student.last_prediction_date = timezone.now()
            student.save(update_fields=['dropout_probability', 'risk_level', 'risk_factors', 'last_prediction_date'])
            updated += 1
        except Exception:
            pass
    return JsonResponse({'success': True, 'updated': updated})


import openpyxl
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import CustomUser, Student

def bulk_upload_students(request):
    if request.method == "POST" and request.FILES.get("file"):
        try:
            file = request.FILES["file"]
            wb = openpyxl.load_workbook(file)
            sheet = wb.active

            count = 0

            for row in sheet.iter_rows(min_row=2, values_only=True):
                if not row:
                    continue

                username, password, email, roll, dept_id, parent_email, batch_year = row

                # ⚠️ skip empty rows
                if not username or not email:
                    continue

                # ⚠️ avoid duplicate users
                if CustomUser.objects.filter(username=username).exists():
                    continue

                user = CustomUser.objects.create_user(
                    username=username,
                    password=password or "1234",
                    email=email
                )

                Student.objects.create(
                    user=user,
                    roll_number=roll,
                    department_id=dept_id or 1,
                    parent_email=parent_email,
                    batch_year=batch_year
                    
                )

                count += 1

            messages.success(request, f"{count} students uploaded successfully ✅")
            return redirect('student_list')

        except Exception as e:
            messages.error(request, f"Error: {str(e)}")
            print("UPLOAD ERROR:", e)

    return render(request, 'dropout_app/upload.html')

@login_required
def api_dashboard_stats(request):
    """JSON API for dashboard charts."""
    students = Student.objects.all()
    data = {
        'risk_distribution': {
            'low': students.filter(risk_level='low').count(),
            'medium': students.filter(risk_level='medium').count(),
            'high': students.filter(risk_level='high').count(),
        },
        'semester_risk': list(
            students.values('semester').annotate(avg_risk=Avg('dropout_probability')).order_by('semester')
        ),
        'dept_risk': list(
            Department.objects.annotate(
                high=Count('student', filter=Q(student__risk_level='high')),
                total=Count('student')
            ).values('name', 'high', 'total')
        ),
    }
    return JsonResponse(data)


# ─── 📅 CALENDAR DAY DATA API ────────────────────────────────────────────────

@login_required
def day_data(request):
    """Return attendance, risk, and suggestions for selected date."""

    date_str = request.GET.get('date')

    try:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except:
        return JsonResponse({'error': 'Invalid date'}, status=400)

    # Get student (only for student role)
    if request.user.is_student_role:
        try:
            student = request.user.student_profile
        except Student.DoesNotExist:
            return JsonResponse({'error': 'No student profile'}, status=404)
    else:
        return JsonResponse({'error': 'Only students allowed'}, status=403)

    # 🔹 Attendance for that date
    attendance_qs = student.attendance_records.filter(date=selected_date)
    total = attendance_qs.count()
    present = attendance_qs.filter(status='present').count()

    attendance_percentage = round((present / total) * 100, 1) if total > 0 else 0

    # 🔹 Risk (use current student risk)
    risk = student.risk_level.capitalize()

    # 🔹 Smart Suggestions
    suggestions = []

    if attendance_percentage < 75:
        suggestions.append("Improve attendance tomorrow")
    if risk == "High":
        suggestions.append("Meet your mentor immediately")
        suggestions.append("Follow study plan strictly")
    if student.arrear_records.filter(cleared=False).exists():
        suggestions.append("Focus on clearing arrears")

    if not suggestions:
        suggestions.append("Keep up the good work 👍")

    return JsonResponse({
        "attendance": attendance_percentage,
        "risk": risk,
        "tasks": suggestions
    })
# ─── 🔮 WHAT-IF API ───────────────────────────────────────────────

from utils.ml_engine import what_if_prediction, extract_student_features, counterfactual_recommendation

@login_required
def what_if_api(request):
    try:
        attendance = float(request.GET.get('attendance', 75))
        marks = float(request.GET.get('marks', 60))
        student_id = request.GET.get('student_id')

        base_features = None
        if student_id:
            student = get_object_or_404(Student, id=student_id)
            base_features = extract_student_features(student)

        result = what_if_prediction({
            "attendance_percentage": attendance,
            "avg_marks": marks
        }, base_features=base_features)

        return JsonResponse(result)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


# ─── 🎯 COUNTERFACTUAL "MINIMUM CHANGE NEEDED" API ────────────────

@login_required
def counterfactual_api(request, student_id):
    try:
        student = get_object_or_404(Student, id=student_id)
        result = counterfactual_recommendation(student)
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)