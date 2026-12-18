from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models import Q

from config.storage import private_storage
from config.validators import validate_file_size


class ProjectQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Ochiq loyihalar va foydalanuvchi a'zo bo'lgan loyihalar."""
        if not user.is_authenticated:
            return self.filter(is_public=True)
        return self.filter(Q(is_public=True) | Q(pk__in=user.projects.values("pk")))


class Project(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_projects",
        verbose_name="Egasi",
    )
    title = models.CharField("Nomi", max_length=150)
    description = models.TextField("Tavsif", blank=True)
    is_public = models.BooleanField(
        "Ochiq loyiha", default=False, help_text="Ochiq loyihani hamma ko'radi, lekin o'zgartira olmaydi"
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="projects", blank=True, verbose_name="A'zolar"
    )
    created_at = models.DateTimeField("Yaratilgan", auto_now_add=True)

    objects = ProjectQuerySet.as_manager()

    class Meta:
        verbose_name = "Loyiha"
        verbose_name_plural = "Loyihalar"
        ordering = ["title", "id"]

    def __str__(self):
        return self.title


class TaskQuerySet(models.QuerySet):
    def visible_to(self, user):
        return self.filter(project__in=Project.objects.visible_to(user))


class Task(models.Model):
    class Status(models.TextChoices):
        TODO = "todo", "Bajarilishi kerak"
        DOING = "doing", "Jarayonda"
        DONE = "done", "Bajarildi"

    class Priority(models.IntegerChoices):
        LOW = 1, "Past"
        MEDIUM = 2, "O'rta"
        HIGH = 3, "Yuqori"

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="tasks", verbose_name="Loyiha"
    )
    title = models.CharField("Nomi", max_length=200)
    description = models.TextField("Tavsif", blank=True)
    status = models.CharField("Holati", max_length=10, choices=Status.choices, default=Status.TODO)
    priority = models.PositiveSmallIntegerField(
        "Muhimligi", choices=Priority.choices, default=Priority.MEDIUM
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tasks",
        verbose_name="Ijrochi",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_tasks",
        verbose_name="Muallif",
    )
    due_date = models.DateField("Muddat", null=True, blank=True)
    attachment = models.FileField(
        "Fayl",
        upload_to="tasks/",
        storage=private_storage,
        blank=True,
        validators=[
            FileExtensionValidator(["pdf", "docx", "xlsx", "png", "jpg", "txt", "zip"]),
            validate_file_size,
        ],
    )
    created_at = models.DateTimeField("Yaratilgan", auto_now_add=True)

    objects = TaskQuerySet.as_manager()

    class Meta:
        verbose_name = "Vazifa"
        verbose_name_plural = "Vazifalar"
        # Muhim vazifalar yuqorida, keyin muddati yaqinlari
        ordering = ["-priority", "due_date", "id"]

    def __str__(self):
        return self.title


class Comment(models.Model):
    task = models.ForeignKey(
        Task, on_delete=models.CASCADE, related_name="comments", verbose_name="Vazifa"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="task_comments",
        verbose_name="Muallif",
    )
    text = models.TextField("Matn")
    created_at = models.DateTimeField("Yozilgan", auto_now_add=True)

    class Meta:
        verbose_name = "Izoh"
        verbose_name_plural = "Izohlar"
        ordering = ["created_at", "id"]

    def __str__(self):
        return self.text[:40]
