"""End-to-end smoke test that exercises every FR through the Flask test client.

Run after `python seed.py`. Prints a green PASS line per requirement and
returns non-zero on failure so it can be added to CI later.
"""
from __future__ import annotations

import re
import sys

from app import create_app
from app.models import Announcement, Club, Event, EVENT_PUBLISHED, User
from app.extensions import db


def _csrf(html: bytes) -> str:
    m = re.search(rb'name="csrf_token"[^>]*value="([^"]+)"', html)
    if not m:
        raise RuntimeError("csrf token not found in response")
    return m.group(1).decode()


def _login(client, email: str, password: str) -> None:
    page = client.get("/auth/login")
    token = _csrf(page.data)
    r = client.post(
        "/auth/login",
        data={"csrf_token": token, "email": email, "password": password},
        follow_redirects=True,
    )
    assert r.status_code == 200, f"login failed for {email}"


def _logout(client) -> None:
    client.get("/auth/logout", follow_redirects=True)


def main() -> int:
    app = create_app()
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        status = "PASS" if ok else "FAIL"
        line = f"[{status}] {name}"
        if detail and not ok:
            line += f"  -> {detail}"
        print(line)
        if not ok:
            failures.append(name)

    with app.app_context(), app.test_client() as c:
        # FR1 - registration + login
        page = c.get("/auth/register")
        token = _csrf(page.data)
        r = c.post(
            "/auth/register",
            data={
                "csrf_token": token,
                "full_name": "Smoke Tester",
                "email": "smoke@example.com",
                "password": "SmokeTest1!",
                "confirm": "SmokeTest1!",
                "role": "student",
                "submit": "Create account",
            },
            follow_redirects=True,
        )
        check("FR1 register+login student", r.status_code == 200 and b"Welcome" in r.data, str(r.status_code))
        _logout(c)
        _login(c, "smoke@example.com", "SmokeTest1!")
        page = c.get("/auth/profile")
        token = _csrf(page.data)
        r = c.post(
            "/auth/profile",
            data={
                "csrf_token": token,
                "full_name": "Smoke Tester Updated",
                "bio": "Hello world",
                "new_password": "",
                "submit": "Save changes",
            },
            follow_redirects=True,
        )
        check("FR1 profile update", r.status_code == 200 and b"Profile updated" in r.data)
        _logout(c)

        # FR2 - browse clubs (no auth required)
        r = c.get("/clubs/")
        check("FR2 browse clubs", r.status_code == 200 and b"AITU Coding Club" in r.data)
        club = Club.query.filter_by(name="AITU Coding Club").first()
        r = c.get(f"/clubs/{club.id}")
        check("FR2 club detail", r.status_code == 200 and b"Coding Club" in r.data)

        # FR3 - organizer creates a club
        _login(c, "organizer@unihub.kz", "Organizer123!")
        page = c.get("/clubs/new")
        token = _csrf(page.data)
        r = c.post(
            "/clubs/new",
            data={
                "csrf_token": token,
                "name": "Robotics Lab",
                "category": "Tech",
                "description": "Hands-on robotics workshops, RC car nights, and Arduino tutorials.",
                "submit": "Save club",
            },
            follow_redirects=True,
        )
        check("FR3 organizer creates club", r.status_code == 200 and b"Robotics Lab" in r.data)
        new_club = Club.query.filter_by(name="Robotics Lab").first()

        # FR4 - organizer creates and publishes an event
        from datetime import datetime, timedelta

        starts_at = (datetime.utcnow() + timedelta(days=4)).strftime("%Y-%m-%dT%H:%M")
        page = c.get("/events/new")
        token = _csrf(page.data)
        r = c.post(
            "/events/new",
            data={
                "csrf_token": token,
                "club_id": str(new_club.id),
                "title": "Robotics Open House",
                "description": "Demos and tours of the lab, plus an introductory workshop on motors.",
                "location": "Robotics Lab, Block C",
                "starts_at": starts_at,
                "capacity": 25,
                "status": "published",
                "submit": "Save event",
            },
            follow_redirects=True,
        )
        check("FR4 organizer creates+publishes event", r.status_code == 200 and b"Robotics Open House" in r.data)
        ev = Event.query.filter_by(title="Robotics Open House").first()

        # FR7 - organizer posts an announcement
        page = c.get(f"/announcements/new/{new_club.id}")
        token = _csrf(page.data)
        r = c.post(
            f"/announcements/new/{new_club.id}",
            data={
                "csrf_token": token,
                "title": "Open house this Saturday",
                "body": "Doors open at 14:00. Refreshments provided. Bring a friend!",
                "event_id": str(ev.id),
                "submit": "Publish announcement",
            },
            follow_redirects=True,
        )
        check("FR7 organizer posts announcement", r.status_code == 200 and b"Open house this Saturday" in r.data)
        _logout(c)

        # FR5 - student RSVPs and sees event in dashboard
        _login(c, "student@unihub.kz", "Student123!")
        page = c.get(f"/events/{ev.id}")
        token = _csrf(page.data)
        r = c.post(
            f"/events/{ev.id}/register",
            data={"csrf_token": token},
            follow_redirects=True,
        )
        check("FR5 student RSVPs", r.status_code == 200 and b"You are registered" in r.data)
        r = c.get("/dashboard")
        check("FR5 dashboard shows registration", b"Robotics Open House" in r.data)

        # FR8 - student now has an unread notification (announcement was sent before RSVP, so RSVP-after-announcement won't trigger; create another announcement to test).
        _logout(c)
        _login(c, "organizer@unihub.kz", "Organizer123!")
        page = c.get(f"/announcements/new/{new_club.id}")
        token = _csrf(page.data)
        r = c.post(
            f"/announcements/new/{new_club.id}",
            data={
                "csrf_token": token,
                "title": "Reminder: open house tomorrow",
                "body": "Please arrive 10 minutes early to sign in at the front desk.",
                "event_id": str(ev.id),
                "submit": "Publish announcement",
            },
            follow_redirects=True,
        )
        _logout(c)
        _login(c, "student@unihub.kz", "Student123!")
        r = c.get("/notifications")
        check("FR8 student receives notification", r.status_code == 200 and b"open house tomorrow" in r.data.lower() or b"Reminder" in r.data)
        _logout(c)

        # FR6 - organizer views participant list
        _login(c, "organizer@unihub.kz", "Organizer123!")
        r = c.get(f"/events/{ev.id}/participants")
        check("FR6 organizer sees participants", r.status_code == 200 and b"Kassymkhan" in r.data)
        _logout(c)

        # FR9 - search & filter
        r = c.get("/clubs/?q=robotics")
        check("FR9 club search", r.status_code == 200 and b"Robotics Lab" in r.data)
        r = c.get("/events/?q=robotics&category=Tech&when=upcoming")
        check("FR9 event search+filter", r.status_code == 200 and b"Robotics Open House" in r.data)

        # FR10 - admin moderation: report + remove
        _login(c, "nurlan@unihub.kz", "Nurlan123!")
        page = c.get(f"/events/{ev.id}/report")
        token = _csrf(page.data)
        r = c.post(
            f"/events/{ev.id}/report",
            data={"csrf_token": token, "reason": "Looks suspicious to me, please review.", "submit": "Submit report"},
            follow_redirects=True,
        )
        check("FR10 student reports event", r.status_code == 200 and b"Report submitted" in r.data)
        _logout(c)

        _login(c, "admin@unihub.kz", "Admin123!")
        r = c.get("/admin/")
        check("FR10 admin dashboard", r.status_code == 200 and b"Open reports" in r.data)
        page = c.get("/admin/reports?status=open")
        token = _csrf(page.data)
        # find the latest report id
        from app.models import Report

        rep = Report.query.filter_by(target_type="event", target_id=ev.id).order_by(Report.id.desc()).first()
        r = c.post(
            f"/admin/reports/{rep.id}/dismiss",
            data={"csrf_token": token},
            follow_redirects=True,
        )
        check("FR10 admin dismisses report", r.status_code == 200)
        _logout(c)

        # NFR3 sanity - role gate prevents student from creating clubs
        _login(c, "student@unihub.kz", "Student123!")
        r = c.get("/clubs/new", follow_redirects=False)
        check("NFR3 RBAC blocks student from /clubs/new", r.status_code in (302, 403))
        _logout(c)

    if failures:
        print(f"\n{len(failures)} smoke check(s) failed: {failures}")
        return 1
    print("\nAll smoke checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
