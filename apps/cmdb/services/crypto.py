import base64
import hashlib
import logging

from cryptography.fernet import Fernet
from django.conf import settings

logger = logging.getLogger(__name__)


def _get_fernet() -> Fernet:
    """
    生产环境应通过环境变量 CREDENTIAL_ENCRYPTION_KEY 提供标准 32 字节 urlsafe base64 密钥；
    若本地开发未配置，则基于 SECRET_KEY 派生一个确定性密钥,保证开箱即用。
    """

    raw_key = getattr(settings, "CREDENTIAL_ENCRYPTION_KEY", "").strip()
    if raw_key:
        return Fernet(raw_key.encode("utf-8"))

    logging.warning("CREDENTIAL_ENCRYPTION_KEY is not set; Do NOT use this fallback in production.")

    digest = hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest()

    derived_key = base64.urlsafe_b64encode(digest)
    return Fernet(derived_key)


def encrypt_text(plain_text: str) -> str:
    if not plain_text:
        return ""
    return _get_fernet().encrypt(plain_text.encode("utf-8")).decode("utf-8")


def decrypt_text(cipher_text: str):
    if not cipher_text:
        return ""
    return _get_fernet().decrypt(cipher_text.encode("utf-8")).decode("utf-8")
