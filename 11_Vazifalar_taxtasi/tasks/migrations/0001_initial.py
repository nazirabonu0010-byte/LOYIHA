import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import config.storage
import config.validators


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Project",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=150, verbose_name="Nomi")),
                ("description", models.TextField(blank=True, verbose_name="Tavsif")),
                ("is_public", models.BooleanField(default=False, help_text="Ochiq loyihani hamma ko'radi, lekin o'zgartira olmaydi", verbose_name="Ochiq loyiha")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan")),
                ("owner", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="owned_projects", to=settings.AUTH_USER_MODEL, verbose_name="Egasi")),
                ("members", models.ManyToManyField(blank=True, related_name="projects", to=settings.AUTH_USER_MODEL, verbose_name="A'zolar")),
            ],
            options={"verbose_name": "Loyiha", "verbose_name_plural": "Loyihalar", "ordering": ["title", "id"]},
        ),
        migrations.CreateModel(
            name="Task",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200, verbose_name="Nomi")),
                ("description", models.TextField(blank=True, verbose_name="Tavsif")),
                ("status", models.CharField(choices=[("todo", "Bajarilishi kerak"), ("doing", "Jarayonda"), ("done", "Bajarildi")], default="todo", max_length=10, verbose_name="Holati")),
                ("priority", models.PositiveSmallIntegerField(choices=[(1, "Past"), (2, "O'rta"), (3, "Yuqori")], default=2, verbose_name="Muhimligi")),
                ("due_date", models.DateField(blank=True, null=True, verbose_name="Muddat")),
                ("attachment", models.FileField(blank=True, storage=config.storage.private_storage, upload_to="tasks/", validators=[django.core.validators.FileExtensionValidator(["pdf", "docx", "xlsx", "png", "jpg", "txt", "zip"]), config.validators.validate_file_size], verbose_name="Fayl")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan")),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="tasks", to="tasks.project", verbose_name="Loyiha")),
                ("assignee", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="tasks", to=settings.AUTH_USER_MODEL, verbose_name="Ijrochi")),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="created_tasks", to=settings.AUTH_USER_MODEL, verbose_name="Muallif")),
            ],
            options={"verbose_name": "Vazifa", "verbose_name_plural": "Vazifalar", "ordering": ["-priority", "due_date", "id"]},
        ),
        migrations.CreateModel(
            name="Comment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("text", models.TextField(verbose_name="Matn")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Yozilgan")),
                ("task", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="comments", to="tasks.task", verbose_name="Vazifa")),
                ("author", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="task_comments", to=settings.AUTH_USER_MODEL, verbose_name="Muallif")),
            ],
            options={"verbose_name": "Izoh", "verbose_name_plural": "Izohlar", "ordering": ["created_at", "id"]},
        ),
    ]
