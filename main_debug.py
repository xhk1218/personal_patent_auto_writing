import asyncio
import os
from perplexity_module import search_perplexity
from notebooklm_module import operate_notebooklm
from config import TEMP_FILE_DIR

async def main():
    print("="*40)
    print("🚀 专利自动挖掘与撰写助手 (调试模式) 🚀")
    print("="*40)
    
    # --- 1. 用户输入 (调试模式) ---
    # 在调试模式下，我们不需要重新输入主题，只需要项目命名来找到对应的文件
    filename = input("请输入要调试的项目命名 (必须与 temp_file 中的文件名对应): ")
    
    if not filename:
        print("错误：项目命名不能为空。")
        return

    # --- 2. Perplexity 搜索 (已跳过) ---
    print("\n[调试模式] 跳过 Perplexity 搜索阶段。")
    
    # 直接根据项目命名构造 .md 文件路径
    md_file_path = os.path.join(TEMP_FILE_DIR, f"{filename}.md")
    
    # 检查文件是否存在
    if not os.path.exists(md_file_path):
        print(f"错误：在 temp_file 文件夹中找不到对应的文件: {md_file_path}")
        print("请确保项目命名正确，或先运行一次完整的 main.py 来生成该文件。")
        return
        
    print(f"✅ 成功加载已存在的链接文件: {md_file_path}")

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
