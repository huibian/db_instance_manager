from rest_framework.routers import DefaultRouter

from apps.cmdb.views import (
    ClusterViewSet,
    DailyInstanceStatViewSet,
    DatabaseInstanceViewSet,
    DepartmentViewSet,
    PasswordRotationLogViewSet,
)

router = DefaultRouter()

router.register("departments", DepartmentViewSet, basename="department")

router.register("clusters", ClusterViewSet, basename="cluster")


router.register("instances", DatabaseInstanceViewSet, basename="instance")
router.register("daily-stats", DailyInstanceStatViewSet, basename="daily-stat")
router.register("rotation-logs", PasswordRotationLogViewSet, basename="rotation-log")


urlpatterns = router.urls
