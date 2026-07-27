import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


def send_alert(email, risk):
    """Send dropout alert email safely"""

    # Only send if high risk
    if risk <= 70:
        return

    sender_email = "dkscoders888@gmail.com"
    app_password = "ukpb pnmq wtoj ehap"  # 🔥 Use Gmail App Password

    try:
        # Create email
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = email
        msg['Subject'] = "🚨 High Dropout Risk Alert"

        body = f"""
Hello Student,

⚠️ You are at HIGH risk of dropout.

📊 Risk Level: {risk}%

👉 Please take immediate action:
- Attend classes regularly
- Complete assignments
- Contact your mentor

Stay focused and improve your performance!

- EduGuard AI System
"""
        msg.attach(MIMEText(body, 'plain'))

        # Connect to Gmail
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()

        # 🔥 LOGIN WITH APP PASSWORD
        server.login(sender_email, app_password)

        # Send mail
        server.send_message(msg)
        server.quit()

        print(f"✅ Email sent to {email}")

    except Exception as e:
        print("❌ Email failed:", e)