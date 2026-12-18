from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from config.demo import demo_user
from tasks.models import Project, Task

TASKS = [
    ("Bosh sahifa dizayni", "done", 2, -3),
    ("Ro'yxatdan o'tish formasi", "doing", 3, 2),
    ("Admin panelni sozlash", "doing", 2, 5),
    ("Yangiliklar bo'limi", "todo", 2, 7),
    ("Rasmlar galereyasi", "todo", 1, 10),
    ("Hostingga joylash", "todo", 3, 14),
]


class Command(BaseCommand):
    help = "Namunaviy loyihalar, vazifalar va foydalanuvchilarni yaratadi"

    def handle(self, *args, **options):
        lead = demo_user("rahbar", "lead")
        member = demo_user("xodim", "member")
        public, _ = Project.objects.get_or_create(
            title="Maktab sayti",
            defaults={"owner": lead, "is_public": True, "description": "Maktab uchun yangi veb-sayt."},
        )
        private, _ = Project.objects.get_or_create(
            title="Ichki hisobot", defaults={"owner": lead, "description": "Faqat jamoa a'zolari ko'radi."}
        )
        for project in (public, private):
            project.members.add(lead, member)
        today = timezone.localdate()
        for number, (title, status, priority, days) in enumerate(TASKS):
            Task.objects.get_or_create(
                project=public,
                title=title,
                defaults={
                    "status": status,
                    "priority": priority,
                    "created_by": lead,
                    "assignee": member if number % 2 else lead,
                    "due_date": today + timedelta(days=days),
                },
            )
        Task.objects.get_or_create(
            project=private, title="Choraklik hisobotni tayyorlash", defaults={"created_by": lead, "assignee": member}
        )
        self.stdout.write(self.style.SUCCESS("Namunaviy ma'lumotlar tayyor."))
