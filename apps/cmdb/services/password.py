import secrets
import string

from django.db import transaction
from django.utils import timezone

from apps.cmdb.models import DatabaseInstance, PasswordRotationLog
from apps.cmdb.services.crypto import encrypt_text

SPECIAL_CHARS = "!@#$%^&*-_=+"
ALL_CHARS = string.ascii_uppercase + string.ascii_lowercase + string.digits + SPECIAL_CHARS


def generate_strong_password(length: int = 20) -> str:
    """随机强密码至少1个大写、一个小写、1个数字、1个特殊字符"""
    if length < 12:
        raise ValueError("密码长度至少12位")
    # 保证至少包含大小写数字特殊符号
    required = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice(SPECIAL_CHARS),
    ]
    remaining = [secrets.choice(ALL_CHARS) for _ in range(length - len(required))]
    chars = required + remaining
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def rotate_instance_password(instance: DatabaseInstance) -> PasswordRotationLog:
    """为单个数据库实例生成新密码，并写入轮换审计记录"""

    new_plain_password = generate_strong_password()
    encrypted_password = encrypt_text(new_plain_password)

    now = timezone.now()

    with transaction.atomic():
        instance.password_encrypted = encrypted_password
        instance.password_updated_at = now
        instance.save(update_fields=["password_encrypted", "password_updated_at", "updated_at"])

        rotation_log = PasswordRotationLog.objects.create(
            instance=instance,
            password_encrypted=encrypted_password,
            status=PasswordRotationLog.RotationStatus.SUCCESS,
        )
    return rotation_log
