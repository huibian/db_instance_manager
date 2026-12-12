# Register your models here.
from django.contrib import admin

from apps.cmdb.models import (
    Cluster,
    DailyInstanceStat,
    DatabaseInstance,
    Department,
    PasswordRotationLog,
)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "code", "owner", "created_at")
    search_fields = ("name", "code", "owner")


@admin.register(Cluster)
class ClusterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "code", "department", "env", "region", "created_at")
    list_filter = ("env", "department")
    search_fields = ("name", "code")
    list_select_related = ("department",)


@admin.register(DatabaseInstance)
class DatabaseInstanceAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "host",
        "port",
        "db_type",
        "status",
        "department",
        "cluster",
        "username",
        "password_updated_at",
    )

    list_filter = ("db_type", "status", "department", "cluster")
    search_fields = ("name", "host", "username")
    list_select_related = ("department", "cluster")
    readonly_fields = ("password_encrypted", "password_updated_at", "created_at", "updated_at")


@admin.register(PasswordRotationLog)
class PasswordRotationLogAdmin(admin.ModelAdmin):
    list_display = ("id", "instance", "status", "rotated_at")
    list_filter = ("status",)
    list_select_related = ("instance",)
    readonly_fields = ("instance", "password_encrypted", "rotated_at", "status", "error_message")


@admin.register(DailyInstanceStat)
class DailyInstanceStatAdmin(admin.ModelAdmin):
    list_display = ("id", "stat_date", "department", "cluster", "instance_count", "updated_at")
    list_filter = ("stat_date", "department", "cluster")
    list_select_related = ("department", "cluster")
