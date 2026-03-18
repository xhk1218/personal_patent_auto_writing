import asyncio
from playwright.async_api import async_playwright
import os
from config import BROWSER_USER_DATA_DIR, TEMP_FILE_DIR, CHROME_PATH

async def search_perplexity(topic, filename):
    """
    使用 Playwright 在 Perplexity 上搜索并保存链接
    """
    async with async_playwright() as p:
        # 使用持久化上下文，这样可以保存登录状态
        context = await p.chromium.launch_persistent_context(
            user_data_dir=BROWSER_USER_DATA_DIR,
            executable_path=CHROME_PATH,
            headless=False, 
            slow_mo=500,
            # 隐藏自动化控制特征，使其更像真正的 Chrome
            args=["--disable-blink-features=AutomationControlled"],
            ignore_default_args=["--enable-automation"]
        )
        
        page = await context.new_page()
        
        print(f"正在前往 Perplexity 搜索: {topic}")
        # 将 wait_until 从 "networkidle" 改为 "domcontentloaded"，因为 networkidle 容易超时
        try:
            await page.goto("https://www.perplexity.ai/", wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            print(f"页面加载过程中出现非致命错误: {e}，将尝试继续操作...")
        
        # --- 新增：针对人工认证的等待逻辑 ---
        print("💡 提示：如果页面出现验证码或需要登录认证，请在浏览器窗口中手动完成操作。")
        print("程序将预留 120 秒供你处理认证...")
        
        # 循环检查搜索框是否出现，最多等待 120 秒
        auth_timeout = 120 
        for i in range(auth_timeout):
            try:
                # 检查常见的搜索框标识
                # 使用 page.is_visible 比 evaluate 更稳健，因为它会自动处理上下文销毁的情况
                is_search_visible = False
                for s in ['textarea[placeholder*="Ask"]', 'textarea[placeholder*="Anything"]', '[role="textbox"]']:
                    if await page.is_visible(s):
                        is_search_visible = True
                        break
                
                if is_search_visible:
                    print("✅ 已检测到搜索框，继续执行自动化流程。")
                    break
            except Exception:
                # 忽略由于页面正在跳转（Navigation）导致的上下文销毁错误
                pass
            
            if i % 5 == 0 and i > 0:
                print(f"仍在等待人工认证或页面加载... (已等待 {i} 秒)")
            
            await asyncio.sleep(1)
        else:
            print("⚠️ 未能在预定时间内检测到搜索框，将尝试强制执行，或请检查浏览器状态。")
        # -----------------------------------
        
        # 尝试多种可能的搜索框选择器
        search_selectors = [
            'textarea[placeholder*="Ask"]',
            'textarea[placeholder*="Anything"]',
            'textarea[placeholder*="Search"]',
            'div[contenteditable="true"]',
            '[role="textbox"]'
        ]
        
        search_selector = None
        for selector in search_selectors:
            try:
                await page.wait_for_selector(selector, timeout=5000)
                search_selector = selector
                break
            except:
                continue
        
        if not search_selector:
            print("未能自动找到搜索框，请在浏览器中手动输入搜索内容或检查页面。")
            # 给予用户手动操作的时间
            await page.wait_for_timeout(10000)
            # 再次尝试寻找
            for selector in search_selectors:
                if await page.is_visible(selector):
                    search_selector = selector
                    break
        
        if search_selector:
            # 输入主题并回车
            await page.fill(search_selector, f"请搜索关于 '{topic}' 的类似内容以及相关的专利内容，并列出相关网站链接。")
            await page.keyboard.press("Enter")
            print("✅ 已提交搜索请求，正在等待回答生成 (固定等待 60 秒)...")
            # 根据用户要求，固定等待 60 秒
            await asyncio.sleep(60)
        else:
            raise Exception("无法定位到 Perplexity 的搜索框。")
        
        # --- 滚动并寻找 Copy 按钮 ---
        print("正在滚动到页面底部以定位复制按钮...")
        # 多次滚动确保触底
        for _ in range(3):
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(2)
        
        copy_button_selector = 'button[aria-label*="Copy"], button:has(svg[data-icon="copy"])'
        try:
            # 寻找复制按钮
            copy_btn = await page.wait_for_selector(copy_button_selector, timeout=30000)
            print("✅ 找到复制按钮。")
            
            # 确保按钮在视图中
            await copy_btn.scroll_into_view_if_needed()
            
            # 使用 JavaScript 进行强制点击，避免被其他元素（如浮动栏）拦截
            await page.evaluate('(sel) => { const btn = document.querySelector(sel); if (btn) btn.click(); }', copy_button_selector)
            
            print("✅ 已通过 JS 强制点击复制按钮，内容已同步。")
            await asyncio.sleep(3) 
            
        except Exception as e:
            print(f"⚠️ 未能检测到复制按钮或点击失败: {e}，将尝试直接提取内容。")
        
        # 提取回答区域的全文内容
        print("正在从页面提取文本并筛选链接...")
        content = await page.evaluate('''() => {
            // 尝试多种可能的回答容器
            const selectors = ['.prose', '[role="presentation"]', '.break-words', 'main article'];
            for (let s of selectors) {
                const elements = document.querySelectorAll(s);
                if (elements.length > 0) {
                    // 返回最后一个回答（最新的）
                    return elements[elements.length - 1].innerText;
                }
            }
            // 兜底：返回所有主体文本，但排除侧边栏等无关内容
            const main = document.querySelector('main');
            return main ? main.innerText : document.body.innerText;
        }''')
        
        # 改进正则表达式，更全面地提取链接
        import re
        # 匹配 http/https 开头的链接，直到遇到空格、换行、引号或括号结束
        url_pattern = r'https?://[^\s\'"()\[\]<>{}]+'
        all_links = re.findall(url_pattern, content)
        
        # 也要从所有的 <a> 标签中抓取，作为补充
        page_links = await page.evaluate('''() => {
            return Array.from(document.querySelectorAll('a'))
                .map(a => a.href)
                .filter(href => href.startsWith('http'));
        }''')
        all_links.extend(page_links)
        
        # 过滤掉不需要的链接并去重
        new_links = []
        seen_links = set()
        for link in all_links:
            # 去掉末尾可能存在的标点符号并进行统一清洗
            clean_link = link.rstrip('.,;:"\'').strip()
            
            # 基础过滤逻辑：必须以 http 开头，且不是 perplexity 站内链接
            if clean_link.startswith('http') and 'perplexity.ai' not in clean_link:
                if len(clean_link) > 10 and clean_link not in seen_links:
                    new_links.append(clean_link)
                    seen_links.add(clean_link)
        
        print(f"✅ 从本次搜索中提取到 {len(new_links)} 个不重复的有效链接。")
        
        # 确定保存路径
        if not filename.endswith('.md'):
            filename += '.md'
        md_file_path = os.path.join(TEMP_FILE_DIR, filename)
        
        # 如果文件已存在，读取旧链接进行合并
        final_links = new_links
        if os.path.exists(md_file_path):
            print(f"检测到已存在文件: {md_file_path}，将进行合并去重。")
            with open(md_file_path, "r", encoding="utf-8") as f:
                old_content = f.read()
                # 使用正则从旧文件中提取所有链接
                old_links = re.findall(r'https?://[^\s\'"()\[\]<>{}]+', old_content)
                for o_link in old_links:
                    clean_o = o_link.rstrip('.,;:"\'').strip()
                    if clean_o not in seen_links:
                        final_links.append(clean_o)
                        seen_links.add(clean_o)
        
        # 保存到 md 文件 - 仅保留网址，每行一个，移除所有中文字符和符号
        with open(md_file_path, "w", encoding="utf-8") as f:
            if final_links:
                for link in final_links:
                    f.write(f"{link}\n")
            else:
                f.write("") # 如果没找到链接，则清空或保持为空
            
        print(f"✅ 合并去重后，共 {len(final_links)} 个有效链接已保存至: {md_file_path}")
            
        print(f"链接已保存至: {md_file_path}")
        
        # 保持浏览器打开一段时间，让你确认结果，或者直接关闭
        await asyncio.sleep(5)
        await context.close()
        
        return md_file_path

if __name__ == "__main__":
    # 测试代码
    test_topic = "一种智能折叠屏手机的铰链结构"
    test_filename = "foldable_phone_hinge"
    asyncio.run(search_perplexity(test_topic, test_filename))
