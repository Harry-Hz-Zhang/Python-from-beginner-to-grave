"""AgentScope 1.0 内置沙箱执行工具 (execute_python_code) Demo

知识点：
1. AgentScope 官方内置的 execute_python_code 安全调用机制
2. 独立临时文件运行并捕获 returncode, stdout, stderr
3. 代码语法错误与异常崩溃的隔离捕获，不污染宿主程序
"""

import asyncio

from agentscope.tool import execute_python_code


async def demo_builtin_python_executor() -> None:
    print("=== 演示 2：内置 execute_python_code 沙箱执行器 ===")

    # 1. 执行一段正常的算法代码（必须 print 输出以便捕获）
    good_code = """
def fibonacci(n):
    a, b = 0, 1
    result = []
    for _ in range(n):
        result.append(a)
        a, b = b, a + b
    return result

print("斐波那契数列前10项:", fibonacci(10))
"""
    print(">>> 场景 A：执行合法计算代码...")
    res_good = await execute_python_code(code=good_code, timeout=10)
    print("执行返回结果：")
    for block in res_good.content:
        print(block["text"])

    # 2. 执行一段存在运行时异常的代码（如除以零）
    bad_code = """
x = 100
y = 0
print("准备计算...")
print(x / y)
"""
    print("\n>>> 场景 B：执行包含 ZeroDivisionError 崩溃的代码...")
    res_bad = await execute_python_code(code=bad_code, timeout=10)
    print("隔离捕获返回结果：")
    for block in res_bad.content:
        print(block["text"])

    print("\n>>> 总结：execute_python_code 在独立临时子进程中执行代码，")
    print(">>> 即便模型生成的代码崩溃，主程序也能安全获取异常堆栈并反哺给 Agent 进行自我修正！")


if __name__ == "__main__":
    asyncio.run(demo_builtin_python_executor())
