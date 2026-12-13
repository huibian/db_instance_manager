import socket
import time
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class TCPProbeResult:
    host: str
    port: int
    reachable: bool
    latencey_ms: float | None
    error: str = ""

    def to_dict(self):
        return asdict(self)


def probe_tcp_port(
    host: str,
    port: int,
    timeout: float = 3.0,
):
    """探测目标主机和端口是否 TCP 可达"""

    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return TCPProbeResult(host=host, port=port, reachable=True, latencey_ms=latency_ms)
    except socket.timeout:
        return TCPProbeResult(
            host=host, port=port, reachable=False, latencey_ms=None, error=f"链接超时：{timeout}s"
        )
    except socket.gaierror as exc:
        return TCPProbeResult(
            host=host, port=port, reachable=False, latencey_ms=None, error=f"DNS 解释失败: {exc}"
        )
    except OSError as exc:
        return TCPProbeResult(
            host=host, port=port, reachable=False, latencey_ms=None, error=str(exc)
        )
