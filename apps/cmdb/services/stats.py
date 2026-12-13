from datetime import date

from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from apps.cmdb.models import DailyInstanceStat, DatabaseInstance


def collect_daily_instance_stats(stat_date: date | None = None):
    """按部门和集群纬度统计数据库实例数量"""

    target_date = stat_date or timezone.localdate()

    aggregated = list(
        DatabaseInstance.objects.values("department_id", "cluster_id")
        .annotate(instance_count=Count("id"))
        .order_by("department_id", "cluster_id")
    )

    active_pairs: set[tuple[int, int]] = set()
    total_instances = 0

    with transaction.atomic():
        for row in aggregated:
            dept_id = row["department_id"]
            cluster_id = row["cluster_id"]
            count = row["instance_count"]
            active_pairs.add((dept_id, cluster_id))
            total_instances += count

            DailyInstanceStat.objects.update_or_create(
                stat_date=target_date,
                department_id=dept_id,
                cluster_id=cluster_id,
                defaults={"instance_count": count},
            )

        # 删除过期的旧数据
        state_qs = DailyInstanceStat.objects.filter(stat_date=target_date)
        for existing in state_qs:
            if (existing.department_id, existing.cluster_id) not in active_pairs:
                existing.delete()

    return {
        "stat_date": target_date.isoformat(),
        "groups": len(active_pairs),
        "total_instances": total_instances,
    }
