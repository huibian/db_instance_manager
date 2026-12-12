# Create your models here.
from django.core.validators import MaxLengthValidator, MinValueValidator
from django.db import models


class TimeStampeModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        abstract = True


class Department(TimeStampeModel):
    """部门模型：实例、集群归属"""

    name = models.CharField(max_length=100, unique=True, verbose_name="部门名称")
    code = models.CharField(max_length=50, unique=True, verbose_name="部门编码")
    owner = models.CharField(max_length=64, blank=True, default="", verbose_name="负责人")
    description = models.TextField(blank=True, default="", verbose_name="描述")

    class Meta:
        db_table = "cmdb_department"
        verbose_name = "部门"
        verbose_name_plural = verbose_name
        ordering = ["id"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Cluster(TimeStampeModel):
    """集群模型，数据库实例集合"""

    class Enviroment(models.TextChoices):
        DEV = "dev", "开发环境"
        TEST = "test", "测试环境"
        PROD = "prod", "生产环境"

    name = models.CharField(max_length=100, unique=True, verbose_name="集群名")
    code = models.CharField(max_length=50, unique=True, verbose_name="集群编码")
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name="clusters", verbose_name="所属部门"
    )

    env = models.CharField(
        max_length=16, choices=Enviroment.choices, default=Enviroment.PROD, verbose_name="环境"
    )

    region = models.CharField(max_length=64, blank=True, default="", verbose_name="地址")
    description = models.TextField(blank=True, default="", verbose_name="描述")

    class Meta:
        db_table = "cmdb_cluster"
        verbose_name = "集群"
        verbose_name_plural = verbose_name
        ordering = ["id"]
        indexes = [models.Index(fields=["department", "env"], name="idx_cluster_dept_env")]

    def __str__(self):
        return f"{self.name}[{self.env}]"


class DatabaseInstance(TimeStampeModel):
    """数据库实例模型"""

    class DBType(models.TextChoices):
        MYSQL = "mysql", "MySQL"
        POSTGRESQL = "postgresql", "PostgreSQL"
        REDIS = "redis", "Redis"
        MONGODB = "mongodb", "MongoDB"

    class Status(models.TextChoices):
        RUNNING = "running", "运行中"
        STOPPED = "stopped", "已停止"
        MAINTENANCE = "maintenance", "维护中"

    name = models.CharField(max_length=128, verbose_name="实例名称")
    host = models.CharField(max_length=255, verbose_name="主机名称")
    port = models.PositiveIntegerField(
        default=3306, validators=[MinValueValidator(1), MaxLengthValidator(65535)]
    )
    db_type = models.CharField(
        max_length=32, choices=DBType.choices, default=DBType.MYSQL, verbose_name="数据库类型"
    )

    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.RUNNING, verbose_name="状态"
    )

    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name="instances", verbose_name="所属部门"
    )
    cluster = models.ForeignKey(
        Cluster, on_delete=models.PROTECT, related_name="instances", verbose_name="所属集群"
    )
    username = models.CharField(max_length=64, verbose_name="管理账号")
    password_encrypted = models.TextField(
        blank=True, default="", verbose_name="加密密码", help_text="Fernet对称加密密文"
    )
    password_updated_at = models.DateTimeField(
        null=True, blank=True, verbose_name="密码最后轮换时间"
    )

    class Meta:
        db_table = "cmdb_database_instance"
        verbose_name = "数据库实例"
        verbose_name_plural = verbose_name
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["host", "port"], name="uniq_instance_host_port")
        ]
        indexes = [
            # 覆盖每日 00:00 按部门 + 集群 纬度 GROUP BY 统计查询
            models.Index(fields=["department", "cluster"], name="idx_inst_dept_cluster"),
            models.Index(fields=["status"], name="idx_inst_status"),
        ]

    def __str__(self):
        return f"{self.name}({self.host}:{self.port})"


class PasswordRotationLog(models.Model):
    """密码轮换审计记录"""

    class RotationStatus(models.TextChoices):
        SUCCESS = "success", "成功"
        FAILED = "failed", "失败"

    instance = models.ForeignKey(
        DatabaseInstance,
        on_delete=models.CASCADE,
        related_name="rotation_logs",
        verbose_name="数据库实例",
    )

    password_encrypted = models.TextField(blank=True, default="", verbose_name="轮换后机加密密码")
    rotated_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="轮换时间")
    status = models.CharField(
        max_length=16,
        choices=RotationStatus.choices,
        default=RotationStatus.SUCCESS,
        verbose_name="执行状态",
    )

    error_message = models.TextField(blank=True, default="", verbose_name="错误信息")

    class Meta:
        db_table = "cmdb_password_rotation_log"
        verbose_name = "密码轮换记录"
        verbose_name_plural = verbose_name
        ordering = ["-rotated_at"]

    instance_id: int

    def __str__(self):
        return f"{self.instance_id}@{self.rotated_at}[{self.status}]"


class DailyInstanceStat(TimeStampeModel):
    """实例统计表

    :对象:部门和集群维度
    :时间:每天 00:00

    """

    stat_date = models.DateField(db_index=True, verbose_name="统计日期")
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name="daily_stats", verbose_name="部门"
    )

    cluster = models.ForeignKey(
        Cluster, on_delete=models.PROTECT, related_name="daily_stats", verbose_name="集群"
    )
    instance_count = models.PositiveIntegerField(default=0, verbose_name="实例数量")

    class Meta:
        db_table = "cmdb_daily_instance_stat"
        verbose_name = "每日实例统计"
        verbose_name_plural = verbose_name
        ordering = ["-stat_date", "department_id", "cluster_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["stat_date", "department", "cluster"],
                name="uniq_daily_stat_date_dept_cluster",
            )
        ]

    department_id: int
    cluster_id: int

    def __str__(self) -> str:
        return (
            f"{self.stat_date} | dept={self.department_id} "
            f"cluster={self.cluster_id} count={self.instance_count}"
        )
