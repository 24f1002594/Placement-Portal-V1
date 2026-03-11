from datetime import datetime, timedelta, timezone

import pytest
from flask import Flask

from backend.application.database import db
from backend.application.funcs.analytics import (
    admin_analytics,
    company_analytics,
    public_stats,
    student_analytics,
)
from backend.application.funcs.notifications import notify_user
from backend.application.funcs.pagination import paginate_query, parse_page_window
from backend.application.funcs.student import all_students
from backend.application.models import Application, Company, Drive, Notification, Student, User


@pytest.fixture
def analytics_app():
    app = Flask("analytics-tests")
    app.config.update(
        SQLALCHEMY_DATABASE_URI="sqlite://",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        TESTING=True,
    )
    db.init_app(app)
    with app.app_context():
        db.create_all()
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        users = [
            User(id="STUDENT-1", email="one@example.com", password="hashed", role="student"),
            User(id="STUDENT-2", email="two@example.com", password="hashed", role="student"),
            User(id="COMPANY-1", email="company@example.com", password="hashed", role="company"),
        ]
        db.session.add_all(users)
        db.session.flush()
        students = [
            Student(id="STUDENT-1", name="Student One", degree="BSc", resume="", cgpa=8, gender=True, status=False, branch="CS", graduation_year=2026),
            Student(id="STUDENT-2", name="Student Two", degree="BSc", resume="", cgpa=6, gender=False, status=False, branch="EE", graduation_year=2026),
        ]
        company = Company(id="COMPANY-1", name="Example Ltd", website="https://example.test", poc="HR", status="approved")
        db.session.add_all([*students, company])
        db.session.flush()
        drives = [
            Drive(id="DRIVE-1", company_id="COMPANY-1", title="Backend", desc="Backend role", preference="Python, SQL", eligible_branches="CS", eligible_years="2026", min_cgpa=7, deadline=now + timedelta(days=10), ctc=12, status="approved", dated=now),
            Drive(id="DRIVE-2", company_id="COMPANY-1", title="Platform", desc="Platform role", preference="Python, Kubernetes", eligible_branches="All", eligible_years="All", min_cgpa=5, deadline=now + timedelta(days=15), ctc=18, status="approved", dated=now),
        ]
        db.session.add_all(drives)
        db.session.flush()
        applications = [
            Application(drive_id="DRIVE-1", student_id="STUDENT-1", status="selected", dated=now, updated=now),
            Application(drive_id="DRIVE-2", student_id="STUDENT-1", status="selected", dated=now, updated=now),
            Application(drive_id="DRIVE-2", student_id="STUDENT-2", status="scheduled", dated=now, updated=now),
        ]
        db.session.add_all(applications)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


def test_public_stats_only_returns_aggregates_and_public_company_names(analytics_app):
    with analytics_app.app_context():
        result = public_stats()
    assert result["total_students"] == 2
    assert result["total_companies"] == 1
    assert result["total_drives"] == 2
    assert result["total_placements"] == 1  # distinct student, not selected applications
    assert result["avg_ctc"] == 15
    assert result["top_companies"] == [{"name": "Example Ltd", "drives": 2, "avg_ctc": 15}]
    assert not {"student_id", "company_id", "drive_id", "email"}.intersection(result)


def test_student_and_recruiter_metrics_use_scoped_application_rows(analytics_app):
    today = datetime.now(timezone.utc).date().isoformat()
    with analytics_app.app_context():
        student = student_analytics("STUDENT-1", today, today)
        recruiter = company_analytics("COMPANY-1", today, today)
    assert student["total_applications"] == 2
    assert student["selected"] == 2
    assert recruiter["total_applicants"] == 3
    assert recruiter["shortlisted_candidates"] == 0
    assert recruiter["interview_invitations"] == 1
    assert recruiter["active_job_openings"] == 2


def test_admin_salary_department_and_eligibility_metrics_are_derived_from_records(analytics_app):
    today = datetime.now(timezone.utc).date().isoformat()
    with analytics_app.app_context():
        result = admin_analytics(today, today)
    assert result["eligible_students"] == 2
    assert result["eligible_placed_students"] == 1
    assert result["salary"] == {"highest_ctc": 18.0, "average_ctc": 15.0, "median_ctc": 15.0, "unit": "LPA"}
    department_map = {item["department"]: item for item in result["department_placements"]}
    assert department_map["CS"]["placed"] == 1
    assert department_map["EE"]["placed"] == 0


def test_invalid_analytics_date_range_is_rejected(analytics_app):
    with analytics_app.app_context(), pytest.raises(ValueError, match="on or before"):
        student_analytics("STUDENT-1", "2026-11-27", "2026-11-26")


def test_admin_pagination_returns_bounded_page_and_total(analytics_app):
    with analytics_app.app_context():
        page, per_page = parse_page_window("2", "1")
        result = paginate_query(Student.query.order_by(Student.id), page, per_page,
                                lambda student: all_students([student])[0])
    assert result["total"] == 2
    assert result["page"] == 2
    assert result["per_page"] == 1
    assert result["pages"] == 2
    assert len(result["items"]) == 1
    assert result["items"][0]["id"] == "STUDENT-2"


def test_pagination_rejects_invalid_or_unbounded_page_sizes():
    with pytest.raises(ValueError, match="whole numbers"):
        parse_page_window("first", "25")
    with pytest.raises(ValueError, match="between 1 and 100"):
        parse_page_window("1", "1000")


def test_notifications_are_created_for_the_target_user_and_reject_external_links(analytics_app):
    with analytics_app.app_context():
        notification = notify_user("STUDENT-1", "application", "Status changed", "Your application is shortlisted.", "//outside.example")
        own = Notification.query.filter_by(user_id="STUDENT-1").all()
        other = Notification.query.filter_by(user_id="STUDENT-2").all()
    assert notification is not None
    assert len(own) == 1
    assert other == []
    assert own[0].link is None
