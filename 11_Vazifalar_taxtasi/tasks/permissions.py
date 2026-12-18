from rest_framework.permissions import SAFE_METHODS, BasePermission


def is_lead(user):
    return bool(user and user.is_authenticated and (user.is_staff or user.role == "lead"))


def is_member(user, project):
    return bool(user and user.is_authenticated and project.members.filter(pk=user.pk).exists())


class ProjectPermission(BasePermission):
    """Loyihani rahbar ochadi, faqat egasi o'zgartiradi."""

    message = "Bu amal faqat loyiha egasi uchun."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        if view.action == "create":
            return is_lead(request.user)
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_staff or obj.owner_id == request.user.id


class TaskPermission(BasePermission):
    """Vazifani loyiha a'zolari o'zgartiradi, muallif yoki loyiha egasi o'chiradi."""

    message = "Bu amal faqat loyiha a'zolari uchun."

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        if user.is_staff:
            return True
        if request.method == "DELETE":
            return user.id in (obj.created_by_id, obj.project.owner_id)
        return is_member(user, obj.project)
