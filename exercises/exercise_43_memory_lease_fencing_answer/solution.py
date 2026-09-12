"""题目 43 参考答案：租约状态机和 fencing token。"""

from __future__ import annotations

import copy
import threading
from dataclasses import dataclass


class LeaseError(RuntimeError):
    """租约或写入错误。"""


class StaleFencingTokenError(LeaseError):
    """写入使用了旧 token。"""


@dataclass(frozen=True, slots=True)
class Lease:
    resource: str
    owner: str
    token: int
    expires_at: float


class LeaseStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._leases: dict[str, Lease] = {}
        self._tokens: dict[str, int] = {}

    @staticmethod
    def _check(resource: str, owner: str, ttl: float) -> None:
        if not resource.strip() or not owner.strip() or ttl <= 0:
            raise ValueError("resource, owner and positive ttl are required")

    def acquire(self, resource: str, owner: str, ttl: float, now: float) -> Lease | None:
        self._check(resource, owner, ttl)
        with self._lock:
            current = self._leases.get(resource)
            if current and current.expires_at > now:
                return None
            token = self._tokens.get(resource, 0) + 1
            self._tokens[resource] = token
            lease = Lease(resource, owner, token, now + ttl)
            self._leases[resource] = lease
            return lease

    def renew(self, lease: Lease, ttl: float, now: float) -> Lease | None:
        if ttl <= 0:
            return None
        with self._lock:
            if self._leases.get(lease.resource) != lease or lease.expires_at <= now:
                return None
            renewed = Lease(lease.resource, lease.owner, lease.token, now + ttl)
            self._leases[lease.resource] = renewed
            return renewed

    def release(self, lease: Lease) -> bool:
        with self._lock:
            if self._leases.get(lease.resource) != lease:
                return False
            del self._leases[lease.resource]
            return True

    def get(self, resource: str, now: float) -> Lease | None:
        with self._lock:
            lease = self._leases.get(resource)
            return lease if lease and lease.expires_at > now else None


class FencedWriter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._tokens: dict[str, int] = {}
        self._values: dict[str, object] = {}

    def write(self, resource: str, token: int, value: object) -> None:
        with self._lock:
            if token < self._tokens.get(resource, 0):
                raise StaleFencingTokenError("stale fencing token")
            self._tokens[resource] = token
            self._values[resource] = copy.deepcopy(value)

    def read(self, resource: str) -> object | None:
        with self._lock:
            return copy.deepcopy(self._values.get(resource))

    def token(self, resource: str) -> int:
        """返回资源见过的最大 fencing token。"""

        with self._lock:
            return self._tokens.get(resource, 0)


if __name__ == "__main__":
    store = LeaseStore()
    lease = store.acquire("s", "w", 1, 0)
    assert lease
    writer = FencedWriter()
    writer.write("s", lease.token, {"ok": True})
    assert writer.read("s") == {"ok": True}
