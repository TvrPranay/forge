from django.apps import AppConfig


class AuthenticationConfig(AppConfig):
    name = "apps.authentication"
    label = "authentication"

    def ready(self):
        from . import services  # noqa: F401  registers the account links used in emails
