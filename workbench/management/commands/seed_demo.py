from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from workbench.models import RoleChoices, UserProfile


class Command(BaseCommand):
    help = "Create or verify explicit local demo users"

    def handle(self, *args, **options):
        if not settings.DEMO_ENABLED:
            raise CommandError("DEMO_ENABLED must be explicitly 1")
        password = settings.DEMO_PASSWORD
        if not password:
            raise CommandError("DEMO_PASSWORD is required")
        for role in ("clerk", "reviewer", "analyst", "admin"):
            user, created = User.objects.get_or_create(username=role)
            if created:
                user.set_password(password)
                user.save(update_fields=["password"])
            profile, _ = UserProfile.objects.get_or_create(user=user)
            if profile.role != role:
                profile.role = role
                profile.save(update_fields=["role"])
        self.stdout.write(self.style.SUCCESS("Demo users verified"))
