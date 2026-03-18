import os

# 基础路径配置
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMP_FILE_DIR = os.path.join(BASE_DIR, "temp_file")
TEMPLATE_DIR = os.path.join(BASE_DIR, "专利模板")
RESULT_DIR = os.path.join(BASE_DIR, "专利结果")

# 浏览器配置 (用于 Playwright)
BROWSER_USER_DATA_DIR = os.path.join(BASE_DIR, "browser_context")
CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# 专利模板文件名
DEFAULT_TEMPLATE_NAME = "专利模板.docx"

# 默认超时时间 (ms)
DEFAULT_TIMEOUT = 30000

# 确保文件夹存在
for directory in [TEMP_FILE_DIR, TEMPLATE_DIR, RESULT_DIR, BROWSER_USER_DATA_DIR]:
    if not os.path.exists(directory):
        os.makedirs(directory)
