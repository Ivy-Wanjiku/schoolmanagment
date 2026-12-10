from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from school.models import Assignment, Classroom, Learner, User


class Command(BaseCommand):
    help = "Demo accounts for local development only (password: demo12345)"

    def handle(self, *args, **kwargs):
        if not settings.DEBUG:
            raise CommandError("Only runs with DEBUG=1")

        def user(username, role, first, last):
            u, _ = User.objects.get_or_create(
                username=username, defaults={"role": role, "first_name": first, "last_name": last})
            u.set_password("demo12345")
            u.save()
            return u

        teacher = user("teacher", "teacher", "Grace", "Otieno")
        parent = user("parent", "parent", "Mary", "Njeri")
        kid = user("learner", "learner", "Brian", "Kamau")
        room, _ = Classroom.objects.get_or_create(name="Grade 4", defaults={"teacher": teacher})
        learner, _ = Learner.objects.get_or_create(
            user=kid, defaults={"admission_no": "DEMO1", "classroom": room})
        learner.parents.add(parent)
        Assignment.objects.get_or_create(classroom=room, title="Fractions practice", defaults={
            "instructions": "Write three fractions that are equal to one half.",
            "due_date": timezone.localdate() + timedelta(days=5)})
        self.stdout.write("Ready: teacher, parent, learner / demo12345")
