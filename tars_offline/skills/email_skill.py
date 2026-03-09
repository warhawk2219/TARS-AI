"""TARS Email Skill"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class EmailSkill:
    def __init__(self, cfg):
        self.cfg = cfg

    def send(self, to, subject, body) -> str:
        email = self.cfg.get("email","")
        pwd   = self.cfg.get("email_password","")
        if not email or not pwd:
            return ("Email not configured, sir. Add 'email' and 'email_password' to config/tars.json")
        try:
            msg = MIMEMultipart()
            msg["From"] = email; msg["To"] = to; msg["Subject"] = subject
            msg.attach(MIMEText(body,"plain"))
            with smtplib.SMTP("smtp.gmail.com", 587) as s:
                s.starttls(); s.login(email, pwd); s.send_message(msg)
            return f"Email sent to {to}, sir."
        except Exception as e:
            return f"Email failed: {e}"
