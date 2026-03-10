from celery import shared_task
from .funcs.student import *
import csv
from datetime import datetime, timezone, timedelta
from dateutil.relativedelta import relativedelta
from .models import Application, Drive
import os
import requests
import smtplib
from email.message import EmailMessage

def send_email(to_address, subject, content, from_address="noreply@portal.com", smtp_server="localhost", smtp_port=1025):

    msg = EmailMessage()
    msg['From'] = from_address
    msg['To'] = to_address
    msg['Subject'] = subject
    msg.set_content(content)

    with smtplib.SMTP(smtp_server, smtp_port) as server:
        server.send_message(msg)

    print(f"Email sent to {to_address} via MailHog with subject '{subject}'")

#download student data
@shared_task(ignore_results = False, name = "download_student_data")
def csv_report(id):
    filename = str(id)+'_'+ str(datetime.now().strftime("%Y-%m-%d %H:%M:%S")) + ".csv"
    os.makedirs("files", exist_ok=True)
    path = f"files/{filename}"
    rows = []
    student = getStudent(id)
    applications = student_applications(id)
    for appl in applications:
        row = {
            "student_id": student["id"],
            "email": student["email"],
            "name": student["name"],
            "degree": student["degree"],
            "resume": student["resume"],
            "cgpa": student["cgpa"],
            "gender": student["gender"],
            "status": student["status"],

            "application_updated": appl["updated"],
            "application_status": appl["status"],
            "drive_id": appl["drive_id"],
            "company": appl["company"],
            "title": appl["title"],
            "ctc": appl["ctc"]
        }
        rows.append(row)
    keys = rows[0].keys()

    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)
    return filename



#mothly report for admin
@shared_task(ignore_results = False, name = "admin_report")
def admin_report():
    now = datetime.now(timezone.utc)
    ago_1m = now - relativedelta(months=1)

    appl_count = Application.query.filter(
        Application.dated >= ago_1m,
        Application.dated <= now
    ).count()

    select_count = Application.query.filter(
        Application.dated >= ago_1m,
        Application.dated <= now,
        Application.status == "selected"
    ).count()

    drive_count = Drive.query.filter(
        Drive.dated >= ago_1m,
        Drive.dated <= now
    ).count()

    message = f"Monthly Placement Report\nTotal Drives : {drive_count}\nTotal Applicants : {appl_count}\nSelected Applicants : {select_count}"
    return send_email("admin@portal.com", subject = "Monthly Report", content = message)


#deadline reminder via gchat
@shared_task(ignore_results = False, name = "deadline")
def deadline():
    now = datetime.now(timezone.utc)
    next = now - timedelta(days = 1)
    for drive in Drive.query.filter(Drive.deadline < now, Drive.status not in ["rejected", "expired", 'cascade_flagged']).all():
        drive.status = "expired"
        db.session.commit()
    for drive in Drive.query.filter(Drive.deadline < next, Drive.status == "approved").all():
        response = requests.post("https://chat.googleapis.com/v1/spaces/AAQAiGbvWig/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=r6y7QIcPuZcvVLvuwVOEeYtTfE9Wbv0wd3fXcRZ920A", json= {"text" : f"Deadline Approaching for Drive : {drive.id}" })
        print("*"*20,"\n",response.status_code)
    response = requests.post("https://chat.googleapis.com/v1/spaces/AAQAiGbvWig/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=r6y7QIcPuZcvVLvuwVOEeYtTfE9Wbv0wd3fXcRZ920A", json= {"text" : f"Deadline Approaching"})

    return response.status_code