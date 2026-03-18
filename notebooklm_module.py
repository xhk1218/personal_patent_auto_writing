
import asyncio
from playwright.async_api import async_playwright
import os
from config import BROWSER_USER_DATA_DIR, TEMP_FILE_DIR, CHROME_PATH

async def operate_notebooklm(md_file_path, filename):
    """
    在 NotebookLM 上通过“粘贴网址”方式添加来源，并生成新想法
    """
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=BROWSER_USER_DATA_DIR,
            executable_path=CHROME_PATH,
            headless=False,
            slow_mo=500,
            args=["--disable-blink-features=AutomationControlled"],
            ignore_default_args=["--enable-automation"],
            permissions=["clipboard-read", "clipboard-write"]
        )
        page = await context.new_page()
        print("正在访问 NotebookLM...")
        await page.goto("https://notebooklm.google.com/", timeout=60000)

        # --- 步骤 1: 打开并创建 Notebook ---
        print("流程开始，等待 15 秒...")
        await asyncio.sleep(15)
        try:
            # 使用 .first 处理 Strict Mode Violation (页面上有 button 和 mat-card 两个元素)
            await page.get_by_role("button", name="Create new notebook").first.click()
            print("✅ 已点击 'Create new notebook' 按钮。")
        except Exception as e:
            print(f"⚠️ 点击 'Create new notebook' 失败: {e}，请手动创建。")
            # 如果点击失败，尝试使用 JS 强制点击
            try:
                await page.evaluate('document.querySelector(\'button[aria-label="Create new notebook"]\').click()')
                print("✅ 已通过 JS 强制点击 'Create new notebook'。")
            except:
                await page.wait_for_timeout(10000)

        # --- 步骤 2: 关闭初始弹窗 --- 
        print("等待 15 秒，然后关闭可能出现的弹窗...")
        await asyncio.sleep(15)
        await page.keyboard.press("Escape")
        print("✅ 已尝试关闭弹窗。")
        await asyncio.sleep(2) # 等待界面稳定

        # --- 步骤 3.1: 从左侧边栏添加来源 ---
        try:
            print("正在点击 'Add sources' 按钮 (优先使用经验证的方法 2)...")
            add_source_button_found = False
            # 优先使用方法 2 (直接文本匹配)，备选方法 1 (带+号匹配)
            selectors_to_try = [
                page.get_by_text("Add sources").first, 
                page.get_by_text("+ Add sources", exact=True).first,
                page.get_by_role("button", name="Add source").first,
                page.locator('button:has-text("Add source")').first
            ]

            for selector in selectors_to_try:
                try:
                    await selector.click(timeout=5000)
                    add_source_button_found = True
                    print("✅ 成功点击 'Add sources' 按钮。")
                    break
                except Exception:
                    continue
            
            if not add_source_button_found:
                raise Exception("所有尝试都未能找到并点击 'Add sources' 按钮。")

            await asyncio.sleep(2) # 等待菜单出现

            print("正在点击 'Websites'...")
            await page.get_by_role("button", name="Websites").first.click()
            print("✅ 已发出 'Websites' 点击指令。")

            # 定义弹窗中的文本输入框
            textarea = page.locator('textarea[placeholder*="Paste any links"]')
            
            try:
                # 尝试在点击后等待文本输入框出现
                print("等待'粘贴网址'输入框出现 (最多 7 秒)...")
                await textarea.wait_for(timeout=7000)
                print("✅ 输入框已出现。")
            except Exception:
                # 如果输入框未出现，说明常规点击可能无效，启用 JS 强制点击作为备选方案
                print("  - 输入框未在预期内出现，尝试 JS 强制点击...")
                await page.get_by_role("button", name="Websites").first.evaluate('button => button.click()')
                print("✅ 已通过 JS 强制点击 'Websites'。")
                # 再次等待输入框
                await textarea.wait_for(timeout=15000)
                print("✅ JS 点击后成功定位到输入框。")

            print("等待 5 秒后，读取并限制前 24 个链接...")
            await asyncio.sleep(5)
            
            with open(md_file_path, "r", encoding="utf-8") as f:
                # 逐行读取并提取链接
                all_links = [line.strip() for line in f.readlines() if line.strip().startswith("http")]
            
            # 仅保留前 24 个链接
            top_links = all_links[:24]
            md_content = "\n".join(top_links)
            print(f"✅ 已提取前 {len(top_links)} 个链接 (总数: {len(all_links)})。")

            await textarea.fill(md_content)
            print("✅ 已将链接粘贴到输入框。")
            await asyncio.sleep(2) # 粘贴后多等 2 秒，让按钮状态刷新

            # 定位 Insert 按钮 (采用更通用的定位方式)
            insert_button = page.get_by_role("button", name="Insert").first
            
            print("正在等待 'Insert' 按钮变为可点击状态...")
            for _ in range(30): # 最多等 15s (30 * 0.5s)
                if await insert_button.is_enabled():
                    print("✅ 'Insert' 按钮已可用。")
                    break
                await asyncio.sleep(0.5)
            else:
                print("⚠️ 'Insert' 按钮在 15s 后仍不可用。")
 
            # 采用 JS 强制点击以绕过可能存在的交互阻碍
            try:
                await insert_button.evaluate('btn => btn.click()')
                print("✅ 已通过 JS 强制点击 'Insert'。")
            except Exception as e:
                print(f"⚠️ JS 点击 'Insert' 失败: {e}，尝试常规点击...")
                await insert_button.click()
                print("✅ 已通过常规点击 'Insert'。")

        except Exception as e:
            print(f"⚠️ 添加来源或粘贴链接失败: {e}")
            await page.wait_for_timeout(20000)

        # --- 步骤 5: 等待来源处理 ---
        print("正在等待 NotebookLM 处理所有网址 (固定等待 180 秒)...")
        await asyncio.sleep(180)

        # --- 步骤 6: 发送指令 ---
        prompt = (
            "请基于我上传的网站链接进行深度思考，总结每一个网站链接的核心内容和创新点。"
            "然后，请将这些核心内容进行组合或者请你构思出和这些核心内容完全不一致的创新点生成 4-5 个全新的、具有竞争力的创新点。"
            "输出格式要求：请先列出【已有网站链接的核心内容总结】，再列出【生成的新创新点】。"
            "生成创新点后，评价创新点和已有网站内容的相似性，并返回给我相似性从低到高的排序（带相似性百分比信息）。"
        )
        print("正在发送指令...")
        await asyncio.sleep(5) # 在勾选后多等 5 秒，让界面刷新
        try:
            # 使用更通用的占位符匹配方式，包括中文占位符
            prompt_selectors = [
                'textarea[placeholder*="Ask a question"]',
                'textarea[placeholder*="提出关于"]',
                'textarea[placeholder*="输入问题"]',
                '[contenteditable="true"]',
                'textarea' # 最后尝试通用的 textarea
            ]
            
            prompt_input = None
            for selector in prompt_selectors:
                try:
                    # 查找所有匹配项
                    locators = page.locator(selector)
                    count = await locators.count()
                    for i in range(count):
                        l = locators.nth(i)
                        if await l.is_visible():
                            # 获取元素位置信息
                            box = await l.bounding_box()
                            if box:
                                # 核心判断逻辑：主输入框通常在页面中间或右侧 (x 坐标较大)
                                # 侧边栏输入框通常在 x < 300 的位置
                                if box['x'] > 300: 
                                    prompt_input = l
                                    print(f"  - 找到中间主输入框 (选择器: {selector}, x坐标: {box['x']})。")
                                    break
                    if prompt_input: break
                except:
                    continue
            
            # 如果按坐标没找到，保底方案：使用最后一个匹配项 (通常主输入框在 DOM 后面)
            if not prompt_input:
                for selector in prompt_selectors:
                    try:
                        l = page.locator(selector).last
                        if await l.is_visible(timeout=2000):
                            prompt_input = l
                            print(f"  - 采用备选方案：使用最后一个匹配项 (选择器: {selector})。")
                            break
                    except: continue

            if not prompt_input:
                raise Exception("无法定位到指令输入框。")

            await prompt_input.click()
            await prompt_input.fill(prompt)
            await page.keyboard.press("Enter")
            print("✅ 指令已发送。")
        except Exception as e:
            print(f"⚠️ 发送指令失败: {e}，尝试通过 JS 强制注入页面中间的输入框...")
            try:
                # JS 脚本：寻找所有输入框，并选择 x 坐标最大的那个
                js_send_result = await page.evaluate(f'''(text) => {{
                    const inputs = Array.from(document.querySelectorAll('textarea, [contenteditable="true"]'));
                    // 过滤出可见且 x 坐标较大的
                    const mainInput = inputs
                        .map(el => ({{ el, rect: el.getBoundingClientRect() }}))
                        .filter(item => item.rect.width > 0 && item.rect.height > 0 && item.rect.left > 300)
                        .sort((a, b) => b.rect.left - a.rect.left)[0]?.el;
                    
                    if (mainInput) {{
                        mainInput.focus();
                        if (mainInput.tagName === 'TEXTAREA') {{
                            mainInput.value = text;
                        }} else {{
                            mainInput.innerText = text;
                        }}
                        mainInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
                        return true;
                    }}
                    return false;
                }}''', prompt)
                
                if js_send_result:
                    await asyncio.sleep(1)
                    await page.keyboard.press("Enter")
                    print("✅ 已通过 JS 注入内容并发送指令。")
                else:
                    print("❌ JS 注入也未能找到输入框。")
            except Exception as js_e:
                print(f"❌ 强制发送也失败了: {js_e}")

        # --- 步骤 7: 等待、复制并保存 ---
        print("正在等待 AI 生成回答 (最多等待 5 分钟)...")
        # 使用内容稳定性监测算法
        last_length = 0
        stable_count = 0
        for _ in range(30): # 30 * 10s = 300s = 5分钟
            await asyncio.sleep(10)
            responses = await page.locator(".message-content").all()
            if responses:
                current_length = len(await responses[-1].inner_text())
                if current_length > 10 and current_length == last_length:
                    stable_count += 1
                else:
                    stable_count = 0
                last_length = current_length
                if stable_count >= 3:
                    print("✅ AI 响应内容已稳定，判定生成结束。")
                    break
            if _ > 0 and _ % 3 == 0:
                print(f"还在思考中... (已等待 {(_+1)*10} 秒)")
        
        print("正在定位最后一个 AI 回答并滚动...")
        try:
            # 查找所有消息内容
            messages = page.locator(".message-content")
            count = await messages.count()
            if count > 0:
                last_message = messages.nth(count - 1)
                await last_message.scroll_into_view_if_needed()
                print(f"✅ 已定位到第 {count} 条消息。")
            else:
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        except:
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        
        await asyncio.sleep(3)
        
        try:
            print("正在查找并点击'复制'按钮 (优先选择最后一个)...")
            copy_button = None
            
            # 使用 .last 确保拿到的是最新回答旁边的复制按钮
            copy_selectors = [
                page.get_by_role("button", name="Copy").last,
                page.get_by_role("button", name="复制").last,
                page.get_by_label("Copy").last,
                page.get_by_label("复制").last,
                page.locator('button:has-text("Copy")').last,
                page.locator('button:has-text("复制")').last
            ]

            for i, selector in enumerate(copy_selectors):
                try:
                    if await selector.is_visible(timeout=3000):
                        copy_button = selector
                        print(f"  - 方法 {i+1} 找到复制按钮。")
                        break
                except:
                    continue
            
            if not copy_button:
                print("  - 常规方法未找到，尝试 JS 寻找最后一个复制按钮...")
                js_clicked = await page.evaluate('''() => {
                    const buttons = Array.from(document.querySelectorAll('button, [role="button"]'));
                    const copyBtns = buttons.filter(btn => 
                        btn.getAttribute('aria-label')?.toLowerCase().includes('copy') || 
                        btn.innerText.toLowerCase().includes('copy') ||
                        btn.getAttribute('aria-label')?.includes('复制') ||
                        btn.innerText.includes('复制')
                    );
                    if (copyBtns.length > 0) {
                        // 点击最后一个，通常是针对最新回答的
                        copyBtns[copyBtns.length - 1].click();
                        return true;
                    }
                    return false;
                }''')
                if not js_clicked:
                    raise Exception("所有方法都无法定位到'复制'按钮。")
            else:
                await copy_button.click()

            print("✅ 已点击 'Copy' 按钮。")

            # 读取剪贴板内容
            clipboard_content = await page.evaluate("navigator.clipboard.readText()")
            
            # 保存到新文件
            new_idea_filename = filename.replace('.md', '') + '_new_idea.md'
            new_idea_filepath = os.path.join(TEMP_FILE_DIR, new_idea_filename)
            
            with open(new_idea_filepath, "w", encoding="utf-8") as f:
                f.write(clipboard_content)
            print(f"✅ 新想法已保存至: {new_idea_filepath}")

            return clipboard_content, new_idea_filepath

        except Exception as e:
            print(f"⚠️ 复制或保存新想法失败: {e}")
            return None, None
