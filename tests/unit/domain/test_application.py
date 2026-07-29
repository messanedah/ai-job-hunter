from __future__ import annotations

from datetime import date, datetime

from job_hunter.domain.entities.application import Application
from job_hunter.domain.enums import ApplicationStatus


def make_application(**overrides: object) -> Application:
    defaults: dict[str, object] = {
        "id": 1,
        "job_id": 1,
        "status": ApplicationStatus.TO_APPLY,
        "notes": None,
        "applied_at": None,
        "updated_at": datetime(2026, 7, 28, 12, 0, 0),
    }
    defaults.update(overrides)
    return Application(**defaults)  # type: ignore[arg-type]


class TestWithStatus:
    def test_updates_status(self) -> None:
        application = make_application()

        updated = application.with_status(ApplicationStatus.APPLIED)

        assert updated.status is ApplicationStatus.APPLIED
        assert application.status is ApplicationStatus.TO_APPLY  # immuable

    def test_sets_notes_when_none_existed(self) -> None:
        application = make_application(notes=None)

        updated = application.with_status(ApplicationStatus.APPLIED, notes="Envoyée par courriel")

        assert updated.notes == "Envoyée par courriel"

    def test_appends_notes_to_existing_notes(self) -> None:
        application = make_application(notes="Contact : Jean Dupont")

        updated = application.with_status(ApplicationStatus.INTERVIEW, notes="Entrevue le 5 août")

        assert updated.notes == "Contact : Jean Dupont\nEntrevue le 5 août"

    def test_sets_applied_at_when_provided(self) -> None:
        application = make_application(applied_at=None)

        updated = application.with_status(ApplicationStatus.APPLIED, applied_at=date(2026, 7, 28))

        assert updated.applied_at == date(2026, 7, 28)

    def test_keeps_existing_applied_at_when_not_provided(self) -> None:
        application = make_application(applied_at=date(2026, 7, 1))

        updated = application.with_status(ApplicationStatus.INTERVIEW)

        assert updated.applied_at == date(2026, 7, 1)
