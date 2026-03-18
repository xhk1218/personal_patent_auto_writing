**概述**
- **说明**: 本项目是一个用于自动抓取参考网页并借助 NotebookLM 生成专利创新点的辅助工具。核心流程由 `main.py` 驱动：先用 Perplexity 抓取参考链接，保存到 `temp_file`，再用 NotebookLM 汇总并生成新想法，结果保存回 `temp_file` 或 `专利结果`。

**项目结构**
- **`config.py`**: 全局配置与路径（临时文件、模板、结果、浏览器用户数据目录等）。
- **`main.py`**: 主流程脚本，交互式输入主题和项目名后执行完整流程（Perplexity -> NotebookLM）。
- **`main_debug.py`**: 调试模式入口，跳过 Perplexity，直接使用 `temp_file` 中已存在的链接文件进行 NotebookLM 步骤。
- **`perplexity_module.py`**: 使用 Playwright 自动化访问 Perplexity，提交查询并提取网页中的外部链接，去重后保存为 Markdown（`temp_file/<项目名>.md`）。
- **`notebooklm_module.py`**: 使用 Playwright 自动化访问 NotebookLM，批量粘贴链接作为来源，发送定制指令生成总结与新创新点，并将结果保存为 `temp_file/<项目名>_new_idea.md`。
- **`temp_file/`**: 临时持久化结果目录（用户生成或程序生成的 `.md` 文件）。
- **`专利模板/`**: 放置专利相关模板和提示文件（例如 `专利_prompt.md`）。
- **`专利结果/`**: 用户期望的最终结果存放目录（当前可忽略）。

**主要模块说明**
- **`perplexity_module.search_perplexity(topic, filename)`**: 异步函数，启动持久化 Chromium，会等待人工完成可能的登录/验证码流程，尝试定位搜索框、提交查询、提取回答文本中的链接并从 `<a>` 标签补充，合并历史链接后保存为 `.md` 文件。
- **`notebooklm_module.operate_notebooklm(md_file_path, filename)`**: 异步函数，打开 NotebookLM，尝试创建新 Notebook、通过 UI 的“Add sources -> Websites”粘贴前 24 条链接，等待处理后发送多句 Prompt，监控输出稳定性并复制到剪贴板，最终保存为 `*_new_idea.md`。

**配置说明**
- **浏览器路径**: `config.py` 中的 `CHROME_PATH` 默认指向 macOS 下的 Chrome，可根据本机路径调整。
- **用户数据目录**: `BROWSER_USER_DATA_DIR` 指向 `browser_context/`，用于持久化登录状态（注意该目录包含浏览器个人数据，大小可能较大）。
- **超时与等待**: 各模块里使用了固定等待（例如 60s/180s 等），在网络或页面响应慢时可能需要手动等待或增加超时。

**依赖**
- 请参考 `requirements.txt`，主要依赖包含 `playwright`、`python-docx`、`beautifulsoup4`、`requests`、`pyperclip` 等。安装建议：

    pip install -r requirements.txt
    playwright install

**运行方式**
- 完整流程（交互式）: 运行 `python main.py`，按提示输入专利主题和项目命名。
- 调试流程（跳过抓取）: 运行 `python main_debug.py`，输入已存在的 `temp_file/<项目名>.md` 的项目名以继续 NotebookLM 步骤。

**注意事项**
- `browser_context/` 保存了浏览器会话信息，若需要重新登陆或清理状态可删除或备份该目录。
- Playwright 操作涉及真实浏览器交互，界面元素可能随服务端改动导致定位失败，遇到失败时脚本会尝试若干备选方法并提示手动介入。

