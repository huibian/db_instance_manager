import logging
from contextlib import contextmanager
from datetime import date
from functools import lru_cache
from typing import TypedDict, cast

import redis
from celery import shared_task
from django.conf import settings
from redis.exceptions import RedisError

from apps.cmdb.models import DatabaseInstance, PasswordRotationLog
from apps.cmdb.services.password import rotate_instance_password
from apps.cmdb.services.stats import collect_daily_instance_stats

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_redis_client() -> redis.Redis:
    return redis.Redis.from_url(
        settings.CELERY_BROKER_URL, socket_connect_timeout=2, socket_timeout=2
    )


@contextmanager
def redis_task_lock(lock_name: str, timeout: int = 300):
    """
    Params:
    :fail_open: Redis不可用时策略

    """
    client = get_redis_client()
    lock = client.lock(name=lock_name, timeout=timeout, blocking=False)
    acquired = bool(lock.acquire(blocking=False))  # raise RedisError

    if not acquired:
        yield False
        return
    try:
        yield True
    finally:
        try:
            lock.release()
        except RedisError as exc:
            logging.warning("释放锁失败 lock %s: %s", lock_name, exc)


class RotatePasswordsSummary(TypedDict):
    total: int
    success: int
    failed: int
    skipped: bool


@shared_task(
    name="apps.cmdb.tasks.rotate_all_instance_passwords",
    autoretry_for=(RedisError,),
    retry_backoff=True,
    max_retries=3,
)
def rotate_all_instance_passwords() -> RotatePasswordsSummary:
    """周期任务：每个12小时随机轮换所有数据库实例密码"""

    with redis_task_lock("lock:cmdb:rotate_all_instance_passwords", timeout=600) as acquired:
        if not acquired:
            logging.info("密码轮换任务已经在执行中...")
            return RotatePasswordsSummary(total=0, success=0, failed=0, skipped=True)
        total = 0
        success = 0
        failed = 0

        for instance in DatabaseInstance.objects.all().iterator(chunk_size=100):
            total += 1
            try:
                rotate_instance_password(instance)
                success += 1
            except Exception as exc:
                failed += 1
                logging.exception("密码轮换失败 ID=%s", instance.id)
                PasswordRotationLog.objects.create(
                    instance=instance,
                    password_encrypted="",
                    status=PasswordRotationLog.RotationStatus.FAILED,
                    error_message=str(exc),
                )
        summary: RotatePasswordsSummary = RotatePasswordsSummary(
            total=total, success=success, failed=failed, skipped=False
        )
        logging.info("完成密码轮换任务：%s", summary)
        return summary


class CollectDailyInstanceStatSummary(TypedDict):
    stat_date: str
    groups: int
    total_instances: int
    skipped: bool


@shared_task(
    name="apps.cmdb.tasks.collect_daily_instance_stats_task",
    autoretry_for=(RedisError,),
    retry_backoff=True,
    max_retries=3,
)
def collect_daily_instance_stats_task(
    stat_date_str: str | None = None,
) -> CollectDailyInstanceStatSummary:
    """周期任务：每天 00:00 按部门和集群纬度统计实例数量"""

    with redis_task_lock("lock:cmdb:collect_daily_instance_stats", timeout=300) as acquired:
        if not acquired:
            logger.info("每天按部门和集群统计实例任务已经运行总...")
            return {"stat_date": "", "groups": 0, "total_instances": 0, "skipped": True}
        target_date = date.fromisoformat(stat_date_str) if stat_date_str else None
        summary = collect_daily_instance_stats(stat_date=target_date) | {"skipped": False}
        logger.info("完成每日按部门和集群纬度统计实例任务：%s", summary)
        return cast(CollectDailyInstanceStatSummary, summary)
