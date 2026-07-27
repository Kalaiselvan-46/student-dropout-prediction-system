# 🎓 EduGuard AI — Dropout Prediction System

> **AI-Powered Early Warning & Intervention System for Student Dropout Prevention**

Built for hackathon: A full-stack Django application with Machine Learning, Real-time Alerts, Explainable AI, and Student Support features.

---

## 🚀 Quick Start (One Command)

### Linux / macOS
```bash
git clone <your-repo>
cd dropout_prediction
bash setup.sh
```

### Windows
```cmd
cd dropout_prediction
setup.bat
```

Then open **http://127.0.0.1:8000** in your browser.

---

## 🔑 Demo Login Credentials

| Role | Username | Password | Description |
|------|----------|----------|-------------|
| 🔐 Admin | `admin` | `admin123` | Full system access |
| 👨‍🏫 Teacher | `teacher1` | `teacher123` | Student management |
| 🚨 High-Risk Student | `student1` | `student123` | 80%+ dropout risk |
| ✅ Low-Risk Student | `student5` | `student123` | <20% dropout risk |

---

## ✨ Features

### 🤖 AI & Machine Learning
- **Random Forest + XGBoost Ensemble** prediction model
- **Dropout Probability Score (%)** — precise risk percentage
- **Explainable AI (XAI)** — shows WHY a student is at risk
  - Attendance impact, marks impact, arrear impact, etc.
- **Auto Intervention Suggestions** — AI recommends counseling, extra classes, peer support
- **Personalized Study Plan Generator** — weekly schedule based on weak subjects
- **Future Performance Prediction** — 1/2/3/6 month risk trend
- **Engagement Score** — calculated from LMS, assignments, attendance

### 🚨 Alert System
- **Real-time Dashboard Notifications** (WebSocket)
- **Email Alerts** to teachers when risk increases (SMTP)
- **In-app Notification Center** with unread count badge
- **Emergency Alert** for high-risk students (>65% probability)

### 📊 Analytics
- Risk distribution chart (Low / Medium / High donut)
- Semester-wise dropout trend line chart
- Department-wise bar chart comparison
- Engagement vs Risk scatter plot
- Traffic light early warning system 🟢🟡🔴
- Attendance by subject bar chart
- Risk history trend for each student

### 👨‍🏫 Teacher Features
- Priority student list (sorted by risk)
- Add interventions (counseling, extra class, mentorship, etc.)
- Teacher notes per student (private/public)
- Track intervention status (Pending → In Progress → Completed)
- Department-wise risk analysis

### 🎓 Student Features
- 💬 **AI Chatbot** — answers queries about attendance, marks, arrears, study tips
- 🎤 **Voice Input** — speak to the chatbot (Web Speech API)
- 🔊 **Text-to-Speech** — chatbot can speak responses
- 📚 **Arrear Portal** — view active arrears, download study materials
- 🎯 **Goal Tracking** — set and complete academic goals
- 📅 **Academic Calendar** — all events, exams, holidays in FullCalendar
- 📝 **Assignment Deadlines** — upcoming assignment reminders
- 🧠 **AI Study Plan** — personalized weekly schedule

### 🗄️ Admin Features
- Multi-college support
- Role-based access (Admin / Teacher / Student)
- Export all students to **PDF** (ReportLab)
- Export all students to **Excel** (openpyxl) — color-coded by risk
- Bulk prediction run (update all students at once)
- Django Admin panel for full data management
- Retrain ML model on demand

---

## 🏗️ Project Structure

```
dropout_prediction/
├── dropout_prediction/          # Django project config
│   ├── settings.py
│   ├── urls.py
│   └── asgi.py                  # WebSocket support
├── dropout_app/                 # Main app
│   ├── models.py                # 15+ models
│   ├── views.py                 # All views
│   ├── urls.py                  # URL routing
│   ├── admin.py                 # Admin config
│   ├── consumers.py             # WebSocket consumer
│   ├── routing.py               # WS routing
│   ├── templates/
│   │   └── dropout_app/
│   │       ├── base.html        # Sidebar layout
│   │       ├── login.html
│   │       ├── dashboard.html
│   │       ├── student_list.html
│   │       ├── student_detail.html
│   │       ├── analytics.html
│   │       ├── calendar.html
│   │       ├── notifications.html
│   │       └── arrear_portal.html
│   └── management/
│       └── commands/
│           └── seed_demo.py     # Demo data seeder
├── utils/
│   └── ml_engine.py             # ML prediction engine
├── ml_models/                   # Saved model files
├── manage.py
├── requirements.txt
├── setup.sh                     # Linux/macOS setup
├── setup.bat                    # Windows setup
└── .env.example
```

---

## ⚙️ Manual Setup (Step by Step)

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate      # Linux/macOS
# venv\Scripts\activate.bat   # Windows

# 2. Install packages
pip install -r requirements.txt

# 3. Create .env file
cp .env.example .env

# 4. Train ML model
python -c "from utils.ml_engine import train_model; train_model()"

# 5. Create database
python manage.py makemigrations dropout_app
python manage.py migrate

# 6. Seed demo data
python manage.py seed_demo

# 7. Run server
python manage.py runserver
```

---

## 🤖 ML Model Details

| Feature | Description |
|---------|-------------|
| Algorithm | Random Forest Classifier (150 trees) |
| Features | 15 behavioral + academic features |
| Accuracy | ~85% on test set |
| Explainability | Feature importance + rule-based explanations |
| Training Data | Synthetic realistic dataset (3000 samples) |
| Model Persistence | joblib serialization |

**Risk Features Used:**
- Attendance percentage
- Average marks (%)
- Assignment completion rate
- Late submissions count
- Arrear count
- LMS login frequency (30 days)
- Engagement score
- Semester number
- Socioeconomic status
- Part-time job indicator
- First-generation student
- Distance from college
- Participation score
- Mental health score
- Peer dropout influence

---

## 🔧 Email Alert Setup (Gmail)

1. Enable **2-Factor Authentication** on Gmail
2. Generate **App Password**: myaccount.google.com → Security → App Passwords
3. Update `.env`:
```
EMAIL_HOST_USER=your@gmail.com
EMAIL_HOST_PASSWORD=your_app_password
```

---

## 📱 SMS Alert Setup (Twilio)

1. Create account at [twilio.com](https://twilio.com)
2. Get Account SID, Auth Token, and a phone number
3. Update `.env`:
```
TWILIO_ACCOUNT_SID=ACxxxxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxxxxx
TWILIO_PHONE_NUMBER=+1xxxxxxxxxx
```

---

## 🏆 Hackathon Innovation Highlights

1. **Explainable AI** — Not just a score, but WHY the student is at risk
2. **Multi-modal Interaction** — Voice input + text chatbot + visual dashboard
3. **Real-time WebSocket** notifications (no page refresh needed)
4. **Traffic Light System** — Intuitive 🟢🟡🔴 visual risk indicators
5. **Arrear-specific Portal** — Students see their arrears + download study PDFs
6. **AI Study Plan** — Personalized weekly schedule auto-generated
7. **Intervention Tracking** — End-to-end workflow from alert → action → outcome
8. **Multi-role System** — Admin, Teacher, Student each see their relevant view
9. **Export Everything** — PDF and Excel reports with color-coded risk levels
10. **Full Calendar** — FullCalendar.js integration with event types color-coded

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Django 4.2 |
| ML | scikit-learn, XGBoost, pandas, numpy |
| Explainability | Feature importance, Rule-based XAI |
| Real-time | Django Channels (WebSocket) |
| Frontend | Bootstrap 5, Chart.js, FullCalendar |
| Database | SQLite (dev) / PostgreSQL (prod) |
| PDF Export | ReportLab |
| Excel Export | openpyxl |
| Voice | Web Speech API (browser built-in) |
| Auth | Django custom user model |

---

## 📄 License
Built for hackathon demonstration. MIT License.
