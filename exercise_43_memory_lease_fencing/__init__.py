"""题目 43：单机内存租约与 fencing token。

主线是一个资源的“获得—续期—释放”状态机，再用递增 token 拒绝旧 worker 写入。
不要求 Redis、网络分区或真正的跨进程锁；通过注入 ``now`` 做确定性测试。

【必须定义】请新建 ``solution.py`` 和 ``test_solution.py``，实现 ``Lease`` 冻结数据类、
``LeaseStore.acquire/renew/release/get`` 和 ``FencedWriter.write/read``。

要求：空白资源/owner 或非正 TTL 抛 ``ValueError``；未过期租约不能抢占，
``expires_at == now`` 视为已过期；每次重新 acquire 得到更大的 token；renew 只接受
当前 owner/token 且未过期的快照；release 不能删除新 owner 的租约。FencedWriter 记录
每个资源见过的最大 token，较小 token 抛 ``StaleFencingTokenError``，相同或更大 token
才覆盖值。所有检查和更新放在 ``threading.Lock`` 临界区。

【必须掌握】``Lock``、冻结数据类、单调时钟语义、compare-and-set 思维和异常继承。
【验收】至少测试过期边界、续期、释放、旧 token、重复 token 和两个线程同时 acquire。
"""

__all__: list[str] = []

# 进阶验收：增加续租竞争、token 持久化快照、时钟回拨保护和写入审计事件。
