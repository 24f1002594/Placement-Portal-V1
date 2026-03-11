from .database import db
from sqlalchemy import Enum, CheckConstraint, Numeric
from datetime import datetime, timezone
#models done
class User(db.Model):
    id = db.Column(db.Text, primary_key = True)
    email = db.Column(db.Text, unique = True, nullable = False)
    password = db.Column(db.Text, nullable = False)
    role = db.Column(Enum("admin", "student", "company", name="user_roles"), nullable = False)

class Student(db.Model):
    id = db.Column(db.Text, db.ForeignKey("user.id"), primary_key = True)
    name = db.Column(db.Text, nullable = False)
    degree = db.Column(db.Text, nullable = False)
    resume = db.Column(db.Text, nullable = False) #mkd format
    cgpa = db.Column(Numeric(3,2), nullable=False) # 4 - 10 [float]
    gender = db.Column(db.Boolean, nullable = False) #True - Male; False - Female
    status = db.Column(db.Boolean, default = False) # Flagged - True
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
    status = db.Column(Enum("unapproved", "approved", "flagged", name="company_status"), default = "unapproved")
    user = db.relationship("User", backref = 'company')

class Drive(db.Model):
    id = db.Column(db.Text, primary_key = True)
    company_id = db.Column(db.Text, db.ForeignKey("company.id"))
    title = db.Column(db.Text, nullable = False)
    desc = db.Column(db.Text, nullable = False)
    preference = db.Column(db.Text, nullable = False)
    min_cgpa = db.Column(Numeric(3,2), nullable=False) # 4 - 10 [float]
    deadline = db.Column(db.DateTime(timezone = True), nullable = False)
    ctc = db.Column(Numeric(6,2), nullable = False) #In LPA
    status = db.Column(Enum("unapproved", "rejected", "approved", "expired", 'cascade_flagged', name="drive_status"), default = "unapproved")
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
    status = db.Column(Enum("applied", "shortlisted", "selected", 'scheduled','rejected', 'cascade_flagged', name="application_status"), default = "applied")