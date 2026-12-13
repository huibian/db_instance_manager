from django.utils import timezone
from rest_framework import serializers

from apps.cmdb.models import (
    Cluster,
    DailyInstanceStat,
    DatabaseInstance,
    Department,
    PasswordRotationLog,
)
from apps.cmdb.services.crypto import encrypt_text


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name", "code", "owner", "description", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class ClusterSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Cluster
        fields = [
            "id",
            "name",
            "code",
            "department",
            "department_name",
            "env",
            "region",
            "description",
            "created_at",
            "updated_at",
        ]

        read_only_fields = ["id", "department_name", "created_at", "updated_at"]


class DatabaseInstanceSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    cluster_name = serializers.CharField(source="cluster.name", read_only=True)

    password = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=False,
        style={"input_type": "password"},
        help_text="实例初始化密码（入口自动加密，响应中回显",
    )
    has_password = serializers.SerializerMethodField()

    class Meta:
        model = DatabaseInstance
        fields = [
            "id",
            "name",
            "host",
            "port",
            "db_type",
            "status",
            "department",
            "department_name",
            "cluster",
            "cluster_name",
            "username",
            "password",
            "has_password",
            "password_updated_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "department_name",
            "cluster_name",
            "has_password",
            "password_updated_at",
            "created_at",
            "updated_at",
        ]

    def get_has_password(self, obj: DatabaseInstance) -> bool:
        return bool(obj.password_encrypted)

    def validate(self, attrs: dict) -> dict:
        department = attrs.get("department") or (
            self.instance.department if self.instance else None
        )
        cluster = attrs.get("cluster") or (self.instance.cluster if self.instance else None)

        if department and cluster and cluster.department_id != department.id:
            raise serializers.ValidationError({"cluster": "所选集群不属于该部门"})

        if self.instance is None and not attrs.get("password"):
            raise serializers.ValidationError({"password": "创建实例时必须提供初始密码。"})

        return attrs

    def create(self, validated_data: dict) -> DatabaseInstance:
        raw_password = validated_data.pop("password")
        validated_data["password_encrypted"] = encrypt_text(raw_password)
        validated_data["password_updated_at"] = timezone.now()
        return super().create(validated_data)

    def update(self, instance: DatabaseInstance, validated_data: dict) -> DatabaseInstance:
        raw_password = validated_data.pop("password", None)
        if raw_password is not None:
            validated_data["password_encrypted"] = encrypt_text(raw_password)
            validated_data["password_updated_at"] = timezone.now()
        return super().update(instance, validated_data)


class DailyInstanceStatSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    cluster_name = serializers.CharField(source="cluster.name", read_only=True)

    class Meta:
        model = DailyInstanceStat
        fields = [
            "id",
            "stat_date",
            "department",
            "department_name",
            "cluster",
            "cluster_name",
            "instance_count",
            "updated_at",
        ]


class PasswordRotationLogSerializer(serializers.ModelSerializer):
    instance_name = serializers.CharField(source="instance.name", read_only=True)

    class Meta:
        model = PasswordRotationLog
        fields = [
            "id",
            "instance",
            "instance_name",
            "status",
            "error_message",
            "rotated_at",
        ]


class TCPProbeInputSerializer(serializers.Serializer):
    """TCP 探测参数校验：限制 timeout 上下限，防止慢请求占满 Worker。"""

    timeout = serializers.FloatField(default=3.0, min_value=0.5, max_value=10.0)
