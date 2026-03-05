import uuid
from decimal import Decimal
from datetime import datetime, timedelta, timezone
from werkzeug.security import generate_password_hash
import random

from application.database import db
from application.models import User, Student, Company, Drive, Application

def id():
    return str(random.randint(11, 99)) + str(random.randint(11, 99)) + str(random.randint(11, 99)) + str(random.randint(11, 99))


def seed_database():
    # Clear existing data (order matters because of FK constraints)
    db.session.query(Application).delete()
    db.session.query(Drive).delete()
    db.session.query(Student).delete()
    db.session.query(Company).delete()
    db.session.query(User).delete()
    db.session.commit()

    now = datetime.now(timezone.utc)

    # ----------------------
    # 1️⃣ Admin User
    # ----------------------
    admin = User(
        id=str(uuid.uuid4()),
        email="admin@portal.com",
        password=generate_password_hash("admin123"),
        role="admin"
    )
    db.session.add(admin)

    # ----------------------
    # 2️⃣ Students
    # ----------------------
    students = []

    student_data = [
        ("Alice Johnson", "B.Tech CSE", Decimal("9.10"), True),
        ("Bob Smith", "B.Tech ECE", Decimal("8.25"), True),
        ("Clara Lee", "B.Tech IT", Decimal("7.80"), False),
        ("David Kim", "B.Tech ME", Decimal("6.95"), True),
        ("Eva Brown", "B.Tech CSE", Decimal("9.65"), False),
    ]

    for name, degree, cgpa, gender in student_data:
        user = User(
            id=str('EMPL' + id()),
            email=f"{name.split()[0].lower()}@student.com",
            password=generate_password_hash("student123"),
            role="student"
        )
        db.session.add(user)

        student = Student(
            id=user.id,
            name=name,
            degree=degree,
            resume=f"# Resume of {name}\n\nSkills: Python, SQL",
            cgpa=cgpa,
            gender=gender,
            status=False
        )
        db.session.add(student)
        students.append(student)

    # Flag one student
    students[3].status = True

    # ----------------------
    # 3️⃣ Companies
    # ----------------------
    companies = []

    company_data = [
        ("TechNova", "https://technova.com", "Rahul Verma", "approved"),
        ("InnoSoft", "https://innosoft.com", "Meera Singh", "approved"),
        ("FutureWorks", "https://futureworks.com", "Amit Das", "unapproved"),
        ("CodeBase Inc", "https://codebase.com", "Neha Kapoor", "flagged"),
    ]

    for name, website, poc, status in company_data:
        user = User(
            id=str('RECR' + id()),
            email=f"{name.lower().replace(' ', '')}@company.com",
            password=generate_password_hash("company123"),
            role="company"
        )
        db.session.add(user)

        company = Company(
            id=user.id,
            name=name,
            website=website,
            poc=poc,
            status=status
        )
        db.session.add(company)
        companies.append(company)

    # ----------------------
    # 4️⃣ Drives
    # ----------------------
    drives = []

    drive_data = [
        ("Backend Developer", "Python + Flask role", "CSE/IT", Decimal("7.00"), 5, Decimal("12.50"), "approved"),
        ("Frontend Developer", "React role", "CSE/IT", Decimal("6.50"), -2, Decimal("10.00"), "expired"),
        ("Data Analyst", "SQL + Python", "All", Decimal("8.00"), 10, Decimal("15.00"), "approved"),
        ("QA Engineer", "Testing role", "All", Decimal("6.00"), 7, Decimal("8.50"), "rejected"),
        ("DevOps Engineer", "AWS + CI/CD", "CSE", Decimal("7.50"), 15, Decimal("18.00"), "cascade_flagged"),
    ]

    for i, (title, desc, pref, min_cgpa, days_offset, ctc, status) in enumerate(drive_data):
        drive = Drive(
            id=str("DRIV" + id()),
            company_id=companies[i % len(companies)].id,
            title=title,
            desc=desc,
            preference=pref,
            min_cgpa=min_cgpa,
            deadline=now + timedelta(days=days_offset),
            ctc=ctc,
            status=status
        )
        db.session.add(drive)
        drives.append(drive)

    db.session.commit()

    # ----------------------
    # 5️⃣ Applications (All Status Types)
    # ----------------------
    application_statuses = [
        "applied",
        "shortlisted",
        "selected",
        "rejected",
        "cascade_flagged"
    ]

    for i, student in enumerate(students):
        for j, drive in enumerate(drives):
            # Only apply if eligible CGPA
            if student.cgpa >= drive.min_cgpa:
                application = Application(
                    drive_id=drive.id,
                    student_id=student.id,
                    status=application_statuses[(i + j) % len(application_statuses)]
                )
                db.session.add(application)

    db.session.commit()

    print("✅ Database seeded successfully!")