# Create your views here.
from django.db.models import ProtectedError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from apps.cmdb.models import (
    Cluster,
    DailyInstanceStat,
    DatabaseInstance,
    Department,
    PasswordRotationLog,
)
from apps.cmdb.serializers import (
    ClusterSerializer,
    DailyInstanceStatSerializer,
    DatabaseInstanceSerializer,
    DepartmentSerializer,
    PasswordRotationLogSerializer,
    TCPProbeInputSerializer,
)
from apps.cmdb.services.probe import probe_tcp_port


class ProtectedDestroyMixin:
    def destroy(self, request: Request, *args, **kwargs) -> Response:
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "改资源下仍有关联的下级资源（集群/实例）"},
                status=status.HTTP_409_CONFLICT,
            )


class DepartmentViewSet(ProtectedDestroyMixin, viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    search_fields = ["name", "code", "owner"]
    ordering_fields = ["id", "name", "created_at"]


class ClusterViewSet(ProtectedDestroyMixin, viewsets.ModelViewSet):
    queryset = Cluster.objects.select_related("department").all()
    serializer_class = ClusterSerializer
    filterset_fields = ["department", "env", "region"]
    search_fields = ["name", "code"]
    ordering_fields = ["id", "name", "created_at"]


class DatabaseInstanceViewSet(viewsets.ModelViewSet):
    queryset = DatabaseInstance.objects.select_related("department", "cluster").all()
    serializer_class = DatabaseInstanceSerializer
    filterset_fields = ["department", "cluster", "db_type", "status"]
    search_fields = ["name", "host", "username"]
    ordering_fields = ["id", "name", "port", "created_at"]

    @action(detail=True, methods=["post"], url_path="probe")
    def probe(self, request: Request, pk: str | None = None) -> Response:
        """主动探测数据库实例的 TCP 是否可达。"""

        instance = self.get_object()
        input_serializer = TCPProbeInputSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        timeout = input_serializer.validated_data["timeout"]
        result = probe_tcp_port(host=instance.host, port=instance.port, timeout=timeout)
        return Response(
            {"instance_id": instance.id, "instance_name": instance.name, **result.to_dict()},
            status=status.HTTP_200_OK,
        )


class DailyInstanceStatViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DailyInstanceStat.objects.select_related("department", "cluster").all()
    serializer_class = DailyInstanceStatSerializer
    filterset_fields = ["stat_date", "department", "cluster"]
    ordering_fields = ["stat_date", "instance_count"]


class PasswordRotationLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PasswordRotationLog.objects.select_related("instance").all()
    serializer_class = PasswordRotationLogSerializer
    filterset_fields = ["instance", "status"]
    ordering_fields = ["rotated_at"]
