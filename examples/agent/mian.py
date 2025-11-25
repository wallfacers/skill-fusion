import asyncio

from src import ReActAgent


async def main() -> None:
    agent = ReActAgent(model="qwen3-max")
    user_input = """创建一个包含以下内容的月度预算 Excel 表格：
收入：
薪资：$5,000
自由职业：$1,200
投资：$300

支出：
房租：$1,500
水电费：$200
杂货：$600
交通：$300
娱乐：$400
储蓄：$1,000

请包含：
1.计算总收入和总支出的公式
2.净储蓄公式（收入 - 支出）
3.正确的货币格式
4.一个展示收入与支出对比的简单柱状图
5.使用专业的标题格式
    """
    content = agent.run(user_input)
    print(content)

asyncio.run(main())