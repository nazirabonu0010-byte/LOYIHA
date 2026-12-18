import django_filters as filters
from django.db.models import Q
from django.utils import timezone

from .models import Task


class TaskFilter(filters.FilterSet):
    assignee = filters.CharFilter(field_name="assignee__username", label="Ijrochi (username)")
    mine = filters.BooleanFilter(method="filter_mine", label="Menga biriktirilgan")
    overdue = filters.BooleanFilter(method="filter_overdue", label="Muddati o'tgan")

    class Meta:
        model = Task
        fields = ["project", "status", "priority"]

    def filter_mine(self, queryset, name, value):
        if not value:
            return queryset
        user = self.request.user
        return queryset.filter(assignee=user) if user.is_authenticated else queryset.none()

    def filter_overdue(self, queryset, name, value):
        late = Q(due_date__lt=timezone.localdate()) & ~Q(status=Task.Status.DONE)
        return queryset.filter(late) if value else queryset.exclude(late)
