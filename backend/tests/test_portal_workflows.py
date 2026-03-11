"""API workflow regression tests isolated from the user's local SQLite data."""

import sys
from io import BytesIO
from datetime import datetime, timedelta, timezone
from pathlib import Path
import secrets

import pytest
from werkzeug.security import generate_password_hash
from docx import Document

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from application.config import LocalDevelopmentConfig

# app.py creates its Flask app at import time. Point that app at a private,
# in-memory database before importing it; never open placementDb.sqlite3 here.
LocalDevelopmentConfig.SQLALCHEMY_DATABASE_URI = "sqlite://"
from app import app  # noqa: E402
from application.database import db  # noqa: E402
from application.models import Application, Company, Drive, Student, User  # noqa: E402
from application.tasks import admin_report, csv_report, deadline  # noqa: E402


@pytest.fixture
def portal(monkeypatch):
    app.config.update(TESTING=True, JWT_SECRET_KEY="workflow-tests-use-a-long-secret-key-123456789", RATELIMIT_ENABLED=False)
    with app.app_context():
        db.drop_all()
        db.create_all()
        db.session.add_all([
            User(id="ADMIN-1", email="admin@example.test", password=generate_password_hash("admin-pass-123"), role="admin"),
            User(id="STUDENT-1", email="student@example.test", password=generate_password_hash("student-pass-123"), role="student"),
            User(id="COMPANY-1", email="company@example.test", password=generate_password_hash("company-pass-123"), role="company"),
            User(id="COMPANY-2", email="other@example.test", password=generate_password_hash("other-pass-123"), role="company"),
            Student(id="STUDENT-1", name="Test Student", degree="BSc", resume="", cgpa=8.2, gender=True, status=False, branch="CS", graduation_year=2027),
            Company(id="COMPANY-1", name="Test Company", website="https://example.test", poc="Talent Team", status="approved"),
            Company(id="COMPANY-2", name="Other Company", website="https://other.example.test", poc="HR", status="approved"),
        ])
        db.session.flush()
        db.session.add_all([
            Drive(id="DRIVE-1", company_id="COMPANY-1", title="Backend Engineer", desc="Build APIs", preference="Python, SQL", eligible_branches="CS", eligible_years="2027", min_cgpa=7, drive_date=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=20), deadline=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=10), ctc=18, status="approved"),
            Drive(id="DRIVE-2", company_id="COMPANY-1", title="Platform Engineer", desc="Build platforms", preference="Linux", eligible_branches="CS", eligible_years="2027", min_cgpa=7, drive_date=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=25), deadline=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=12), ctc=20, status="approved"),
            Drive(id="DRIVE-OTHER", company_id="COMPANY-2", title="Other company role", desc="Private", preference="", min_cgpa=4, drive_date=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=20), deadline=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=10), ctc=10, status="approved"),
        ])
        db.session.commit()

    # No external cache or broker is needed for route behavior assertions.
    monkeypatch.setattr("application.routes.cache.clear", lambda: True)
    monkeypatch.setattr("application.routes.application_update.delay", lambda *args, **kwargs: None)
    with app.test_client() as client:
        yield client
    with app.app_context():
        db.session.remove()
        db.drop_all()


def token_for(client, email, password):
    source_ip = f"192.0.2.{secrets.randbelow(200) + 1}"
    response = client.post("/login", json={"email": email, "password": password}, environ_overrides={"REMOTE_ADDR": source_ip})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.get_json()['access_token']}"}


def test_auth_role_boundaries_and_student_application_lifecycle(portal):
    student_headers = token_for(portal, "student@example.test", "student-pass-123")
    company_headers = token_for(portal, "company@example.test", "company-pass-123")

    assert portal.get("/student/applications").status_code == 401
    assert portal.get("/admin/companies", headers=student_headers).status_code == 403
    assert portal.post("/company/drive/applicant/update", json={}, headers=student_headers).status_code == 403
    assert portal.post("/login", json=["not", "an", "object"]).status_code == 400
    assert portal.post("/student/register", json=["not", "an", "object"]).status_code == 400

    # GET routes to the drive detail handler and cannot create an application.
    assert portal.get("/student/drive/apply?did=DRIVE-1", headers=student_headers).status_code == 404
    assert portal.post("/student/drive/apply", json={"did": "DRIVE-1"}, headers=student_headers).status_code == 200
    assert portal.post("/student/drive/apply", json={"did": "DRIVE-1"}, headers=student_headers).status_code == 409

    saved = portal.post("/student/saved/DRIVE-1", headers=student_headers)
    assert saved.status_code == 201
    assert [drive["id"] for drive in portal.get("/student/saved", headers=student_headers).get_json()] == ["DRIVE-1"]
    assert portal.delete("/student/saved/DRIVE-1", headers=student_headers).status_code == 200
    assert portal.get("/student/saved", headers=student_headers).get_json() == []

    assert portal.post("/student/applications/DRIVE-1/withdraw", headers=student_headers).status_code == 200
    assert portal.post("/student/applications/DRIVE-1/withdraw", headers=student_headers).status_code == 409

    assert portal.post("/student/drive/apply", json={"did": "DRIVE-2"}, headers=student_headers).status_code == 200
    with app.app_context():
        application = db.session.get(Application, ("DRIVE-2", "STUDENT-1"))
        application.status = "scheduled"
        db.session.commit()
    offer = portal.post("/company/drive/applicant/update", json={"did": "DRIVE-2", "sid": "STUDENT-1", "status": "offered"}, headers=company_headers)
    assert offer.status_code == 200
    assert portal.post("/student/applications/DRIVE-2/offer", json={"response": "decline"}, headers=student_headers).status_code == 200
    assert portal.post("/student/applications/DRIVE-2/offer", json={"response": "accept"}, headers=student_headers).status_code == 409


def test_student_signup_validation_and_login(portal):
    values = {
        "name": "New Student", "email": "new-student@example.test", "password": "new-student-pass-123",
        "degree": "BSc", "resume": "", "cgpa": 8.4, "gender": True, "branch": "EE", "graduation_year": 2028,
    }
    assert portal.post("/student/register", json={**values, "cgpa": 12}).status_code == 400
    assert portal.post("/student/register", json=values).status_code == 200
    assert portal.post("/student/register", json=values).status_code == 409
    assert portal.post("/login", json={"email": values["email"], "password": values["password"]}).status_code == 200


def test_student_async_csv_report_task_and_access_controls(portal, monkeypatch, tmp_path):
    import application.routes as routes
    import application.tasks as tasks

    student_headers = token_for(portal, "student@example.test", "student-pass-123")
    assert portal.post("/student/drive/apply", json={"did": "DRIVE-1"}, headers=student_headers).status_code == 200
    monkeypatch.setitem(app.config, "EXPORT_FOLDER", str(tmp_path))
    sent = []
    monkeypatch.setattr(routes.csv_report, "apply_async", lambda *args, **kwargs: None)
    monkeypatch.setattr(tasks, "send_email", lambda *args, **kwargs: sent.append(args))
    request = portal.post("/student/report", headers=student_headers)
    assert request.status_code == 202
    job_id = request.get_json()["job_id"]
    result = csv_report.apply(args=["STUDENT-1", job_id]).get()
    assert (tmp_path / result).is_file()
    assert b"Backend Engineer" in (tmp_path / result).read_bytes()
    assert portal.get(f"/student/report/status/{job_id}", headers=student_headers).get_json()["status"] == "completed"
    download = portal.get(f"/student/report/{job_id}", headers=student_headers)
    assert download.status_code == 200 and b"STUDENT-1" in download.data
    assert sent and sent[0][0] == "student@example.test"

    with app.app_context():
        db.session.add(User(id="STUDENT-OTHER", email="other-student@example.test", password=generate_password_hash("other-student-pass-123"), role="student"))
        db.session.add(Student(id="STUDENT-OTHER", name="Other Student", degree="BSc", resume="", cgpa=8, gender=False, status=False, branch="EE", graduation_year=2027))
        db.session.commit()
    other_headers = token_for(portal, "other-student@example.test", "other-student-pass-123")
    assert portal.get(f"/student/report/status/{job_id}", headers=other_headers).status_code == 404
    assert portal.get(f"/student/report/{job_id}", headers=other_headers).status_code == 404


def test_deadline_and_monthly_report_tasks(portal, monkeypatch):
    import application.tasks as tasks

    sent = []
    monkeypatch.setattr(tasks, "send_email", lambda *args, **kwargs: sent.append(args))
    with app.app_context():
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        db.session.get(Drive, "DRIVE-1").deadline = now + timedelta(hours=2)
        db.session.get(Drive, "DRIVE-OTHER").deadline = now - timedelta(hours=2)
        db.session.commit()
    result = deadline.apply().get()
    assert result == "Sent reminders to 1 students"
    assert portal.get("/notifications", headers=token_for(portal, "student@example.test", "student-pass-123")).get_json()["items"][0]["category"] == "deadline"
    with app.app_context():
        assert db.session.get(Drive, "DRIVE-OTHER").status == "closed"

    monthly = admin_report.apply().get()
    assert monthly is None
    assert any("admin@example.test" in args for args in sent)


def test_recruiter_cannot_review_another_company_drive(portal):
    with app.app_context():
        db.session.add(Application(drive_id="DRIVE-1", student_id="STUDENT-1", status="applied"))
        db.session.commit()
    other_headers = token_for(portal, "other@example.test", "other-pass-123")
    assert portal.get("/company/drive/applicant?did=DRIVE-1", headers=other_headers).status_code == 404
    assert portal.post("/company/drive/applicant/update", json={"did": "DRIVE-1", "sid": "STUDENT-1", "status": "shortlisted"}, headers=other_headers).status_code == 404


def test_password_reset_is_one_time_and_revokes_existing_sessions(portal, monkeypatch):
    import application.routes as routes

    sent = {}
    monkeypatch.setattr(routes, "send_email", lambda recipient, subject, body, *_args, **_kwargs: sent.update(body=body))
    old_headers = token_for(portal, "student@example.test", "student-pass-123")
    request_response = portal.post("/password-reset/request", json={"email": "student@example.test"})
    assert request_response.status_code == 200
    assert request_response.get_json() == portal.post("/password-reset/request", json={"email": "unknown@example.test"}).get_json()
    token = sent["body"].split("token=", 1)[1]

    reset = portal.post("/password-reset/confirm", json={"token": token, "password": "new-student-pass-456"})
    assert reset.status_code == 200
    assert portal.post("/password-reset/confirm", json={"token": token, "password": "another-pass-789"}).status_code == 400
    assert portal.get("/whoami", headers=old_headers).status_code == 401
    assert portal.post("/login", json={"email": "student@example.test", "password": "student-pass-123"}).status_code == 401
    assert portal.post("/login", json={"email": "student@example.test", "password": "new-student-pass-456"}).status_code == 200


def test_admin_company_drive_student_hiring_workflow(portal):
    admin_headers = token_for(portal, "admin@example.test", "admin-pass-123")
    assert portal.post("/company/register", json={
        "name": "New Recruiter", "email": "new-company@example.test", "password": "new-company-pass-123",
        "website": "https://new-company.example.test", "poc": "Campus Team",
    }).status_code == 200
    company_headers = token_for(portal, "new-company@example.test", "new-company-pass-123")
    company_id = portal.get("/whoami", headers=company_headers).get_json()["id"]
    assert portal.post(f"/admin/approve_company/{company_id}", headers=admin_headers).status_code == 200

    create = portal.post("/company/new_drive", json={
        "title": "Graduate Engineer", "desc": "Join the platform team", "pref": "Python, APIs",
        "min_cgpa": 7, "ctc": 16, "eligible_branches": "CS", "eligible_years": "2027",
        "drive_date": (datetime.now(timezone.utc) + timedelta(days=30)).date().isoformat(),
        "deadline": (datetime.now(timezone.utc) + timedelta(days=15)).date().isoformat() + "T23:59:00Z",
    }, headers=company_headers)
    assert create.status_code == 200, create.get_data(as_text=True)
    new_drive_id = create.get_json()[0]["id"]
    assert portal.post(f"/admin/verify_drive/{new_drive_id}", json={"status": "approved"}, headers=admin_headers).status_code == 200

    student_headers = token_for(portal, "student@example.test", "student-pass-123")
    assert new_drive_id in [drive["id"] for drive in portal.get("/student/drives", headers=student_headers).get_json()]
    assert portal.post("/student/drive/apply", json={"did": new_drive_id}, headers=student_headers).status_code == 200

    assert portal.post("/company/drive/applicant/update", json={"did": new_drive_id, "sid": "STUDENT-1", "status": "shortlisted"}, headers=company_headers).status_code == 200
    interview_time = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    assert portal.post("/company/drive/applicant/update", json={"did": new_drive_id, "sid": "STUDENT-1", "status": "scheduled", "time": interview_time}, headers=company_headers).status_code == 200
    assert portal.post("/company/drive/applicant/update", json={"did": new_drive_id, "sid": "STUDENT-1", "status": "offered"}, headers=company_headers).status_code == 200
    assert portal.post(f"/student/applications/{new_drive_id}/offer", json={"response": "accept"}, headers=student_headers).status_code == 200
    assert portal.get("/notifications", headers=student_headers).get_json()["unread_count"] >= 1


def test_company_can_edit_pending_drive_and_close_only_owned_open_drive(portal):
    company_headers = token_for(portal, "company@example.test", "company-pass-123")
    values = {
        "title": "Updated backend role", "desc": "New role details", "pref": "Python",
        "min_cgpa": 7, "ctc": 22, "eligible_branches": "CS", "eligible_years": "2027",
        "drive_date": (datetime.now(timezone.utc) + timedelta(days=30)).date().isoformat(),
        "deadline": (datetime.now(timezone.utc) + timedelta(days=15)).date().isoformat(),
    }
    assert portal.patch("/company/drives/DRIVE-1", json=values, headers=company_headers).status_code == 409
    with app.app_context():
        db.session.get(Drive, "DRIVE-1").status = "unapproved"
        db.session.commit()
        db.session.expire_all()
    assert portal.patch("/company/drives/DRIVE-1", json=values, headers=company_headers).status_code == 200
    with app.app_context():
        db.session.get(Drive, "DRIVE-1").status = "approved"
        db.session.commit()
        db.session.expire_all()
    assert portal.post("/company/drives/DRIVE-1/close", headers=company_headers).status_code == 200
    assert portal.post("/company/drives/DRIVE-OTHER/close", headers=company_headers).status_code == 404


def test_company_profile_updates_validate_values_and_persist(portal):
    company_headers = token_for(portal, "company@example.test", "company-pass-123")
    invalid = portal.post("/company/update", json={"website": "javascript:alert(1)"}, headers=company_headers)
    assert invalid.status_code == 400
    updated = portal.post("/company/update", json={"website": "https://careers.example.test", "poc": "Campus Talent"}, headers=company_headers)
    assert updated.status_code == 200
    assert portal.get("/whoami", headers=company_headers).get_json()["website"] == "https://careers.example.test"


def test_company_can_bulk_update_and_export_only_owned_drive_applicants(portal):
    with app.app_context():
        db.session.add_all([
            Application(drive_id="DRIVE-1", student_id="STUDENT-1", status="applied"),
        ])
        db.session.commit()
    company_headers = token_for(portal, "company@example.test", "company-pass-123")
    bulk = portal.post("/company/drives/DRIVE-1/applicants/bulk", json={"student_ids": ["STUDENT-1"], "status": "shortlisted"}, headers=company_headers)
    assert bulk.status_code == 200
    assert bulk.get_json()["updated"] == 1
    assert portal.post("/company/drives/DRIVE-1/applicants/bulk", json={"student_ids": ["STUDENT-1"], "status": "rejected"}, headers=company_headers).status_code == 409
    assert portal.post("/company/drives/DRIVE-1/applicants/bulk", json={"student_ids": ["STUDENT-1", "UNKNOWN"], "status": "rejected"}, headers=company_headers).status_code == 404
    assert portal.post("/company/drives/DRIVE-OTHER/applicants/bulk", json={"student_ids": ["STUDENT-1"], "status": "rejected"}, headers=company_headers).status_code == 404
    export = portal.get("/company/drives/DRIVE-1/applicants/export", headers=company_headers)
    assert export.status_code == 200
    assert "text/csv" in export.content_type
    assert b"STUDENT-1" in export.data and b"shortlisted" in export.data and b"student@example.test" in export.data
    student_headers = token_for(portal, "student@example.test", "student-pass-123")
    assert portal.get("/notifications", headers=student_headers).get_json()["items"][0]["category"] == "application"
    other_headers = token_for(portal, "other@example.test", "other-pass-123")
    assert portal.get("/company/drives/DRIVE-1/applicants/export", headers=other_headers).status_code == 404


def test_admin_can_send_announcement_and_non_admin_cannot(portal):
    admin_headers = token_for(portal, "admin@example.test", "admin-pass-123")
    student_headers = token_for(portal, "student@example.test", "student-pass-123")
    payload = {"title": "Placement briefing", "message": "The briefing begins at 10:00."}
    assert portal.post("/admin/announcements", json=payload, headers=student_headers).status_code == 403
    assert portal.post("/admin/announcements", json={"title": "", "message": "No title"}, headers=admin_headers).status_code == 400
    response = portal.post("/admin/announcements", json=payload, headers=admin_headers)
    assert response.status_code == 201
    assert response.get_json()["recipients"] == 3
    notice_list = portal.get("/notifications", headers=student_headers).get_json()
    assert notice_list["items"][0]["category"] == "announcement"
    assert notice_list["items"][0]["title"] == "Placement briefing"
    notice_id = notice_list["items"][0]["id"]
    other_headers = token_for(portal, "other@example.test", "other-pass-123")
    assert portal.post(f"/notifications/{notice_id}/read", headers=other_headers).status_code == 404
    assert portal.post(f"/notifications/{notice_id}/read", headers=student_headers).status_code == 200


def test_admin_can_reject_block_and_restore_company_accounts(portal):
    admin_headers = token_for(portal, "admin@example.test", "admin-pass-123")
    first_company = token_for(portal, "company@example.test", "company-pass-123")
    other_company = token_for(portal, "other@example.test", "other-pass-123")

    assert portal.post("/admin/reject_company/COMPANY-1", headers=admin_headers).status_code == 200
    assert portal.get("/company/drives", headers=first_company).status_code == 403
    assert portal.post("/admin/approve_company/COMPANY-1", headers=admin_headers).status_code == 200
    assert portal.get("/company/drives", headers=first_company).status_code == 200

    assert portal.post("/admin/block_company/COMPANY-2", headers=admin_headers).status_code == 200
    assert portal.get("/company/drives", headers=other_company).status_code == 403
    assert portal.post("/admin/approve_company/COMPANY-2", headers=admin_headers).status_code == 200
    assert portal.get("/company/drives", headers=other_company).status_code == 200


@pytest.mark.parametrize(("field", "value", "message"), [
    ("cgpa", 6.9, "CGPA requirement"),
    ("branch", "EE", "branch is not eligible"),
    ("graduation_year", 2028, "graduation year is not eligible"),
])
def test_each_drive_eligibility_rule_is_enforced(portal, field, value, message):
    student_headers = token_for(portal, "student@example.test", "student-pass-123")
    with app.app_context():
        setattr(db.session.get(Student, "STUDENT-1"), field, value)
        db.session.commit()
    response = portal.post("/student/drive/apply", json={"did": "DRIVE-1"}, headers=student_headers)
    assert response.status_code == 400
    assert message in response.get_json()["message"]


def test_student_profile_and_resume_upload_validation(portal, monkeypatch, tmp_path):
    student_headers = token_for(portal, "student@example.test", "student-pass-123")
    assert portal.post("/student/update", json={"name": "Updated Student", "cgpa": 11}, headers=student_headers).status_code == 400
    updated = portal.post("/student/update", json={"name": "Updated Student", "cgpa": 8.9, "branch": "EE", "graduation_year": 2028}, headers=student_headers)
    assert updated.status_code == 200
    assert updated.get_json()["name"] == "Updated Student"
    monkeypatch.setitem(app.config, "RESUME_FOLDER", str(tmp_path))

    wrong_type = portal.post("/student/resume", data={"resume": (BytesIO(b"not a document"), "resume.txt")}, headers=student_headers, content_type="multipart/form-data")
    assert wrong_type.status_code == 400
    oversized = portal.post("/student/resume", data={"resume": (BytesIO(b"x" * (6 * 1024 * 1024 + 1)), "resume.pdf")}, headers=student_headers, content_type="multipart/form-data")
    assert oversized.status_code == 400

    document = Document()
    document.add_paragraph("Education\nBSc Computer Science")
    buffer = BytesIO()
    document.save(buffer)
    uploaded = portal.post("/student/resume", data={"resume": (BytesIO(buffer.getvalue()), "resume.docx")}, headers=student_headers, content_type="multipart/form-data")
    assert uploaded.status_code == 200
    stored_name = uploaded.get_json()["resume_filename"]
    assert (tmp_path / stored_name).is_file()
    visible_drive_ids = [drive["id"] for drive in portal.get("/student/drives", headers=student_headers).get_json()]
    assert "DRIVE-1" in visible_drive_ids
    assert portal.post("/student/drive/apply", json={"did": "DRIVE-1"}, headers=student_headers).status_code == 400
    with app.app_context():
        drive = db.session.get(Drive, "DRIVE-2")
        drive.eligible_branches = "All"
        drive.eligible_years = "All"
        db.session.commit()
    assert portal.post("/student/drive/apply", json={"did": "DRIVE-2"}, headers=student_headers).status_code == 200
    company_headers = token_for(portal, "company@example.test", "company-pass-123")
    assert portal.get("/company/drive/DRIVE-2/resume/STUDENT-1", headers=company_headers).data == buffer.getvalue()
    other_headers = token_for(portal, "other@example.test", "other-pass-123")
    assert portal.get("/company/drive/DRIVE-2/resume/STUDENT-1", headers=other_headers).status_code == 404


def test_login_rate_limit_returns_429(portal):
    app.config["RATELIMIT_ENABLED"] = True
    headers = {"REMOTE_ADDR": "198.51.100.42"}
    try:
        for _ in range(10):
            assert portal.post("/login", json={"email": "missing@example.test", "password": "wrong-password"}, environ_overrides=headers).status_code == 401
        limited = portal.post("/login", json={"email": "missing@example.test", "password": "wrong-password"}, environ_overrides=headers)
        assert limited.status_code == 429
    finally:
        app.config["RATELIMIT_ENABLED"] = False
