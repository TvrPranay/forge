"""Who an announcement is for. One class per audience answers both questions: who to email, and may this person see it.

To add an audience: add the choice on the model and a class here. Nothing else changes.
"""
from apps.authentication.models import Role, User

from .models import Announcement

RULES = {}


def rule(audience):
    def register(cls):
        RULES[audience] = cls()
        return cls
    return register


@rule(Announcement.Audience.JUDGES)
class Judges:
    def recipients(self, announcement):
        return User.objects.filter(role=Role.JUDGE, is_active=True)

    def includes(self, announcement, user, membership):
        return user.role == Role.JUDGE


@rule(Announcement.Audience.PARTICIPANTS)
class Participants:
    """Members of confirmed teams. Narrower audiences refine this one."""

    def recipients(self, announcement):
        return User.objects.filter(is_active=True, participation__team__registration__status="confirmed")

    def includes(self, announcement, user, membership):
        return membership is not None and membership.team.registration.status == "confirmed"


@rule(Announcement.Audience.TEAM_LEADERS)
class TeamLeaders(Participants):
    def recipients(self, announcement):
        return super().recipients(announcement).filter(participation__is_leader=True)

    def includes(self, announcement, user, membership):
        return super().includes(announcement, user, membership) and membership.is_leader


@rule(Announcement.Audience.TEAMS)
class SelectedTeams(Participants):
    @staticmethod
    def codes(announcement):
        return {c.strip().upper() for c in announcement.team_codes.split(",") if c.strip()}

    def recipients(self, announcement):
        return super().recipients(announcement).filter(participation__team__code__in=self.codes(announcement))

    def includes(self, announcement, user, membership):
        return super().includes(announcement, user, membership) and membership.team.code in self.codes(announcement)
