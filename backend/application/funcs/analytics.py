import re
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from statistics import median

from sqlalchemy import func, or_

from ..database import db
from ..models import Application, Company, Drive, Student


PUBLIC_DRIVE_STATUSES = ("approved", "closed", "expired")
APPLICATION_STATUSES = ("applied", "shortlisted", "scheduled", "selected", "rejected")


def public_stats():
    """Return aggregate placement information only; never serialize account IDs."""
    total_students = Student.query.count()
    total_companies = Company.query.filter_by(status="approved").count()
    total_drives = Drive.query.filter(Drive.status.in_(PUBLIC_DRIVE_STATUSES)).count()
    selected = db.session.query(func.count(func.distinct(Application.student_id))).filter_by(status="selected").scalar() or 0
    avg_ctc = db.session.query(func.avg(Drive.ctc)).filter(
        Drive.status.in_(PUBLIC_DRIVE_STATUSES)
    ).scalar()

    now = datetime.now(timezone.utc)
    current_month = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
    month_starts = []
    year, month = current_month.year, current_month.month
    for _ in range(5, -1, -1):
        month_starts.append(datetime(year, month, 1, tzinfo=timezone.utc))
        month -= 1
        if month == 0:
            year -= 1
            month = 12

    monthly_trend = []
    for index, start in enumerate(month_starts):
        if index + 1 < len(month_starts):
            end = month_starts[index + 1]
        else:
            end = now
        applications_count = Application.query.filter(
            Application.dated >= start, Application.dated < end
        ).count()
        placements_count = Application.query.filter(
            Application.updated >= start,
            Application.updated < end,
            Application.status == "selected",
        ).count()
        monthly_trend.append({
            "month": start.strftime("%b %Y"),
            "applications": applications_count,
            "placements": placements_count,
        })

    companies = Company.query.filter_by(status="approved").all()
    top_companies = []
    for company in companies:
        drives = [drive for drive in company.drives if drive.status in PUBLIC_DRIVE_STATUSES]
        if drives:
            top_companies.append({
                "name": company.name,
                "drives": len(drives),
                "avg_ctc": round(sum(float(drive.ctc or 0) for drive in drives) / len(drives), 2),
            })
    top_companies.sort(key=lambda item: (-item["drives"], item["name"].casefold()))

    status_distribution = {
        status: Application.query.filter_by(status=status).count()
        for status in APPLICATION_STATUSES
    }
    skill_counts = Counter()
    for drive in Drive.query.filter(Drive.status.in_(PUBLIC_DRIVE_STATUSES)).all():
        for term in re.split(r"[,;\n]+", drive.preference or ""):
            term = " ".join(term.split())
            if term:
                skill_counts[term] += 1

    return {
        "total_students": total_students,
        "total_companies": total_companies,
        "total_drives": total_drives,
        "total_placements": selected,
        "avg_ctc": round(float(avg_ctc or 0), 2),
        "monthly_trend": monthly_trend,
        "top_companies": top_companies[:5],
        "status_distribution": status_distribution,
        "top_skills": [{"skill": term, "count": count} for term, count in skill_counts.most_common(8)],
    }


def _date_window(start_value=None, end_value=None):
    today = datetime.now(timezone.utc).date()
    end = date.fromisoformat(end_value) if end_value else today
    start = date.fromisoformat(start_value) if start_value else end - timedelta(days=179)
    if start > end:
        raise ValueError("Start date must be on or before end date.")
    start_dt = datetime.combine(start, time.min)
    end_dt = datetime.combine(end + timedelta(days=1), time.min)
    return start, end, start_dt, end_dt


def _monthly_series(applications, start, end):
    totals = Counter()
    placements = Counter()
    for application in applications:
        created = application.dated.replace(tzinfo=None) if application.dated else None
        updated = application.updated.replace(tzinfo=None) if application.updated else None
        if created:
            totals[(created.year, created.month)] += 1
        if application.status == "selected" and updated:
            placements[(updated.year, updated.month)] += 1
    rows = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        key = (year, month)
        rows.append({
            "month": date(year, month, 1).strftime("%b %Y"),
            "applications": totals[key],
            "placements": placements[key],
        })
        month += 1
        if month > 12:
            year += 1
            month = 1
    return rows


def student_analytics(student_id, start_value=None, end_value=None):
    start, end, start_dt, end_dt = _date_window(start_value, end_value)
    applications = Application.query.filter(
        Application.student_id == student_id,
        Application.dated >= start_dt,
        Application.dated < end_dt,
    ).all()
    statuses = Counter(application.status for application in applications)
    return {
        "range": {"start": start.isoformat(), "end": end.isoformat()},
        "total_applications": len(applications),
        "under_review": statuses["applied"] + statuses["shortlisted"],
        "shortlisted": statuses["shortlisted"],
        "interview_invitations": statuses["scheduled"],
        "selected": statuses["selected"],
        "selection_rate": round(statuses["selected"] / len(applications) * 100, 1) if applications else 0,
        "status_distribution": {key: statuses[key] for key in APPLICATION_STATUSES},
        "monthly_trend": _monthly_series(applications, start, end),
    }


def company_analytics(company_id, start_value=None, end_value=None):
    start, end, start_dt, end_dt = _date_window(start_value, end_value)
    drives = Drive.query.filter_by(company_id=company_id).all()
    drive_ids = [drive.id for drive in drives]
    utc_now = datetime.now(timezone.utc).replace(tzinfo=None)
    active_openings = sum(1 for drive in drives if drive.status == "approved" and drive.deadline.replace(tzinfo=None) >= utc_now)
    applications = Application.query.filter(
        Application.drive_id.in_(drive_ids) if drive_ids else Application.drive_id == "",
        Application.dated >= start_dt,
        Application.dated < end_dt,
    ).all()
    statuses = Counter(application.status for application in applications)
    return {
        "range": {"start": start.isoformat(), "end": end.isoformat()},
        "active_job_openings": active_openings,
        "total_applicants": len(applications),
        "shortlisted_candidates": statuses["shortlisted"],
        "interview_invitations": statuses["scheduled"],
        "selected": statuses["selected"],
        "interview_conversion_rate": round(statuses["selected"] / statuses["scheduled"] * 100, 1) if statuses["scheduled"] else 0,
        "status_distribution": {key: statuses[key] for key in APPLICATION_STATUSES},
        "monthly_trend": _monthly_series(applications, start, end),
    }


def admin_analytics(start_value=None, end_value=None):
    start, end, start_dt, end_dt = _date_window(start_value, end_value)
    applications = Application.query.filter(or_(
        (Application.dated >= start_dt) & (Application.dated < end_dt),
        (Application.updated >= start_dt) & (Application.updated < end_dt),
    )).all()
    selected = [application for application in applications if application.status == "selected"]
    selected_student_ids = {application.student_id for application in selected}
    students = Student.query.filter_by(status=False).all()
    student_by_id = {student.id: student for student in students}
    utc_now = datetime.now(timezone.utc).replace(tzinfo=None)
    current_drives = Drive.query.filter(Drive.status == "approved", Drive.deadline >= utc_now).all()
    public_drives = Drive.query.filter(Drive.status.in_(PUBLIC_DRIVE_STATUSES)).all()

    eligible_ids = set()
    for student in students:
        for drive in current_drives:
            branches = [item.strip().casefold() for item in (drive.eligible_branches or "All").split(",")]
            years = [item.strip() for item in (drive.eligible_years or "All").split(",")]
            if float(student.cgpa) < float(drive.min_cgpa):
                continue
            if "all" not in branches and (student.branch or "").strip().casefold() not in branches:
                continue
            if "All" not in years and str(student.graduation_year or "") not in years:
                continue
            eligible_ids.add(student.id)
            break

    selected_values = []
    company_hiring = Counter()
    branch_total = Counter()
    branch_placed_students = {}
    selected_drive_map = {drive.id: drive for drive in public_drives}
    for student in students:
        branch_total[student.branch or "Not specified"] += 1
    for application in selected:
        drive = selected_drive_map.get(application.drive_id)
        student = student_by_id.get(application.student_id)
        if drive:
            selected_values.append(float(drive.ctc))
            if drive.company:
                company_hiring[drive.company.name] += 1
        if student:
            branch_placed_students.setdefault(student.branch or "Not specified", set()).add(student.id)

    overall_denominator = len(students)
    eligible_placed = len(eligible_ids.intersection(selected_student_ids))
    return {
        "range": {"start": start.isoformat(), "end": end.isoformat()},
        "total_students": overall_denominator,
        "eligible_students": len(eligible_ids),
        "placed_students": len(selected_student_ids),
        "eligible_placed_students": eligible_placed,
        "placement_percentage": round(len(selected_student_ids) / overall_denominator * 100, 1) if overall_denominator else 0,
        "eligible_placement_percentage": round(eligible_placed / len(eligible_ids) * 100, 1) if eligible_ids else 0,
        "salary": {
            "highest_ctc": max(selected_values, default=0),
            "average_ctc": round(sum(selected_values) / len(selected_values), 2) if selected_values else 0,
            "median_ctc": round(median(selected_values), 2) if selected_values else 0,
            "unit": "LPA",
        },
        "department_placements": [
            {"department": department, "students": count, "placed": len(branch_placed_students.get(department, set()))}
            for department, count in sorted(branch_total.items())
        ],
        "company_hiring": [{"company": name, "selected": count} for name, count in company_hiring.most_common(10)],
        "monthly_trend": _monthly_series(applications, start, end),
        "yearly_placements": _yearly_placements(selected, selected_drive_map),
    }


def _yearly_placements(selected, drives):
    years = Counter()
    for application in selected:
        drive = drives.get(application.drive_id)
        date_value = (drive.drive_date if drive else None) or application.updated or application.dated
        if date_value:
            years[date_value.year] += 1
    return [{"year": year, "placements": count} for year, count in sorted(years.items())]


_STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by", "from", "as", "is", "was", "are", "were", "be", "been", "being", "have", "has", "had", "do", "does", "did", "will", "would", "could", "should", "may", "might", "can", "this", "that", "these", "those", "it", "its", "we", "you", "they", "not", "no", "if", "so", "up", "out", "about", "into", "over", "after", "also", "very", "just", "role", "work", "working", "experience", "looking", "required", "must", "good", "strong",
}


def ats_score(resume_text, job_description, preferences=""):
    """Score keyword overlap in memory. Submitted resume content is never persisted."""
    combined = f"{job_description} {preferences}"
    keywords = set()
    for raw in re.findall(r"[A-Za-z0-9+#.]+", combined.lower()):
        phrase = " ".join(raw.split()).strip(" \t\r\n,;:()[]{}").rstrip(".")
        if len(phrase) >= 2 and phrase not in _STOP_WORDS and not phrase.isdigit():
            keywords.add(phrase)
    for phrase in re.split(r"[,;\n]+", preferences or ""):
        phrase = " ".join(re.findall(r"[A-Za-z0-9+#.]+", phrase.lower())).strip(" \t\r\n,;:()[]{}").rstrip(".")
        if len(phrase) >= 2:
            keywords.add(phrase)

    resume = (resume_text or "").lower()
    matched = sorted(keyword for keyword in keywords if re.search(r"(?<![a-z0-9])" + re.escape(keyword) + r"(?![a-z0-9])", resume))
    missing = sorted(keywords.difference(matched))
    total = len(keywords)
    return {
        "score": round(len(matched) / total * 100) if total else 0,
        "matched": matched,
        "missing": missing,
        "total_keywords": total,
    }
