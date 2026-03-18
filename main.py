import asyncio
import os
from perplexity_module import search_perplexity
from notebooklm_module import operate_notebooklm
from config import TEMP_FILE_DIR

async def main(): 
    print("="*40) 
    print("🚀 专利自动挖掘与撰写助手 启动！") 
    print("="*40) 
    # --- 1. 用户输入 --- 
    topic = input("请输入你的专利主题或关键词: ") 
    filename = input("请输入项目命名 (用于保存文件，建议用英文或拼音): ") 
    if not topic or not filename: 
        print("错误：主题或命名不能为空。")
        return

    # --- 2. Perplexity 搜索 ---
    print("\n[第一阶段] 正在 Perplexity 抓取参考内容...")
    md_file_path = await search_perplexity(topic, filename)
    if not md_file_path:
        print("Perplexity 搜索失败，程序退出。")
        return

    # --- 3. NotebookLM 总结与创新点生成 ---
    print("\n[第二阶段] 正在 NotebookLM 分析来源并生成创新点...")
    summary_text, summary_path = await operate_notebooklm(md_file_path, filename)
    if not summary_text:
        print("NotebookLM 总结失败，程序退出。")
        return

    print(f"\n✅ NotebookLM 输出的文件已保存为: {summary_path}")
    print("后续流程已停止，请在该文件中查看并手动继续。\n")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n程序已被手动终止。")
    except Exception as e:
        print(f"\n程序发生错误: {str(e)}")
