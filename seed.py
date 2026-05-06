"""Populate the database with realistic demo data for the video walkthrough.

Idempotent: running it twice rebuilds the dataset from scratch.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from app import create_app
from app.extensions import db
from app.models import (
    Announcement,
    Club,
    Event,
    EVENT_DRAFT,
    EVENT_PUBLISHED,
    Notification,
    Registration,
    Report,
    ROLE_ADMIN,
    ROLE_ORGANIZER,
    ROLE_STUDENT,
    User,
)


def reset() -> None:
    db.drop_all()
    db.create_all()


def seed() -> None:
    # Users
    admin = User(full_name="Aisha Admin", email="admin@unihub.kz", role=ROLE_ADMIN)
    admin.set_password("Admin123!")

    org_a = User(full_name="Daniyar Organizer", email="organizer@unihub.kz", role=ROLE_ORGANIZER)
    org_a.set_password("Organizer123!")

    org_b = User(full_name="Aliya Lead", email="aliya@unihub.kz", role=ROLE_ORGANIZER)
    org_b.set_password("Aliya123!")

    student = User(full_name="Kassymkhan Kanalbay", email="student@unihub.kz", role=ROLE_STUDENT)
    student.set_password("Student123!")

    student2 = User(full_name="Ayauzhan Ahanova", email="aya@unihub.kz", role=ROLE_STUDENT)
    student2.set_password("Aya12345!")

    student3 = User(full_name="Nurlan Aitbekov", email="nurlan@unihub.kz", role=ROLE_STUDENT)
    student3.set_password("Nurlan123!")

    db.session.add_all([admin, org_a, org_b, student, student2, student3])
    db.session.commit()

    # Clubs
    code_club = Club(
        name="AITU Coding Club",
        category="Tech",
        description=(
            "A community of student developers building side projects, hosting coding contests, "
            "and running weekly study groups for algorithms and web development."
        ),
        owner_id=org_a.id,
    )
    chess_club = Club(
        name="Chess Society",
        category="Academic",
        description=(
            "Casual and competitive chess for students of every skill level. We meet weekly, "
            "run an internal rating ladder, and organise inter-faculty tournaments."
        ),
        owner_id=org_a.id,
    )
    arts = Club(
        name="Arts & Culture Hub",
        category="Arts",
        description=(
            "Art exhibitions, open mic nights and creative workshops to keep AITU's cultural "
            "calendar lively throughout the semester."
        ),
        owner_id=org_b.id,
    )
    sports = Club(
        name="Astana Runners",
        category="Sports",
        description=(
            "Group runs around the campus and city, beginner-friendly training plans, and a "
            "monthly 5K with prizes."
        ),
        owner_id=org_b.id,
    )
    db.session.add_all([code_club, chess_club, arts, sports])
    db.session.commit()

    now = datetime.utcnow()
    events = [
        Event(
            title="Hackathon Kickoff: Build in 24 hours",
            description=(
                "A 24-hour hackathon for AITU students. Form teams, ship a prototype, present to "
                "judges. Free pizza and energy drinks. All skill levels welcome."
            ),
            location="AITU Main Hall, Block A",
            starts_at=now + timedelta(days=3, hours=2),
            capacity=80,
            status=EVENT_PUBLISHED,
            club_id=code_club.id,
        ),
        Event(
            title="Intro to Web Development Workshop",
            description=(
                "Beginner workshop covering HTML, CSS and JavaScript with a hands-on demo of a "
                "small web app. Bring your laptop."
            ),
            location="Lab 312",
            starts_at=now + timedelta(days=7),
            capacity=30,
            status=EVENT_PUBLISHED,
            club_id=code_club.id,
        ),
        Event(
            title="Chess Open Tournament",
            description=(
                "Open Swiss-system tournament across five rounds. Prizes for the top three plus a "
                "best-newcomer category."
            ),
            location="Library Floor 2",
            starts_at=now + timedelta(days=10, hours=3),
            capacity=40,
            status=EVENT_PUBLISHED,
            club_id=chess_club.id,
        ),
        Event(
            title="Spring Art Exhibition",
            description=(
                "Student paintings, photography and digital art curated by the Arts & Culture Hub. "
                "Refreshments and live acoustic performances."
            ),
            location="Atrium",
            starts_at=now + timedelta(days=14),
            capacity=120,
            status=EVENT_PUBLISHED,
            club_id=arts.id,
        ),
        Event(
            title="Saturday Morning 5K",
            description=(
                "Beginner-friendly 5K run starting from the campus gate. Warm-up at 08:50, run at "
                "09:00 sharp. Coffee after."
            ),
            location="Main campus gate",
            starts_at=now + timedelta(days=5, hours=9),
            capacity=60,
            status=EVENT_PUBLISHED,
            club_id=sports.id,
        ),
        Event(
            title="(Draft) Algorithms Contest #2",
            description="Internal contest for the Coding Club, draft until problem set is finalised.",
            location="TBD",
            starts_at=now + timedelta(days=21),
            capacity=50,
            status=EVENT_DRAFT,
            club_id=code_club.id,
        ),
    ]
    db.session.add_all(events)
    db.session.commit()

    # Pre-existing registrations for demo realism
    db.session.add_all(
        [
            Registration(user_id=student.id, event_id=events[0].id),
            Registration(user_id=student.id, event_id=events[2].id),
            Registration(user_id=student2.id, event_id=events[0].id),
            Registration(user_id=student2.id, event_id=events[3].id),
            Registration(user_id=student3.id, event_id=events[1].id),
            Registration(user_id=student3.id, event_id=events[4].id),
        ]
    )
    db.session.commit()

    # Announcements
    db.session.add_all(
        [
            Announcement(
                title="Hackathon teams announced",
                body=(
                    "Final team list has been posted at the entrance of Block A. Please confirm "
                    "your team by Wednesday. Sponsors will be visiting on day two."
                ),
                club_id=code_club.id,
                event_id=events[0].id,
            ),
            Announcement(
                title="Welcome new members",
                body=(
                    "We had a record sign-up week. Welcome to all new Coding Club members! Your "
                    "first study session is Friday at 18:00 in Lab 312."
                ),
                club_id=code_club.id,
            ),
            Announcement(
                title="Submit your art before Friday",
                body=(
                    "Artists wishing to participate in the Spring Exhibition must submit their "
                    "pieces by 18:00 Friday for curation."
                ),
                club_id=arts.id,
                event_id=events[3].id,
            ),
        ]
    )
    db.session.commit()

    # A pending moderation report for the demo
    db.session.add(
        Report(
            reporter_id=student3.id,
            target_type="announcement",
            target_id=Announcement.query.first().id,
            reason="Looks like spam: identical wording posted in another channel.",
        )
    )
    db.session.commit()

    print("[seed] Seeded successfully.")
    print("       Demo accounts (email / password):")
    print("       - admin@unihub.kz       / Admin123!")
    print("       - organizer@unihub.kz   / Organizer123!")
    print("       - aliya@unihub.kz       / Aliya123!")
    print("       - student@unihub.kz     / Student123!")
    print("       - aya@unihub.kz         / Aya12345!")
    print("       - nurlan@unihub.kz      / Nurlan123!")


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        reset()
        seed()
