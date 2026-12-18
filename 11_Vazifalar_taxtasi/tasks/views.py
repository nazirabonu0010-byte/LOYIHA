from django.db.models import Count
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from config.files import send_file

from .filters import TaskFilter
from .models import Project, Task
from .permissions import ProjectPermission, TaskPermission, is_member
from .serializers import CommentSerializer, MemberSerializer, ProjectSerializer, TaskSerializer


class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.select_related("owner").prefetch_related("members")
    serializer_class = ProjectSerializer
    permission_classes = [ProjectPermission]
    filterset_fields = ["is_public"]
    search_fields = ["title", "description"]
    ordering_fields = ["title", "created_at", "tasks_count"]

    def get_queryset(self):
        # Count ishlatilganda Meta.ordering hisobga olinmaydi, tartibni ochiq yozamiz
        return (
            super().get_queryset()
            .visible_to(self.request.user)
            .annotate(tasks_count=Count("tasks"))
            .order_by("title", "id")
        )

    def fresh(self, project):
        """Javobda a'zolar va vazifalar soni yangilangan holda chiqishi uchun."""
        return self.get_serializer(self.get_queryset().get(pk=project.pk)).data

    def perform_create(self, serializer):
        project = serializer.save(owner=self.request.user)
        project.members.add(self.request.user)
        serializer.instance = self.get_queryset().get(pk=project.pk)

    def member_from_request(self):
        data = MemberSerializer(data=self.request.data)
        data.is_valid(raise_exception=True)
        return data.validated_data["user"]

    @extend_schema(summary="Loyihaga a'zo qo'shish", request=MemberSerializer, responses=ProjectSerializer)
    @action(detail=True, methods=["post"], url_path="add-member")
    def add_member(self, request, pk=None):
        project = self.get_object()
        project.members.add(self.member_from_request())
        return Response(self.fresh(project))

    @extend_schema(summary="Loyihadan a'zoni chiqarish", request=MemberSerializer, responses=ProjectSerializer)
    @action(detail=True, methods=["post"], url_path="remove-member")
    def remove_member(self, request, pk=None):
        project = self.get_object()
        user = self.member_from_request()
        if user.pk == project.owner_id:
            raise ValidationError({"username": "Loyiha egasini chiqarib bo'lmaydi."})
        project.members.remove(user)
        project.tasks.filter(assignee=user).update(assignee=None)
        return Response(self.fresh(project))


class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.select_related("project", "assignee", "created_by")
    serializer_class = TaskSerializer
    permission_classes = [TaskPermission]
    filterset_class = TaskFilter
    search_fields = ["title", "description"]
    ordering_fields = ["due_date", "priority", "created_at"]

    def get_queryset(self):
        return super().get_queryset().visible_to(self.request.user)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @extend_schema(summary="Biriktirilgan faylni yuklab olish", responses={200: OpenApiTypes.BINARY})
    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        task = self.get_object()
        if not is_member(request.user, task.project):
            raise PermissionDenied("Faylni faqat loyiha a'zolari yuklab oladi.")
        return send_file(task.attachment)

    @extend_schema(methods=["GET"], summary="Vazifa izohlari", responses=CommentSerializer(many=True))
    @extend_schema(methods=["POST"], summary="Izoh yozish", request=CommentSerializer, responses={201: CommentSerializer})
    @action(detail=True, methods=["get", "post"])
    def comments(self, request, pk=None):
        task = self.get_object()
        if request.method == "POST":
            serializer = CommentSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(task=task, author=request.user)
            return Response(serializer.data, status=201)
        return Response(CommentSerializer(task.comments.select_related("author"), many=True).data)
