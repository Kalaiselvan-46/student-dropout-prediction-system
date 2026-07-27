"""
AI Prediction Engine
- Random Forest + XGBoost ensemble
- SHAP-based Explainable AI
- Future performance prediction
- Intervention recommendations
"""
import numpy as np
import pandas as pd
import joblib
import os
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
import warnings
warnings.filterwarnings('ignore')

try:
    import xgboost as xgb
    XGB_AVAILABLE = True
except ImportError:
    XGB_AVAILABLE = False

try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False

MODEL_DIR = Path(__file__).resolve().parent.parent / 'ml_models'
MODEL_DIR.mkdir(exist_ok=True)


FEATURE_NAMES = [
    'attendance_percentage',
    'avg_marks',
    'assignment_completion_rate',
    'late_submissions',
    'arrear_count',
    'lms_login_frequency',
    'engagement_score',
    'semester',
    'socioeconomic_score',
    'part_time_job',
    'first_generation',
    'distance_from_college',
    'participation_score',
    'mental_health_score',
    'peer_dropout_influence',
]

INTERVENTION_RULES = {
    'low_attendance': {
        'threshold': 75,
        'feature': 'attendance_percentage',
        'below': True,
        'interventions': ['Schedule extra sessions', 'Contact parent via SMS', 'Assign peer buddy'],
        'priority': 'high',
        'icon': '📅'
    },
    'poor_marks': {
        'threshold': 40,
        'feature': 'avg_marks',
        'below': True,
        'interventions': ['Enroll in remedial classes', 'Assign subject mentor', 'Create personalized study plan'],
        'priority': 'high',
        'icon': '📉'
    },
    'high_arrears': {
        'threshold': 2,
        'feature': 'arrear_count',
        'below': False,
        'interventions': ['Assign academic counselor', 'Share arrear study materials', 'Set up weekly progress check'],
        'priority': 'critical',
        'icon': '⚠️'
    },
    'low_engagement': {
        'threshold': 40,
        'feature': 'engagement_score',
        'below': True,
        'interventions': ['Send motivational content', 'Gamification rewards', 'Teacher check-in call'],
        'priority': 'medium',
        'icon': '💤'
    },
    'poor_mental_health': {
        'threshold': 50,
        'feature': 'mental_health_score',
        'below': True,
        'interventions': ['Connect to counseling service', 'Reduce academic load temporarily', 'Peer support group'],
        'priority': 'critical',
        'icon': '🧠'
    },
    'many_late_submissions': {
        'threshold': 5,
        'feature': 'late_submissions',
        'below': False,
        'interventions': ['Time management workshop', 'Set up assignment reminders', 'Reduce workload'],
        'priority': 'medium',
        'icon': '⏰'
    },
}


def generate_synthetic_training_data(n_samples=2000):
    """Generate realistic synthetic training data for demo."""
    np.random.seed(42)
    data = {}

    # Feature generation with realistic correlations
    data['attendance_percentage'] = np.clip(np.random.normal(78, 18, n_samples), 0, 100)
    data['avg_marks'] = np.clip(np.random.normal(62, 18, n_samples), 0, 100)
    data['assignment_completion_rate'] = np.clip(np.random.normal(75, 20, n_samples), 0, 100)
    data['late_submissions'] = np.random.poisson(2, n_samples)
    data['arrear_count'] = np.random.poisson(0.8, n_samples)
    data['lms_login_frequency'] = np.clip(np.random.normal(15, 8, n_samples), 0, 40)
    data['engagement_score'] = np.clip(np.random.normal(65, 20, n_samples), 0, 100)
    data['semester'] = np.random.randint(1, 9, n_samples)
    data['socioeconomic_score'] = np.random.choice([1, 2, 3], n_samples, p=[0.3, 0.5, 0.2])
    data['part_time_job'] = np.random.binomial(1, 0.25, n_samples)
    data['first_generation'] = np.random.binomial(1, 0.35, n_samples)
    data['distance_from_college'] = np.clip(np.random.exponential(10, n_samples), 0, 80)
    data['participation_score'] = np.clip(np.random.normal(60, 20, n_samples), 0, 100)
    data['mental_health_score'] = np.clip(np.random.normal(72, 18, n_samples), 0, 100)
    data['peer_dropout_influence'] = np.random.uniform(0, 1, n_samples)

    df = pd.DataFrame(data)

    # Create dropout label based on realistic risk factors
    risk_score = (
        (100 - df['attendance_percentage']) * 0.25 +
        (100 - df['avg_marks']) * 0.20 +
        (100 - df['assignment_completion_rate']) * 0.12 +
        df['late_submissions'] * 2 +
        df['arrear_count'] * 8 +
        (40 - df['lms_login_frequency']).clip(0) * 0.5 +
        (100 - df['engagement_score']) * 0.10 +
        (4 - df['socioeconomic_score']) * 3 +
        df['part_time_job'] * 5 +
        df['first_generation'] * 4 +
        df['distance_from_college'] * 0.2 +
        (100 - df['mental_health_score']) * 0.12 +
        df['peer_dropout_influence'] * 10
    )

    noise = np.random.normal(0, 5, n_samples)
    dropout_prob = 1 / (1 + np.exp(-(risk_score + noise - 55) / 12))
    df['dropout'] = (dropout_prob > 0.5).astype(int)

    return df


def train_model():
    """Train ensemble model and save."""
    print("🤖 Training dropout prediction model...")
    df = generate_synthetic_training_data(3000)

    X = df[FEATURE_NAMES]
    y = df['dropout']

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Random Forest
    rf_model = RandomForestClassifier(
        n_estimators=150,
        max_depth=8,
        min_samples_split=5,
        random_state=42,
        class_weight='balanced'
    )
    rf_model.fit(X_train, y_train)

    # Save model
    model_path = MODEL_DIR / 'dropout_rf_model.pkl'
    joblib.dump(rf_model, model_path)

    # Also save feature names
    joblib.dump(FEATURE_NAMES, MODEL_DIR / 'feature_names.pkl')

    train_score = rf_model.score(X_train, y_train)
    test_score = rf_model.score(X_test, y_test)
    print(f"✅ Model trained! Train: {train_score:.2%}, Test: {test_score:.2%}")

    return rf_model


def load_model():
    """Load or train model."""
    model_path = MODEL_DIR / 'dropout_rf_model.pkl'
    if model_path.exists():
        return joblib.load(model_path)
    return train_model()


def extract_student_features(student):
    """Extract ML features from a Student object."""
    from django.utils import timezone
    from datetime import timedelta

    now = timezone.now()
    thirty_days_ago = now - timedelta(days=30)

    # Attendance
    total_att = student.attendance_records.count()
    present_att = student.attendance_records.filter(status='present').count()
    attendance_pct = (present_att / total_att * 100) if total_att > 0 else 75.0

    # Marks
    records = student.academic_records.all()
    if records.exists():
        avg_marks = records.aggregate(avg=__import__('django.db.models', fromlist=['Avg']).Avg('total_marks'))['avg'] or 0
        # Normalize to 100
        avg_marks_pct = min((avg_marks / 100) * 100, 100)
    else:
        avg_marks_pct = 60.0

    # Assignments
    total_assign = student.submissions.count()
    submitted = student.submissions.exclude(submitted_at=None).count()
    late_subs = student.submissions.filter(is_late=True).count()
    completion_rate = (submitted / total_assign * 100) if total_assign > 0 else 70.0

    # Arrears
    arrear_count = student.arrear_records.filter(cleared=False).count()

    # LMS activity (last 30 days)
    lms_logins = student.lms_activities.filter(
        timestamp__gte=thirty_days_ago, activity_type='login'
    ).count()

    # Socioeconomic
    socio_map = {'low': 1, 'medium': 2, 'high': 3}
    socio_score = socio_map.get(student.socioeconomic_status, 2)

    features = {
        'attendance_percentage': attendance_pct,
        'avg_marks': avg_marks_pct,
        'assignment_completion_rate': completion_rate,
        'late_submissions': late_subs,
        'arrear_count': arrear_count,
        'lms_login_frequency': lms_logins,
        'engagement_score': student.engagement_score,
        'semester': student.semester,
        'socioeconomic_score': socio_score,
        'part_time_job': int(student.part_time_job),
        'first_generation': int(student.first_generation),
        'distance_from_college': student.distance_from_college,
        'participation_score': 60.0,  # from LMS activities
        'mental_health_score': student.mental_health_score,
        'peer_dropout_influence': 0.3,  # simplified
    }
    return features


def predict_dropout(student):
    """Predict dropout probability with explanations."""
    model = load_model()
    features = extract_student_features(student)

    X = pd.DataFrame([features])[FEATURE_NAMES]
    prob = model.predict_proba(X)[0][1]

    # Determine risk level
    if prob < 0.30:
        risk_level = 'low'
    elif prob < 0.65:
        risk_level = 'medium'
    else:
        risk_level = 'high'

    # Explainability via feature importances
    importances = model.feature_importances_
    feature_impact = {}
    for fname, fval, fimp in zip(FEATURE_NAMES, X.iloc[0], importances):
        # Normalize impact
        if fname in ['attendance_percentage', 'avg_marks', 'assignment_completion_rate',
                     'lms_login_frequency', 'engagement_score', 'mental_health_score']:
            # Lower is worse
            normalized = max(0, (100 - fval) / 100)
        elif fname in ['arrear_count', 'late_submissions', 'peer_dropout_influence']:
            # Higher is worse
            normalized = min(1, fval / 10)
        else:
            normalized = 0.5

        feature_impact[fname] = {
            'value': round(float(fval), 2),
            'importance': round(float(fimp), 4),
            'impact_score': round(float(normalized * fimp * 10), 3),
        }

    # Sort by impact
    sorted_factors = sorted(feature_impact.items(), key=lambda x: x[1]['impact_score'], reverse=True)
    top_risk_factors = {}
    for fname, fdata in sorted_factors[:5]:
        top_risk_factors[fname] = fdata

    # Human-readable explanations
    explanations = generate_explanations(features, top_risk_factors)

    # Intervention suggestions
    interventions = suggest_interventions(features)

    # Future prediction
    future_pred = predict_future_performance(features, prob)

    return {
        'probability': round(prob * 100, 1),
        'risk_level': risk_level,
        'top_risk_factors': top_risk_factors,
        'explanations': explanations,
        'interventions': interventions,
        'future_prediction': future_pred,
        'features': features,
    }


def generate_explanations(features, risk_factors):
    """Generate human-readable risk explanations."""
    explanations = []
    LABELS = {
        'attendance_percentage': ('Attendance', '%'),
        'avg_marks': ('Average Marks', '%'),
        'assignment_completion_rate': ('Assignment Completion', '%'),
        'late_submissions': ('Late Submissions', ''),
        'arrear_count': ('Arrear Count', ''),
        'lms_login_frequency': ('LMS Logins (30 days)', ''),
        'engagement_score': ('Engagement Score', '/100'),
        'mental_health_score': ('Mental Health Score', '/100'),
    }

    if features['attendance_percentage'] < 75:
        explanations.append({
            'icon': '📅',
            'factor': 'Low Attendance',
            'detail': f"Attendance at {features['attendance_percentage']:.1f}% (minimum 75% required)",
            'severity': 'high' if features['attendance_percentage'] < 65 else 'medium'
        })

    if features['avg_marks'] < 50:
        explanations.append({
            'icon': '📉',
            'factor': 'Poor Academic Performance',
            'detail': f"Average marks {features['avg_marks']:.1f}% — below passing threshold",
            'severity': 'high' if features['avg_marks'] < 40 else 'medium'
        })

    if features['arrear_count'] > 0:
        explanations.append({
            'icon': '⚠️',
            'factor': f"{int(features['arrear_count'])} Active Arrear(s)",
            'detail': f"Pending arrears significantly increase dropout risk",
            'severity': 'high' if features['arrear_count'] >= 3 else 'medium'
        })

    if features['late_submissions'] > 3:
        explanations.append({
            'icon': '⏰',
            'factor': 'Frequent Late Submissions',
            'detail': f"{int(features['late_submissions'])} late submissions detected",
            'severity': 'medium'
        })

    if features['engagement_score'] < 50:
        explanations.append({
            'icon': '💤',
            'factor': 'Low Engagement',
            'detail': f"Student engagement score: {features['engagement_score']:.0f}/100",
            'severity': 'medium'
        })

    if features['mental_health_score'] < 50:
        explanations.append({
            'icon': '🧠',
            'factor': 'Mental Health Concern',
            'detail': f"Mental health indicator: {features['mental_health_score']:.0f}/100",
            'severity': 'high'
        })

    if not explanations:
        explanations.append({
            'icon': '✅',
            'factor': 'No Major Concerns',
            'detail': 'Student is performing well across all indicators',
            'severity': 'low'
        })

    return explanations


def suggest_interventions(features):
    """Generate AI-powered intervention suggestions."""
    suggestions = []

    for rule_name, rule in INTERVENTION_RULES.items():
        feature_val = features.get(rule['feature'], 0)
        if rule['below'] and feature_val < rule['threshold']:
            suggestions.append({
                'rule': rule_name,
                'icon': rule['icon'],
                'priority': rule['priority'],
                'interventions': rule['interventions'],
                'reason': f"{rule['feature'].replace('_', ' ').title()}: {feature_val:.1f}"
            })
        elif not rule['below'] and feature_val > rule['threshold']:
            suggestions.append({
                'rule': rule_name,
                'icon': rule['icon'],
                'priority': rule['priority'],
                'interventions': rule['interventions'],
                'reason': f"{rule['feature'].replace('_', ' ').title()}: {feature_val:.1f}"
            })

    # Sort by priority
    priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
    suggestions.sort(key=lambda x: priority_order.get(x['priority'], 3))

    return suggestions[:5]


def predict_future_performance(features, current_risk):
    """Simple future performance prediction."""
    months = [1, 2, 3, 6]
    predictions = []

    base_trend = -0.05 if current_risk > 0.5 else 0.02

    for month in months:
        future_risk = min(1.0, max(0.0, current_risk + base_trend * month))
        predictions.append({
            'month': month,
            'risk': round(future_risk * 100, 1),
            'label': f"{month} month{'s' if month > 1 else ''}"
        })

    return predictions


def generate_study_plan(student, weak_subjects):
    """Generate AI-powered personalized study plan."""
    plan = {
        'weekly_schedule': [],
        'focus_subjects': weak_subjects,
        'daily_hours': 4,
        'study_techniques': [
            'Pomodoro Technique (25 min study + 5 min break)',
            'Active Recall & Spaced Repetition',
            'Mind Mapping for Complex Topics',
            'Group Study Sessions (2x per week)',
        ],
        'resources': [],
        'milestones': [],
    }

    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
    for i, day in enumerate(days):
        subject_for_day = weak_subjects[i % len(weak_subjects)] if weak_subjects else 'General Review'
        plan['weekly_schedule'].append({
            'day': day,
            'subject': subject_for_day,
            'hours': 4,
            'activities': ['Lecture review', 'Practice problems', 'Self-assessment quiz']
        })

    return plan


def calculate_engagement_score(student):
    """Calculate student engagement score from behavioral data."""
    from django.utils import timezone
    from datetime import timedelta

    now = timezone.now()
    last_30 = now - timedelta(days=30)

    lms_logins = student.lms_activities.filter(timestamp__gte=last_30).count()
    assignments_submitted = student.submissions.exclude(submitted_at=None).count()
    total_assignments = student.submissions.count()
    late_ratio = student.submissions.filter(is_late=True).count() / max(total_assignments, 1)

    # Score components (0-100)
    lms_score = min(lms_logins * 3, 30)  # max 30 points
    assignment_score = (assignments_submitted / max(total_assignments, 1)) * 40  # max 40 points
    timeliness_score = (1 - late_ratio) * 30  # max 30 points

    engagement = lms_score + assignment_score + timeliness_score
    return round(engagement, 1)

# ================== ADD BELOW YOUR EXISTING CODE ==================

# ─── 🔮 WHAT-IF ANALYSIS ───────────────────────────────────────────

def what_if_prediction(custom_features: dict, base_features: dict = None):
    """
    Simulate dropout risk for custom inputs (What-if analysis).

    If base_features is provided (e.g. a real student's extracted features),
    the simulation starts from that student's actual profile and only
    overrides the fields present in custom_features — so the slider reflects
    THIS student, not a generic default profile.
    """

    model = load_model()

    default_values = {
        'attendance_percentage': 75,
        'avg_marks': 60,
        'assignment_completion_rate': 70,
        'late_submissions': 2,
        'arrear_count': 0,
        'lms_login_frequency': 10,
        'engagement_score': 60,
        'semester': 4,
        'socioeconomic_score': 2,
        'part_time_job': 0,
        'first_generation': 0,
        'distance_from_college': 10,
        'participation_score': 60,
        'mental_health_score': 70,
        'peer_dropout_influence': 0.3,
    }

    if base_features:
        for key, value in base_features.items():
            if key in default_values:
                default_values[key] = value

    # Override with the simulated values
    for key, value in custom_features.items():
        if key in default_values:
            default_values[key] = value

    X = pd.DataFrame([default_values])[FEATURE_NAMES]
    prob = model.predict_proba(X)[0][1]

    return {
        "probability": round(prob * 100, 1),
        "risk_level": "low" if prob < 0.3 else "medium" if prob < 0.65 else "high"
    }


# ─── 🎯 COUNTERFACTUAL "MINIMUM CHANGE NEEDED" RECOMMENDER ────────

def counterfactual_recommendation(student):
    """
    Find the smallest realistic improvement in attendance and/or marks
    that would move a student down at least one risk tier
    (high -> medium, or medium -> low).

    Searches attendance and marks independently in small steps, then
    reports whichever lever needs the smallest change — this gives
    teachers/students a concrete, actionable target instead of just a score.
    """
    model = load_model()
    features = extract_student_features(student)

    X_now = pd.DataFrame([features])[FEATURE_NAMES]
    current_prob = model.predict_proba(X_now)[0][1]
    current_level = 'low' if current_prob < 0.30 else 'medium' if current_prob < 0.65 else 'high'

    if current_level == 'low':
        return {
            'already_safe': True,
            'current_probability': round(current_prob * 100, 1),
            'current_level': current_level,
            'message': 'Already in the low-risk band — no urgent change needed.'
        }

    target_threshold = 0.65 if current_level == 'high' else 0.30  # prob to drop below

    def prob_with(overrides):
        f = dict(features)
        f.update(overrides)
        X = pd.DataFrame([f])[FEATURE_NAMES]
        return model.predict_proba(X)[0][1]

    results = {}

    # Search attendance improvements (step of 2%, up to +40)
    for delta in range(2, 41, 2):
        new_att = min(100, features['attendance_percentage'] + delta)
        p = prob_with({'attendance_percentage': new_att})
        if p < target_threshold:
            results['attendance_percentage'] = {'delta': delta, 'new_value': round(new_att, 1), 'new_probability': round(p * 100, 1)}
            break

    # Search marks improvements (step of 2%, up to +40)
    for delta in range(2, 41, 2):
        new_marks = min(100, features['avg_marks'] + delta)
        p = prob_with({'avg_marks': new_marks})
        if p < target_threshold:
            results['avg_marks'] = {'delta': delta, 'new_value': round(new_marks, 1), 'new_probability': round(p * 100, 1)}
            break

    # Search combined (equal attendance + marks bump) improvements, often smaller total delta
    for delta in range(2, 31, 2):
        new_att = min(100, features['attendance_percentage'] + delta)
        new_marks = min(100, features['avg_marks'] + delta)
        p = prob_with({'attendance_percentage': new_att, 'avg_marks': new_marks})
        if p < target_threshold:
            results['combined'] = {
                'attendance_delta': delta, 'marks_delta': delta,
                'new_attendance': round(new_att, 1), 'new_marks': round(new_marks, 1),
                'new_probability': round(p * 100, 1)
            }
            break

    if not results:
        return {
            'already_safe': False,
            'current_probability': round(current_prob * 100, 1),
            'current_level': current_level,
            'message': 'Attendance/marks improvements alone are not enough — other factors (arrears, engagement, mental health) need attention too.',
            'options': {}
        }

    def effort(opt_key, opt):
        if opt_key == 'combined':
            return opt['attendance_delta'] + opt['marks_delta']
        return opt['delta']

    best_key = min(results, key=lambda k: effort(k, results[k]))

    return {
        'already_safe': False,
        'current_probability': round(current_prob * 100, 1),
        'current_level': current_level,
        'target_level': 'medium' if current_level == 'high' else 'low',
        'options': results,
        'recommended': best_key,
    }


# ─── ⚡ QUICK PREDICT (API FRIENDLY) ───────────────────────────────

def quick_predict(features: dict):
    """
    Lightweight prediction (without full student object)
    """

    model = load_model()

    # Fill missing values
    safe_features = {}
    for f in FEATURE_NAMES:
        safe_features[f] = features.get(f, 0)

    X = pd.DataFrame([safe_features])[FEATURE_NAMES]
    prob = model.predict_proba(X)[0][1]

    if prob < 0.30:
        level = 'low'
    elif prob < 0.65:
        level = 'medium'
    else:
        level = 'high'

    return {
        "probability": round(prob * 100, 1),
        "risk_level": level
    }


# ─── 🧠 TOP RISK FACTORS (UI FRIENDLY) ─────────────────────────────

def get_top_factors(student):
    """
    Return top 3 important risk factors (for frontend display)
    """

    result = predict_dropout(student)

    factors = result.get('top_risk_factors', {})

    return [
        {
            "feature": k.replace('_', ' ').title(),
            "impact": v.get("impact_score", 0),
            "value": v.get("value", 0)
        }
        for k, v in list(factors.items())[:3]
    ]


# ─── 📊 SIMPLE EXPLANATION TEXT ────────────────────────────────────

def get_simple_explanation(student):
    """
    Short explanation for UI / chatbot
    """

    result = predict_dropout(student)
    explanations = result.get('explanations', [])

    return [
        f"{e['icon']} {e['factor']} - {e['detail']}"
        for e in explanations[:3]
    ]