"""题目 32：使用标准库 lru_cache 缓存函数。

缓存先学会直接复用标准库。本题只练 ``functools.lru_cache``，不实现 TTL、锁、缓存击穿或自定义 Cache 类。

【必须定义】
``@lru_cache(maxsize=2)`` 装饰的 ``square(number: int) -> int``：返回 number 的平方，并暴露
``cache_info`` 供测试查看命中次数。

【必须掌握】装饰器复用、``lru_cache``、缓存命中和函数返回值。

【验收】首次计算、重复命中、第三个不同参数导致淘汰、负数和 cache_info。至少 5 个断言。

如果业务没有明确的过期需求，不要为了练习再写一套缓存类；标准库已经覆盖本题目标。

【进阶扩展】新增 ``ttl_cache(maxsize, ttl, clock)`` 装饰器：基于 ``functools.lru_cache`` 思路实现过期、主动清理和命中统计；
缓存 key 必须区分位置/关键字参数，clock 可注入，禁止缓存异常结果。

测试前调用 ``cache_clear()``，并用 fake clock 验证过期、淘汰、关键字参数和异常不缓存。
"""

__all__: list[str] = []
