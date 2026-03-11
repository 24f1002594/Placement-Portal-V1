from celery import shared_task
from flask import current_app
from .database import db
from .models import Application, Company, Drive, ExportJob, Student, User
from .funcs.notifications import notify_user
from datetime import datetime, timezone, timedelta
from dateutil.relativedelta import relativedelta
from email.message import EmailMessage
import csv
import logging
import os
import smtplib
import ssl
import uuid

logger = logging.getLogger(__name__)


def send_email(to_address, subject, content, html=None):
    message = EmailMessage()
    message["From"] = os.getenv("MAIL_FROM", "noreply@placement-portal.local")
    message["To"] = to_address
    message["Subject"] = subject
    message.set_content(content)
    if html:
        message.add_alternative(html, subtype="html")

    host = os.getenv("SMTP_HOST", "localhost")
    production = os.getenv("APP_ENV") == "production"
    port = int(os.getenv("SMTP_PORT", "587" if production else "1025"))
    with smtplib.SMTP(host, port, timeout=10) as server:
        use_tls = os.getenv("SMTP_USE_TLS", "true" if production else "false").lower() in {"1", "true", "yes"}
        if use_tls:
            server.starttls(context=ssl.create_default_context())
        username = os.getenv("SMTP_USERNAME")
        password = os.getenv("SMTP_PASSWORD")
        if username and password:
            server.login(username, password)
        server.send_message(message)
    logger.info("Sent '%s' to %s", subject, to_address)


def _eligible(student, drive):
    if float(student.cgpa) < float(drive.min_cgpa):
        return False
    branches = [item.strip().lower() for item in (drive.eligible_branches or "All").split(",")]
    years = [item.strip() for item in (drive.eligible_years or "All").split(",")]
    branch_ok = "all" in branches or (student.branch or "").strip().lower() in branches
    year_ok = "All" in years or str(student.graduation_year or "") in years
    return branch_ok and year_ok


@shared_task(ignore_results=False, name="download_student_data")
def csv_report(student_id, job_id):
    job = db.session.get(ExportJob, job_id)
    if not job or job.student_id != student_id:
        raise ValueError("Export job does not belong to this student")
    job.status = "running"
    db.session.commit()

    try:
        student = db.session.get(Student, student_id)
        if not student:
            raise ValueError("Student profile not found")
        folder = current_app.config["EXPORT_FOLDER"]
        os.makedirs(folder, exist_ok=True)
        filename = f"{student_id}_{uuid.uuid4().hex}.csv"
        path = os.path.join(folder, filename)
        headers = ["Student ID", "Company Name", "Drive Title", "Application Status", "Application Date", "Last Updated"]
        applications = Application.query.filter_by(student_id=student_id).all()
        with open(path, "w", newline="", encoding="utf-8-sig") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=headers)
            writer.writeheader()
            for application in applications:
                drive = db.session.get(Drive, application.drive_id)
                writer.writerow({
                    "Student ID": student_id,
                    "Company Name": drive.company.name if drive and drive.company else "",
                    "Drive Title": drive.title if drive else "",
                    "Application Status": application.status,
                    "Application Date": application.dated.isoformat() if application.dated else "",
                    "Last Updated": application.updated.isoformat() if application.updated else "",
                })
        job.filename = filename
        job.status = "completed"
        job.error = None
        db.session.commit()
        notify_user(student_id, "report", "Application report is ready", "Your CSV application history can now be downloaded from the Reports page.", "/student/reports")
    except Exception as error:
        job.status = "failed"
        job.error = str(error)
        db.session.commit()
        raise
    try:
        send_email(student.user.email, "Your placement application export is ready",
                   "Your CSV export is ready. Sign in to the Placement Portal to download it.")
    except Exception:
        # Export completion is independent of local SMTP availability.
        logger.exception("Could not email export completion notice for job %s", job_id)
    return filename


@shared_task(
    bind=True,
    ignore_results=False,
    name="application_update",
    autoretry_for=(smtplib.SMTPException, OSError, ssl.SSLError),
    retry_backoff=True,
    retry_jitter=False,
    max_retries=3,
)
def application_update(_task, email, drive, status):
    return send_email(email, "Placement application updated",
                      f"Your application for drive {drive} has been updated to: {status}.")


@shared_task(ignore_results=False, name="admin_report")
def admin_report():
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    previous_month_end = month_start
    previous_month_start = (month_start - relativedelta(months=1))

    drives = Drive.query.filter(
        Drive.drive_date >= previous_month_start,
        Drive.drive_date < previous_month_end,
        Drive.status.in_(["approved", "closed", "expired"]),
    ).count()
    applications = Application.query.filter(
        Application.dated >= previous_month_start,
        Application.dated < previous_month_end,
    )
    applied_students = applications.with_entities(Application.student_id).distinct().count()
    selected_students = Application.query.filter(
        Application.updated >= previous_month_start,
        Application.updated < previous_month_end,
        Application.status == "selected",
    ).with_entities(Application.student_id).distinct().count()

    subject_month = previous_month_start.strftime("%B %Y")
    html = f"""<!doctype html><html><body style="font-family:Arial,sans-serif;color:#172033">
      <h1>Monthly placement activity report</h1><p>Reporting period: {subject_month}</p>
      <ul><li>Drives conducted: {drives}</li><li>Students who applied: {applied_students}</li>
      <li>Students selected: {selected_students}</li></ul></body></html>"""
    plain = (f"Monthly placement activity report — {subject_month}\n"
             f"Drives conducted: {drives}\nStudents who applied: {applied_students}\n"
             f"Students selected: {selected_students}")
    admin = User.query.filter_by(role="admin").first()
    if not admin:
        raise RuntimeError("No institute admin account exists")
    return send_email(admin.email, f"Monthly placement report — {subject_month}", plain, html)


@shared_task(ignore_results=False, name="deadline")
def deadline():
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    tomorrow = now + timedelta(days=1)
    # Close drives whose application window has ended.
    Drive.query.filter(Drive.deadline < now, Drive.status == "approved").update(
        {Drive.status: "closed"}, synchronize_session=False
    )
    db.session.commit()

    upcoming = Drive.query.filter(
        Drive.status == "approved", Drive.deadline >= now, Drive.deadline < tomorrow
    ).order_by(Drive.deadline.asc()).all()
    sent = 0
    for student in Student.query.filter_by(status=False).all():
        applied_drive_ids = {
            row[0] for row in db.session.query(Application.drive_id).filter_by(student_id=student.id).all()
        }
        eligible = [drive for drive in upcoming
                    if drive.id not in applied_drive_ids and _eligible(student, drive)]
        if not eligible:
            continue
        notify_user(student.id, "deadline", "Placement drives closing soon", f"{len(eligible)} eligible placement drive(s) close within 24 hours.", "/student/jobs")
        lines = [f"{drive.company.name}: {drive.title} — deadline {drive.deadline:%d %b %Y %H:%M UTC}"
                 for drive in eligible]
        try:
            send_email(student.user.email, "Placement drive deadlines are approaching",
                       "These eligible placement drives close within 24 hours:\n\n" + "\n".join(lines))
            sent += 1
        except Exception:
            logger.exception("Could not deliver drive deadline reminder to %s", student.user.email)
    return f"Sent reminders to {sent} students"
