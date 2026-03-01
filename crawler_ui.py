import streamlit as st
import pandas as pd
import json
import os
import subprocess
import time
from datetime import datetime
import requests
from urllib.parse import urlparse
import re
from collections import deque
import sys
import importlib.util

spec = importlib.util.spec_from_file_location("auto_login_crawler", "auto_login_crawler.py")
auto_login_crawler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auto_login_crawler)

os.environ['STREAMLIT_SERVER_HEADLESS'] = 'true'

st.set_page_config(
    page_title="网络爬虫控制台",
    page_icon="🕷️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.sidebar.title("📊 爬虫配置")

login_url = st.sidebar.text_input(
    "登录页面URL",
    value="https://www.nwafu.edu.cn/",
    help="留空表示跳过登录"
)

target_url = st.sidebar.text_input(
    "目标页面URL",
    value="https://www.nwafu.edu.cn/",
    help="要爬取的目标网址"
)

max_depth = st.sidebar.slider(
    "最大爬取深度",
    min_value=1,
    max_value=5,
    value=2,
    help="控制爬取的深度层级"
)

num_threads = st.sidebar.slider(
    "线程数量",
    min_value=1,
    max_value=10,
    value=3,
    help="并发爬取的线程数"
)

crawl_type = st.sidebar.selectbox(
    "爬取方式",
    options=["单页爬取", "翻页爬取", "深度爬取"],
    index=2,
    help="选择爬取策略"
)

output_format = st.sidebar.selectbox(
    "输出格式",
    options=["JSON", "CSV"],
    index=0,
    help="数据输出格式"
)

st.sidebar.markdown("---")

username = st.sidebar.text_input(
    "用户名",
    help="登录用户名（如需要）"
)

password = st.sidebar.text_input(
    "密码",
    type="password",
    help="登录密码（如需要）"
)

st.sidebar.markdown("---")

st.sidebar.subheader("📁 输出设置")
output_filename = st.sidebar.text_input(
    "输出文件名",
    value="crawled_data",
    help="保存数据的文件名（不含扩展名）"
)

st.sidebar.markdown("---")

if st.sidebar.button("🗑️ 清空历史数据"):
    if os.path.exists("crawler_history.json"):
        os.remove("crawler_history.json")
        st.sidebar.success("历史数据已清空")
    else:
        st.sidebar.info("没有历史数据")

st.sidebar.markdown("---")

st.sidebar.subheader("📊 爬取统计")
if os.path.exists("crawler_history.json"):
    with open("crawler_history.json", "r", encoding="utf-8") as f:
        history = json.load(f)
    total_pages = sum(len(h.get("pages", [])) for h in history)
    total_items = sum(len(h.get("data", [])) for h in history)
    st.sidebar.metric("历史总页数", total_pages)
    st.sidebar.metric("历史总条目", total_items)

st.markdown("---")

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("🚀 爬取控制")
    
    if st.button("▶️ 开始爬取", type="primary", use_container_width=True):
        st.session_state.is_crawling = True
        st.success("爬取已启动！")
    
    if st.button("⏸️ 暂停爬取", disabled=not st.session_state.get("is_crawling", False)):
        st.session_state.is_paused = True
        st.warning("爬取已暂停")
    
    if st.button("⏹️ 停止爬取", disabled=not st.session_state.get("is_crawling", False)):
        st.session_state.is_crawling = False
        st.session_state.is_paused = False
        st.info("爬取已停止")

with col2:
    st.subheader("📋 实时日志")
    
    log_container = st.container()
    log_placeholder = log_container.empty()

st.markdown("---")

st.subheader("📊 爬取进度")

progress_bar = st.progress(0)
status_text = st.empty()

st.markdown("---")

st.subheader("📈 数据预览")

data_placeholder = st.empty()
headings_placeholder = st.empty()

st.markdown("---")

st.subheader("📄 日志查看")

log_filter = st.selectbox(
    "日志级别",
    options=["全部", "信息", "警告", "错误"],
    index=0,
    help="过滤显示的日志级别"
)

log_display = st.empty()

st.markdown("---")

st.subheader("⚙️ 错误处理")

error_container = st.container()

st.markdown("---")

st.subheader("📊 数据导出")

if st.button("📥 导出当前数据"):
    if st.session_state.get("current_data"):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{output_filename}_{timestamp}.{output_format.lower()}"
        
        if output_format == "JSON":
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(st.session_state.current_data, f, ensure_ascii=False, indent=2)
        else:
            df = pd.DataFrame(st.session_state.current_data)
            df.to_csv(filename, index=False, encoding="utf-8-sig")
        
        st.success(f"数据已导出到: {filename}")

if st.button("📊 查看历史数据"):
    show_history()

st.markdown("---")

st.subheader("🤖️ Robots.txt 检查")

robots_container = st.container()

if st.button("🔍 检查 Robots.txt"):
    check_robots_txt()

def show_history():
    if os.path.exists("crawler_history.json"):
        with open("crawler_history.json", "r", encoding="utf-8") as f:
            history = json.load(f)
        
        st.subheader("📋 历史爬取记录")
        
        for i, record in enumerate(history[-10:], 1):
            with st.expander(f"📅 爬取记录 {len(history)-i+1} - {record.get('timestamp', 'N/A')}"):
                st.json(record)
                
                col1, col2 = st.columns(2)
                col1.write(f"**时间**: {record.get('timestamp', 'N/A')}")
                col2.write(f"**URL**: {record.get('target_url', 'N/A')}")
                col1.write(f"**类型**: {record.get('crawl_type', 'N/A')}")
                col1.write(f"**页面数**: {record.get('pages_count', 0)}")
                col2.write(f"**条目数**: {record.get('items_count', 0)}")
                
                if st.button(f"📥 导出此记录", key=f"export_{i}"):
                    export_record(record, i)
    else:
        st.info("暂无历史数据")

def export_record(record, index):
    if record.get("data"):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"history_record_{index}_{timestamp}.{output_format.lower()}"
        
        if output_format == "JSON":
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(record.get("data", []), f, ensure_ascii=False, indent=2)
        else:
            df = pd.DataFrame(record.get("data", []))
            df.to_csv(filename, index=False, encoding="utf-8-sig")
        
        st.success(f"记录已导出到: {filename}")

def check_robots_txt():
    if not target_url:
        st.warning("请先设置目标URL")
        return
    
    try:
        with robots_container:
            st.info("🔍 正在检查 Robots.txt...")
            
            robots_content = auto_login_crawler.check_robots_txt(target_url)
            
            if robots_content:
                st.success(f"✅ 成功获取 Robots.txt")
                
                with st.expander("📄 Robots.txt 内容", expanded=True):
                    st.text_area("Robots.txt 原始内容", robots_content, height=200)
                
                parsed_rules = parse_robots_rules(robots_content)
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("📋 爬取规则")
                    
                    if parsed_rules['crawl_delay'] > 0:
                        st.info(f"⏱️ 爬取延迟: {parsed_rules['crawl_delay']} 秒")
                    else:
                        st.info("⏱️ 爬取延迟: 未设置")
                    
                    st.write(f"**允许的路径**: {len(parsed_rules['allow'])} 个")
                    if parsed_rules['allow']:
                        for path in parsed_rules['allow'][:10]:
                            st.code(f"✓ {path}")
                        if len(parsed_rules['allow']) > 10:
                            st.caption(f"... 还有 {len(parsed_rules['allow']) - 10} 个")
                    
                    st.write(f"**禁止的路径**: {len(parsed_rules['disallow'])} 个")
                    if parsed_rules['disallow']:
                        for path in parsed_rules['disallow'][:10]:
                            st.code(f"✗ {path}")
                        if len(parsed_rules['disallow']) > 10:
                            st.caption(f"... 还有 {len(parsed_rules['disallow']) - 10} 个")
                
                with col2:
                    st.subheader("⚠️ 安全提示")
                    st.warning("🔒 请遵守网站的 Robots.txt 规则，避免恶意访问")
                    st.info("📖 合理的爬取行为包括：")
                    st.write("• 适当的爬取间隔")
                    st.write("• 遵守爬取延迟设置")
                    st.write("• 避免过度并发")
                    st.write("• 尊重网站资源")
                    
                    st.markdown("---")
                    st.info("💡 提示：")
                    st.write("• 定期检查 Robots.txt 更新")
                    st.write("• 使用合理的爬取策略")
                    st.write("• 避免对网站造成过大压力")
                    
            else:
                st.error(f"❌ 未找到 Robots.txt")
                st.warning("⚠️ 网站没有设置 Robots.txt，请谨慎爬取")
                
    except Exception as e:
        st.error(f"❌ 检查 Robots.txt 时出错: {str(e)}")

def parse_robots_rules(robots_content):
    rules = {
        'allow': [],
        'disallow': [],
        'crawl_delay': 0,
        'user_agents': []
    }
    
    lines = robots_content.strip().split('\n')
    current_agent = None
    
    for line in lines:
        line = line.strip()
        
        if line.startswith('User-agent:'):
            agent = line.split(':', 1)[1].strip()
            if agent == '*' or 'bot' in agent.lower():
                current_agent = agent
                rules['allow'] = []
                rules['disallow'] = []
                rules['crawl_delay'] = 0
                rules['user_agents'].append(agent)
        
        elif current_agent:
            if line.startswith('Allow:'):
                path = line.split(':', 1)[1].strip()
                if path:
                    rules['allow'].append(path)
            
            elif line.startswith('Disallow:'):
                path = line.split(':', 1)[1].strip()
                if path:
                    rules['disallow'].append(path)
            
            elif line.startswith('Crawl-delay:'):
                try:
                    delay = float(line.split(':', 1)[1].strip())
                    rules['crawl_delay'] = delay
                except:
                    pass
    
    return rules

def get_error_description(error_name):
    error_descriptions = {
        'NameError': '名称错误 - 函数或变量未定义',
        'SyntaxError': '语法错误 - 代码格式不正确',
        'TypeError': '类型错误 - 数据类型不匹配',
        'ValueError': '数值错误 - 数值不符合要求',
        'AttributeError': '属性错误 - 对象没有该属性',
        'ImportError': '导入错误 - 模块导入失败',
        'FileNotFoundError': '文件未找到错误 - 文件不存在',
        'PermissionError': '权限错误 - 没有权限访问',
        'ConnectionError': '连接错误 - 网络连接失败',
        'TimeoutError': '超时错误 - 操作超时',
        'KeyError': '键错误 - 字典键不存在',
        'IndexError': '索引错误 - 列表索引超出范围',
        'RuntimeError': '运行时错误 - 程序运行时出错',
        'Exception': '通用异常 - 其他未知错误'
    }
    return error_descriptions.get(error_name, '未知错误')

def search_error_solutions(error_msg):
    solutions = {
        'NameError': [
            '检查函数是否正确定义',
            '确认变量名称拼写正确',
            '检查函数调用顺序'
        ],
        'SyntaxError': [
            '检查代码语法格式',
            '检查括号、引号等符号匹配',
            '使用代码编辑器检查语法错误'
        ],
        'TypeError': [
            '检查数据类型是否匹配',
            '使用类型转换函数',
            '检查函数参数类型'
        ],
        'ValueError': [
            '检查数值范围是否正确',
            '检查输入参数是否符合要求',
            '使用异常处理捕获数值错误'
        ],
        'AttributeError': [
            '检查对象属性是否存在',
            '确认对象类型正确',
            '检查方法调用是否正确'
        ],
        'ImportError': [
            '检查模块是否正确安装',
            '检查导入路径是否正确',
            '确认模块名称拼写正确'
        ],
        'FileNotFoundError': [
            '检查文件路径是否正确',
            '确认文件确实存在',
            '检查文件权限设置'
        ],
        'PermissionError': [
            '检查文件读写权限',
            '确认用户有足够权限',
            '检查文件是否被其他程序占用'
        ],
        'ConnectionError': [
            '检查网络连接是否正常',
            '确认URL地址正确',
            '检查防火墙设置'
        ],
        'TimeoutError': [
            '增加超时时间设置',
            '检查网络连接速度',
            '优化代码执行效率'
        ],
        'KeyError': [
            '检查字典键是否正确',
            '确认键名拼写正确',
            '使用get方法避免KeyError'
        ],
        'IndexError': [
            '检查列表索引是否在范围内',
            '使用len检查列表长度',
            '使用异常处理避免索引错误'
        ],
        'RuntimeError': [
            '检查代码逻辑是否正确',
            '添加更多异常处理',
            '检查资源使用情况'
        ],
        'Exception': [
            '查看详细错误信息',
            '检查程序日志',
            '联系技术支持'
        ]
    }
    
    best_match = None
    best_score = 0
    
    for error_type, error_solutions in solutions.items():
        for solution in error_solutions:
            score = fuzz.ratio(error_msg.lower(), solution.lower())
            if score > best_score:
                best_score = score
                best_match = {
                    'error_type': error_type,
                    'solution': solution,
                    'score': score
                }
    
    return best_match

def run_crawler():
    try:
        status_text.info("🚀 正在启动爬虫...")
        
        command = [
            "python", "auto_login_crawler.py",
            "--crawl-type", str(crawl_type),
            "--max-depth", str(max_depth),
            "--num-threads", str(num_threads),
            "--output-format", output_format.lower()
        ]
        
        if login_url and login_url != "https://www.nwafu.edu.cn/":
            command.extend(["--login-url", login_url])
        else:
            command.append("--login-url", "")
        
        if target_url:
            command.extend(["--target-url", target_url])
        
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=os.path.dirname(os.path.abspath(__file__))
        )
        
        return process
    except Exception as e:
        st.error(f"启动爬虫失败: {e}")
        return None

def monitor_crawler(process):
    if not process:
        return
    
    status_text.info("🔄 正在监控爬虫进程...")
    
    log_lines = deque(maxlen=1000)
    current_data = []
    current_headings = []
    pages_count = 0
    items_count = 0
    
    try:
        while st.session_state.get("is_crawling", False) and process.poll() is None:
            if st.session_state.get("is_paused", False):
                time.sleep(0.1)
                continue
            
            output = process.stdout.readline()
            if output:
                log_lines.append(output.strip())
                
                if "正在爬取第" in output or "正在访问目标页面" in output:
                    pages_count += 1
                elif "共提取" in output:
                    match = re.search(r'共提取 (\d+) 条内容', output)
                    if match:
                        items_count += int(match.group(1))
                elif "共提取" in output:
                    match = re.search(r'共提取 (\d+) 个标题', output)
                    if match:
                        items_count += int(match.group(1))
                
                if "线程" in output:
                    try:
                        data = {
                            'id': len(current_data) + 1,
                            'type': 'paragraph',
                            'content': output.split(":", 1)[1].strip() if ":" in output else output,
                            'tag': 'p',
                            'class': ''
                        }
                        current_data.append(data)
                    except Exception as data_error:
                        error_type = type(data_error).__name__
                        error_msg = str(data_error)
                        error_desc = get_error_description(error_type)
                        best_match = search_error_solutions(error_msg)
                        
                        with error_container:
                            st.error(f"❌ 数据处理错误: {error_desc}")
                            if best_match:
                                st.info(f"💡 可能的解决方案: {best_match['solution']}")
                                st.caption(f"匹配度: {best_match['score']:.2f}")
                
                elif "列表" in output or "表格" in output:
                    try:
                        data = {
                            'id': len(current_data) + 1,
                            'type': 'list' if "列表" in output else 'table',
                            'content': output.split(":", 1)[1].strip() if ":" in output else output,
                            'tag': 'ul' if "列表" in output else 'table',
                            'class': ''
                        }
                        current_data.append(data)
                    except Exception as data_error:
                        error_type = type(data_error).__name__
                        error_msg = str(data_error)
                        error_desc = get_error_description(error_type)
                        best_match = search_error_solutions(error_msg)
                        
                        with error_container:
                            st.error(f"❌ 数据处理错误: {error_desc}")
                            if best_match:
                                st.info(f"💡 可能的解决方案: {best_match['solution']}")
                                st.caption(f"匹配度: {best_match['score']:.2f}")
                
                elif "标题" in output:
                    try:
                        level = output.split(":")[0].strip() if ":" in output else "h1"
                        title = output.split(":", 1)[1].strip() if ":" in output else output
                        heading = {
                            'level': level,
                            'title': title,
                            'id': '',
                            'class': ''
                        }
                        current_headings.append(heading)
                    except Exception as heading_error:
                        error_type = type(heading_error).__name__
                        error_msg = str(heading_error)
                        error_desc = get_error_description(error_type)
                        best_match = search_error_solutions(error_msg)
                        
                        with error_container:
                            st.error(f"❌ 标题处理错误: {error_desc}")
                            if best_match:
                                st.info(f"💡 可能的解决方案: {best_match['solution']}")
                                st.caption(f"匹配度: {best_match['score']:.2f}")
                
                progress = min(pages_count / 10, 1.0) if pages_count > 0 else 0
                progress_bar.progress(progress)
                status_text.text(f"📊 已爬取 {pages_count} 页面，{items_count} 条内容")
                
                if len(log_lines) > 0:
                    log_display.markdown(f"```\n{'\n'.join(list(log_lines)[-50:])}\n```")
                
                if current_data:
                    st.session_state.current_data = current_data
                    st.session_state.current_headings = current_headings
                    
                    with data_placeholder.container():
                        st.subheader(f"📈 当前数据 ({len(current_data)} 条)")
                        
                        df = pd.DataFrame(current_data)
                        st.dataframe(df, height=300, use_container_width=True)
                        
                    with headings_placeholder.container():
                        st.subheader(f"📌 当前标题 ({len(current_headings)} 个)")
                        
                        headings_df = pd.DataFrame(current_headings)
                        st.dataframe(headings_df, height=200, use_container_width=True)
                
                time.sleep(0.1)
        
        if process.poll() is not None:
            return_code = process.poll()
            
            if return_code == 0:
                status_text.success("✅ 爬取完成！")
                progress_bar.progress(1.0)
                
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                history_record = {
                    'timestamp': timestamp,
                    'target_url': target_url,
                    'crawl_type': crawl_type,
                    'pages_count': pages_count,
                    'items_count': items_count,
                    'data': current_data[-100:] if len(current_data) > 100 else current_data
                }
                
                if os.path.exists("crawler_history.json"):
                    with open("crawler_history.json", "r", encoding="utf-8") as f:
                        history = json.load(f)
                    history.append(history_record)
                else:
                    history = [history_record]
                
                with open("crawler_history.json", "w", encoding="utf-8") as f:
                    json.dump(history, f, ensure_ascii=False, indent=2)
                
                st.success(f"爬取完成！共爬取 {pages_count} 页面，{items_count} 条内容")
                
            else:
                status_text.error(f"❌ 爬取失败，错误代码: {return_code}")
                error_container.error(f"爬虫进程异常退出，错误代码: {return_code}")
                
    except Exception as e:
        status_text.error(f"❌ 监控过程出错: {e}")
        error_container.error(f"监控错误: {str(e)}")

def main():
    st.title("🕷️ 智能网络爬虫控制台")
    st.markdown("---")
    
    st.info("📋 配置爬取参数后点击开始按钮")
    
    if "process" not in st.session_state:
        st.session_state.process = None
        st.session_state.is_crawling = False
        st.session_state.is_paused = False
        st.session_state.current_data = []
        st.session_state.current_headings = []
    
    if st.button("🚀 开始爬取", type="primary", disabled=st.session_state.get("is_crawling", False)):
        st.session_state.process = run_crawler()
        st.rerun()
    
    if st.session_state.get("process"):
        monitor_crawler(st.session_state.process)

if __name__ == "__main__":
    main()