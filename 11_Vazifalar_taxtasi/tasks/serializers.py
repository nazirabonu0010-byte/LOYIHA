from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers

from .models import Comment, Project, Task
from .permissions import is_member

User = get_user_model()


class ProjectSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.username", read_only=True)
    members = serializers.SlugRelatedField(slug_field="username", many=True, read_only=True)
    tasks_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Project
        fields = ["id", "title", "description", "is_public", "owner_name", "members", "tasks_count", "created_at"]


class MemberSerializer(serializers.Serializer):
    username = serializers.CharField(help_text="Foydalanuvchi nomi")

    def validate(self, attrs):
        try:
            attrs["user"] = User.objects.get(username=attrs["username"])
        except User.DoesNotExist:
            raise serializers.ValidationError({"username": "Bunday foydalanuvchi yo'q."})
        return attrs


class TaskSerializer(serializers.ModelSerializer):
    project_title = serializers.CharField(source="project.title", read_only=True)
    assignee = serializers.SlugRelatedField(
        slug_field="username", queryset=User.objects.all(), allow_null=True, required=False
    )
    created_by = serializers.CharField(source="created_by.username", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    priority_display = serializers.CharField(source="get_priority_display", read_only=True)
    has_attachment = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            "id", "project", "project_title", "title", "description", "status", "status_display",
            "priority", "priority_display", "assignee", "created_by", "due_date", "attachment",
            "has_attachment", "created_at",
        ]
        # Fayl yopiq: havolasi javobda chiqmaydi, faqat download orqali olinadi
        extra_kwargs = {"attachment": {"write_only": True}}

    def get_has_attachment(self, obj) -> bool:
        return bool(obj.attachment)

    def validate_project(self, project):
        if not is_member(self.context["request"].user, project):
            raise serializers.ValidationError("Siz bu loyiha a'zosi emassiz.")
        if self.instance and project != self.instance.project:
            raise serializers.ValidationError("Vazifani boshqa loyihaga ko'chirib bo'lmaydi.")
        return project

    def validate_due_date(self, value):
        unchanged = self.instance and value == self.instance.due_date
        if value and value < timezone.localdate() and not unchanged:
            raise serializers.ValidationError("Muddat o'tib ketgan sana bo'lmasin.")
        return value

    def validate(self, attrs):
        project = attrs.get("project") or self.instance.project
        assignee = attrs.get("assignee", getattr(self.instance, "assignee", None))
        if "assignee" in attrs and assignee and not is_member(assignee, project):
            raise serializers.ValidationError({"assignee": "Ijrochi loyiha a'zosi bo'lishi kerak."})
        finishing = attrs.get("status") == Task.Status.DONE and (
            self.instance is None or self.instance.status != Task.Status.DONE
        )
        user = self.context["request"].user
        if finishing and not user.is_staff and user.id not in (getattr(assignee, "id", None), project.owner_id):
            raise serializers.ValidationError({"status": "Vazifani faqat ijrochi yoki loyiha egasi yakunlaydi."})
        return attrs


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.username", read_only=True)

    class Meta:
        model = Comment
        fields = ["id", "author", "text", "created_at"]
