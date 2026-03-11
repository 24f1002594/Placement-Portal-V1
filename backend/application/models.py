from .database import db
from sqlalchemy import Enum, CheckConstraint, Numeric
from datetime import datetime, timezone
#models done
class User(db.Model):
    id = db.Column(db.Text, primary_key = True)
    email = db.Column(db.Text, unique = True, nullable = False)
    password = db.Column(db.Text, nullable = False)
    role = db.Column(Enum("admin", "student", "company", name="user_roles"), nullable = False)
    password_changed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    session_version = db.Column(db.Integer, nullable=False, default=0)

class PasswordResetToken(db.Model):
    token_hash = db.Column(db.Text, primary_key=True)
    user_id = db.Column(db.Text, db.ForeignKey("user.id"), nullable=False, index=True)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    used_at = db.Column(db.DateTime(timezone=True), nullable=True)

class Student(db.Model):
    id = db.Column(db.Text, db.ForeignKey("user.id"), primary_key = True)
    name = db.Column(db.Text, nullable = False)
    degree = db.Column(db.Text, nullable = False)
    resume = db.Column(db.Text, nullable = False) #mkd format
    cgpa = db.Column(Numeric(4,2), nullable=False) # 4 - 10 [float]
    gender = db.Column(db.Boolean, nullable = False) #True - Male; False - Female
    status = db.Column(db.Boolean, default = False) # Flagged - True
    branch = db.Column(db.Text, nullable=True)
    graduation_year = db.Column(db.Integer, nullable=True)
    resume_filename = db.Column(db.Text, nullable=True)
    user = db.relationship("User", backref = 'student')
    drives = db.relationship('Drive', backref = 'applicants', secondary = 'application')
    __table_args__ = (
        CheckConstraint('cgpa >= 4.0 AND cgpa <= 10.0', name='check_cgpa_range'),
    )

class Company(db.Model):
    id = db.Column(db.Text, db.ForeignKey("user.id"), primary_key = True)
    name = db.Column(db.Text, nullable = False)
    website = db.Column(db.Text, nullable = False)
    poc = db.Column(db.Text, nullable = False)
    status = db.Column(Enum("unapproved", "approved", "rejected", "flagged", name="company_status"), default = "unapproved")
    user = db.relationship("User", backref = 'company')

class Drive(db.Model):
    id = db.Column(db.Text, primary_key = True)
    company_id = db.Column(db.Text, db.ForeignKey("company.id"))
    title = db.Column(db.Text, nullable = False)
    desc = db.Column(db.Text, nullable = False)
    preference = db.Column(db.Text, nullable = False)
    eligible_branches = db.Column(db.Text, nullable=True, default="All")
    eligible_years = db.Column(db.Text, nullable=True, default="All")
    min_cgpa = db.Column(Numeric(4,2), nullable=False) # 4 - 10 [float]
    drive_date = db.Column(db.DateTime(timezone=True), nullable=True)
    deadline = db.Column(db.DateTime(timezone = True), nullable = False)
    ctc = db.Column(Numeric(6,2), nullable = False) #In LPA
    status = db.Column(Enum("unapproved", "rejected", "approved", "closed", "expired", 'cascade_flagged', name="drive_status"), default = "unapproved")
    dated=db.Column(db.DateTime(timezone=True), default=lambda : datetime.now(timezone.utc))
    company = db.relationship("Company", backref = 'drives')
    __table_args__ = (
        CheckConstraint('min_cgpa >= 4.0 AND min_cgpa <= 10.0', name='check_cgpa_range'),
    )

class Application(db.Model):
    drive_id = db.Column(db.Text, db.ForeignKey("drive.id"), primary_key = True) #primary key
    student_id = db.Column(db.Text, db.ForeignKey("student.id"), primary_key = True) #primary key (ensures no duplicate applications)
    dated=db.Column(db.DateTime(timezone=True), default=lambda : datetime.now(timezone.utc))
    updated=db.Column(db.DateTime(timezone=True), default=lambda : datetime.now(timezone.utc), onupdate=lambda : datetime.now(timezone.utc))
    scheduled=db.Column(db.DateTime(timezone=True), nullable = True)
    status = db.Column(Enum("applied", "shortlisted", "scheduled", "offered", "offer_accepted", "offer_declined", "withdrawn", "selected", 'rejected', 'cascade_flagged', name="application_status"), default = "applied")

class SavedDrive(db.Model):
    student_id = db.Column(db.Text, db.ForeignKey("student.id"), primary_key=True)
    drive_id = db.Column(db.Text, db.ForeignKey("drive.id"), primary_key=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class ExportJob(db.Model):
    id = db.Column(db.Text, primary_key=True)
    student_id = db.Column(db.Text, db.ForeignKey("student.id"), nullable=False, index=True)
    status = db.Column(Enum("queued", "running", "completed", "failed", name="export_status"), default="queued", nullable=False)
    filename = db.Column(db.Text, nullable=True)
    error = db.Column(db.Text, nullable=True)
    dated = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class Notification(db.Model):
    id = db.Column(db.Text, primary_key=True)
    user_id = db.Column(db.Text, db.ForeignKey("user.id"), nullable=False, index=True)
    category = db.Column(db.Text, nullable=False)
    title = db.Column(db.Text, nullable=False)
    message = db.Column(db.Text, nullable=False)
    link = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    read_at = db.Column(db.DateTime(timezone=True), nullable=True)
