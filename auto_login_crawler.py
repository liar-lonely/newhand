from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import time
import csv
import requests
from urllib.parse import urljoin, urlparse
import re
import threading
import queue
import random
import logging
import argparse
import configparser
import os
from datetime import datetime
import json
from collections import deque
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
import hashlib

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename='crawler.log',
    filemode='a'
)

class AutoLoginCrawler:
    def __init__(self, driver_path=None):
        self.driver = webdriver.Edge()
        self.driver.implicitly_wait(10)
        self.driver.maximize_window()
        self.visited_urls = set()
        self.crawl_depth = 0
        self.max_depth = 2
        self.internal_links = deque(maxlen=500)
        self._soup_cache = {}
        self._text_cache = {}
    
    def login(self, login_url, username, password):
        logging.info(f"正在打开登录页面: {login_url}")
        print(f"正在打开登录页面: {login_url}")
        self.driver.get(login_url)
        
        try:
            time.sleep(3)
            
            username_input = None
            try:
                username_input = self.driver.find_element(By.ID, "username")
                print("找到用户名输入框 (ID: username)")
                logging.info("找到用户名输入框 (ID: username)")
            except:
                try:
                    username_input = self.driver.find_element(By.NAME, "username")
                    print("找到用户名输入框 (NAME: username)")
                    logging.info("找到用户名输入框 (NAME: username)")
                except:
                    try:
                        username_input = self.driver.find_element(By.XPATH, "//input[@type='text']")
                        print("找到用户名输入框 (XPATH: text input)")
                        logging.info("找到用户名输入框 (XPATH: text input)")
                    except:
                        print("未找到用户名输入框，尝试手动登录")
                        logging.warning("未找到用户名输入框，尝试手动登录")
                        input("请手动登录，完成后按回车继续...")
                        return True
            
            password_input = None
            try:
                password_input = self.driver.find_element(By.ID, "password")
                print("找到密码输入框 (ID: password)")
                logging.info("找到密码输入框 (ID: password)")
            except:
                try:
                    password_input = self.driver.find_element(By.NAME, "password")
                    print("找到密码输入框 (NAME: password)")
                    logging.info("找到密码输入框 (NAME: password)")
                except:
                    try:
                        password_input = self.driver.find_element(By.XPATH, "//input[@type='password']")
                        print("找到密码输入框 (XPATH: password input)")
                        logging.info("找到密码输入框 (XPATH: password input)")
                    except:
                        print("未找到密码输入框，尝试手动登录")
                        logging.warning("未找到密码输入框，尝试手动登录")
                        input("请手动登录，完成后按回车继续...")
                        return True
            
            if username_input:
                username_input.clear()
                username_input.send_keys(username)
                print("已输入用户名")
                logging.info("已输入用户名")
            
            if password_input:
                password_input.clear()
                password_input.send_keys(password)
                print("已输入密码")
                logging.info("已输入密码")
            
            login_button = None
            try:
                login_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
                print("找到登录按钮 (XPATH: submit button)")
                logging.info("找到登录按钮 (XPATH: submit button)")
            except:
                try:
                    login_button = self.driver.find_element(By.XPATH, "//input[@type='submit']")
                    print("找到登录按钮 (XPATH: submit input)")
                    logging.info("找到登录按钮 (XPATH: submit input)")
                except:
                    try:
                        login_button = self.driver.find_element(By.XPATH, "//button[contains(text(), '登录')]")
                        print("找到登录按钮 (XPATH: 包含'登录'文本的按钮)")
                        logging.info("找到登录按钮 (XPATH: 包含'登录'文本的按钮)")
                    except:
                        try:
                            login_button = self.driver.find_element(By.XPATH, "//a[contains(text(), '登录')]")
                            print("找到登录按钮 (XPATH: 包含'登录'文本的链接)")
                            logging.info("找到登录按钮 (XPATH: 包含'登录'文本的链接)")
                        except:
                            print("未找到登录按钮，尝试手动登录")
                            logging.warning("未找到登录按钮，尝试手动登录")
                            input("请手动登录，完成后按回车继续...")
                            return True
            
            if login_button:
                login_button.click()
                print("已点击登录按钮")
                logging.info("已点击登录按钮")
            
            time.sleep(5)
            print("登录成功！")
            logging.info("登录成功！")
            return True
        except Exception as e:
            print(f"登录失败: {e}")
            logging.error(f"登录失败: {e}")
            print("尝试手动登录...")
            input("请手动登录，完成后按回车继续...")
            return True
    
    def _get_cached_soup(self, url):
        cache_key = hashlib.md5(url.encode()).hexdigest()
        if cache_key not in self._soup_cache:
            page_source = self.driver.page_source
            self._soup_cache[cache_key] = BeautifulSoup(page_source, 'html.parser')
            if len(self._soup_cache) > 100:
                self._soup_cache.pop(next(iter(self._soup_cache)))
        return self._soup_cache[cache_key]
    
    def _get_cached_text(self, element):
        element_hash = hashlib.md5(str(element).encode()).hexdigest()
        if element_hash not in self._text_cache:
            self._text_cache[element_hash] = element.get_text().strip()
            if len(self._text_cache) > 500:
                self._text_cache.pop(next(iter(self._text_cache)))
        return self._text_cache[element_hash]

    def crawl_data(self, target_url):
        logging.info(f"正在访问目标页面: {target_url}")
        print(f"正在访问目标页面: {target_url}")
        self.driver.get(target_url)
        time.sleep(3)
        
        soup = self._get_cached_soup(target_url)
        
        data = []
        metadata = {
            'url': target_url,
            'title': soup.title.string if soup.title else '',
            'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        paragraphs = soup.find_all('p')
        for i, p in enumerate(paragraphs, 1):
            text = self._get_cached_text(p)
            if text:
                data.append({
                    'id': i,
                    'type': 'paragraph',
                    'content': text,
                    'tag': p.name,
                    'class': ' '.join(p.get('class', []))
                })
        
        headings = []
        for level in range(1, 7):
            heading_tags = soup.find_all(f'h{level}')
            for tag in heading_tags:
                headings.append({
                    'level': f'h{level}',
                    'title': self._get_cached_text(tag),
                    'id': tag.get('id', ''),
                    'class': ' '.join(tag.get('class', []))
                })
        
        return data, headings, metadata
    
    def save_data_json(self, data, filename="crawled_data.json"):
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"数据已保存到: {filename}")
            logging.info(f"数据已保存到: {filename}")
        except Exception as e:
            logging.error(f"保存JSON数据失败: {e}")
            print(f"保存JSON数据失败: {e}")
    
    def save_data_csv(self, data, filename="crawled_data.csv"):
        try:
            with open(filename, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["序号", "类型", "标签", "类名", "内容"])
                for item in data:
                    writer.writerow([
                        item['id'],
                        item['type'],
                        item['tag'],
                        item['class'],
                        item['content']
                    ])
            print(f"数据已保存到: {filename}")
            logging.info(f"数据已保存到: {filename}")
        except Exception as e:
            logging.error(f"保存CSV数据失败: {e}")
            print(f"保存CSV数据失败: {e}")
    
    def save_headings(self, headings, filename="headings.csv"):
        try:
            with open(filename, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["级别", "标题", "ID", "类名"])
                for heading in headings:
                    writer.writerow([
                        heading['level'],
                        heading['title'],
                        heading['id'],
                        heading['class']
                    ])
            print(f"标题已保存到: {filename}")
            logging.info(f"标题已保存到: {filename}")
        except Exception as e:
            logging.error(f"保存标题失败: {e}")
            print(f"保存标题失败: {e}")
    
    def save_metadata(self, metadata, filename="metadata.json"):
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(metadata, f, ensure_ascii=False, indent=2)
            print(f"元数据已保存到: {filename}")
            logging.info(f"元数据已保存到: {filename}")
        except Exception as e:
            logging.error(f"保存元数据失败: {e}")
            print(f"保存元数据失败: {e}")
    
class RequestsSessionPool:
    def __init__(self, pool_size=5):
        self.pool = queue.Queue(maxsize=pool_size)
        self.pool_size = pool_size
        self._initialize_pool()
    
    def _initialize_pool(self):
        for _ in range(self.pool_size):
            session = requests.Session()
            adapter = requests.adapters.HTTPAdapter(
                pool_connections=10,
                pool_maxsize=10,
                max_retries=3
            )
            session.mount('http://', adapter)
            session.mount('https://', adapter)
            self.pool.put(session)
    
    def get_session(self):
        return self.pool.get()
    
    def return_session(self, session):
        try:
            self.pool.put(session, timeout=1)
        except queue.Full:
            session.close()
    
    def close_all(self):
        while not self.pool.empty():
            try:
                session = self.pool.get_nowait()
                session.close()
            except queue.Empty:
                break

_session_pool = RequestsSessionPool()

def check_robots_txt(base_url):
    try:
        parsed_url = urlparse(base_url)
        robots_url = f"{parsed_url.scheme}://{parsed_url.netloc}/robots.txt"
        
        print(f"检查robots.txt: {robots_url}")
        logging.info(f"检查robots.txt: {robots_url}")
        
        session = _session_pool.get_session()
        try:
            response = session.get(robots_url, timeout=10)
        finally:
            _session_pool.return_session(session)
        
        if response.status_code == 200:
            print("robots.txt内容:")
            print(response.text[:500] + "..." if len(response.text) > 500 else response.text)
            logging.info(f"robots.txt内容: {response.text[:200]}...")
            return response.text
        else:
            print("未找到robots.txt文件")
            logging.warning("未找到robots.txt文件")
            return None
    except Exception as e:
        print(f"检查robots.txt失败: {e}")
        logging.error(f"检查robots.txt失败: {e}")
        return None

    def check_robots_txt(self, base_url):
        return check_robots_txt(base_url)
    
    def is_allowed_by_robots(self, url, robots_content):
        if not robots_content:
            return True
        
        try:
            lines = robots_content.strip().split('\n')
            user_agent = None
            disallow = []
            allow = []
            
            for line in lines:
                line = line.strip()
                if line.startswith('User-agent:'):
                    agent = line.split(':', 1)[1].strip()
                    if agent == '*' or 'bot' in agent.lower():
                        user_agent = agent
                        disallow = []
                        allow = []
                elif line.startswith('Disallow:') and user_agent:
                    path = line.split(':', 1)[1].strip()
                    disallow.append(path)
                elif line.startswith('Allow:') and user_agent:
                    path = line.split(':', 1)[1].strip()
                    allow.append(path)
            
            parsed_url = urlparse(url)
            path = parsed_url.path
            
            for allowed_path in allow:
                if path.startswith(allowed_path):
                    return True
            
            for disallowed_path in disallow:
                if path.startswith(disallowed_path):
                    return False
            
            return True
        except Exception as e:
            print(f"解析robots.txt失败: {e}")
            logging.error(f"解析robots.txt失败: {e}")
            return True
    
    def extract_internal_links(self, base_url):
        try:
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            links = []
            for a_tag in soup.find_all('a', href=True):
                href = a_tag.get('href')
                if a_tag.get('rel') and 'nofollow' in a_tag.get('rel'):
                    continue
                
                full_url = urljoin(base_url, href)
                
                parsed_base = urlparse(base_url)
                parsed_link = urlparse(full_url)
                
                if (parsed_link.scheme in ['http', 'https'] and 
                    parsed_link.netloc == parsed_base.netloc and 
                    full_url not in self.visited_urls):
                    links.append({
                        'url': full_url,
                        'text': a_tag.get_text().strip(),
                        'title': a_tag.get('title', ''),
                        'class': ' '.join(a_tag.get('class', []))
                    })
            
            self.internal_links.extend(links)
            print(f"提取到 {len(links)} 个内部链接")
            logging.info(f"提取到 {len(links)} 个内部链接")
            return links
        except Exception as e:
            print(f"提取内部链接失败: {e}")
            logging.error(f"提取内部链接失败: {e}")
            return []
    
    def find_next_page(self):
        try:
            next_page_elements = []
            
            try:
                next_page_elements.extend(self.driver.find_elements(By.XPATH, "//a[contains(text(), '下一页')]"))
            except:
                pass
            
            try:
                next_page_elements.extend(self.driver.find_elements(By.XPATH, "//a[contains(text(), 'next')]"))
            except:
                pass
            
            try:
                next_page_elements.extend(self.driver.find_elements(By.CLASS_NAME, "next"))
            except:
                pass
            
            try:
                next_page_elements.extend(self.driver.find_elements(By.XPATH, "//a[@rel='next']"))
            except:
                pass
            
            try:
                next_page_elements.extend(self.driver.find_elements(By.XPATH, "//*[contains(@id, 'next')]"))
            except:
                pass
            
            try:
                pagination = self.driver.find_element(By.CLASS_NAME, "pagination")
                next_page_elements.extend(pagination.find_elements(By.TAG_NAME, "a"))
            except:
                pass
            
            for element in next_page_elements:
                try:
                    href = element.get_attribute("href")
                    if href and href != "#":
                        print(f"找到下一页链接: {href}")
                        logging.info(f"找到下一页链接: {href}")
                        return href
                except:
                    pass
            
            return None
        except Exception as e:
            print(f"查找下一页链接失败: {e}")
            logging.error(f"查找下一页链接失败: {e}")
            return None
    
    def set_max_depth(self, depth):
        self.max_depth = depth
        print(f"已设置最大爬取深度为: {depth}")
        logging.info(f"已设置最大爬取深度为: {depth}")
    
    def close(self):
        self.driver.quit()
        print("浏览器已关闭")
        logging.info("浏览器已关闭")

@lru_cache(maxsize=50)
def parse_robots_txt(robots_content):
    if not robots_content:
        return [], [], 0
    
    try:
        lines = robots_content.strip().split('\n')
        user_agent = None
        disallow = []
        allow = []
        crawl_delay = 0
        
        for line in lines:
            line = line.strip()
            if line.startswith('User-agent:'):
                agent = line.split(':', 1)[1].strip()
                if agent == '*' or 'bot' in agent.lower():
                    user_agent = agent
                    disallow = []
                    allow = []
                    crawl_delay = 0
            elif line.startswith('Disallow:') and user_agent:
                path = line.split(':', 1)[1].strip()
                disallow.append(path)
            elif line.startswith('Allow:') and user_agent:
                path = line.split(':', 1)[1].strip()
                allow.append(path)
            elif line.startswith('Crawl-delay:') and user_agent:
                try:
                    delay = line.split(':', 1)[1].strip()
                    crawl_delay = float(delay)
                    logging.info(f"解析到Crawl-delay: {crawl_delay}秒")
                except:
                    pass
        
        return tuple(allow), tuple(disallow), crawl_delay
    except Exception as e:
        print(f"解析robots.txt失败: {e}")
        logging.error(f"解析robots.txt失败: {e}")
        return (), (), 0

def is_allowed_by_robots(url, allow, disallow):
    try:
        parsed_url = urlparse(url)
        path = parsed_url.path
        
        for allowed_path in allow:
            if path.startswith(allowed_path):
                return True
        
        for disallowed_path in disallow:
            if path.startswith(disallowed_path):
                return False
        
        return True
    except Exception as e:
        print(f"检查robots.txt规则失败: {e}")
        logging.error(f"检查robots.txt规则失败: {e}")
        return True

def get_adaptive_delay(base_delay, response_time):
    if response_time > 2:
        return base_delay * 1.5
    elif response_time < 0.5:
        return max(0.5, base_delay * 0.8)
    else:
        return base_delay

def fetch_sitemap(base_url):
    sitemap_url = urljoin(base_url, 'sitemap.xml')
    try:
        print(f"尝试获取sitemap: {sitemap_url}")
        logging.info(f"尝试获取sitemap: {sitemap_url}")
        
        session = _session_pool.get_session()
        try:
            response = session.get(sitemap_url, timeout=10)
        finally:
            _session_pool.return_session(session)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'xml')
            urls = []
            for url in soup.find_all('loc'):
                urls.append(url.text)
            print(f"从sitemap获取到 {len(urls)} 个URL")
            logging.info(f"从sitemap获取到 {len(urls)} 个URL")
            return urls
        else:
            print("未找到sitemap.xml文件")
            logging.warning("未找到sitemap.xml文件")
            return []
    except Exception as e:
        print(f"获取sitemap失败: {e}")
        logging.error(f"获取sitemap失败: {e}")
        return []

def load_crawled_urls():
    try:
        if os.path.exists('crawled_urls.txt'):
            with open('crawled_urls.txt', 'r', encoding='utf-8') as f:
                return set([line.strip() for line in f if line.strip()])
        else:
            print("未找到已爬取URL列表，将创建新列表")
            logging.info("未找到已爬取URL列表，将创建新列表")
            return set()
    except Exception as e:
        print(f"加载已爬取URL失败: {e}")
        logging.error(f"加载已爬取URL失败: {e}")
        return set()

def load_config():
    config = configparser.ConfigParser()
    if os.path.exists('config.ini'):
        try:
            with open('config.ini', 'r', encoding='utf-8') as f:
                config.read_file(f)
            logging.info("已加载配置文件config.ini")
            return config
        except UnicodeDecodeError:
            try:
                with open('config.ini', 'r', encoding='gbk') as f:
                    config.read_file(f)
                logging.info("已加载配置文件config.ini (GBK编码)")
                return config
            except Exception as e:
                logging.warning(f"加载配置文件失败: {e}")
                return None
        except Exception as e:
            logging.warning(f"加载配置文件失败: {e}")
            return None
    else:
        logging.warning("未找到配置文件config.ini，使用默认值")
        return None

class DriverPool:
    def __init__(self, pool_size=3):
        self.pool = queue.Queue(maxsize=pool_size)
        self.pool_size = pool_size
        self._initialize_pool()
    
    def _initialize_pool(self):
        for _ in range(self.pool_size):
            options = webdriver.EdgeOptions()
            options.add_argument("--headless")
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            prefs = {"profile.managed_default_content_settings.images": 2}
            options.add_experimental_option("prefs", prefs)
            driver = webdriver.Edge(options=options)
            driver.implicitly_wait(10)
            self.pool.put(driver)
    
    def get_driver(self, user_agent=None):
        driver = self.pool.get()
        if user_agent:
            driver.execute_cdp_cmd("Network.setUserAgentOverride", {"userAgent": user_agent})
        return driver
    
    def return_driver(self, driver):
        try:
            self.pool.put(driver, timeout=1)
        except queue.Full:
            driver.quit()
    
    def close_all(self):
        while not self.pool.empty():
            try:
                driver = self.pool.get_nowait()
                driver.quit()
            except queue.Empty:
                break

def crawl_worker(worker_id, url_queue, visited_urls, max_depth, robots_content, all_data, all_headings, lock, base_url, user_agents, driver_pool):
    allow, disallow, crawl_delay = parse_robots_txt(robots_content)
    current_delay = max(crawl_delay, 1.0)
    max_retries = 3
    local_data = []
    local_headings = []
    
    while True:
        try:
            url, depth = url_queue.get(timeout=10)
            
            if depth > max_depth:
                url_queue.task_done()
                continue
            
            url_hash = hashlib.md5(url.encode()).hexdigest()
            with lock:
                if url_hash in visited_urls:
                    url_queue.task_done()
                    continue
                visited_urls.add(url_hash)
            
            if not is_allowed_by_robots(url, allow, disallow):
                print(f"URL {url} 被robots.txt禁止爬取")
                logging.warning(f"URL {url} 被robots.txt禁止爬取")
                url_queue.task_done()
                continue
            
            print(f"\n线程 {worker_id} 正在爬取第 {depth} 层: {url}")
            print(f"当前延迟设置: {current_delay:.2f}秒")
            logging.info(f"线程 {worker_id} 正在爬取第 {depth} 层: {url}")
            
            retries = 0
            while retries < max_retries:
                try:
                    user_agent = random.choice(user_agents)
                    driver = driver_pool.get_driver(user_agent)
                    
                    try:
                        start_time = time.time()
                        driver.get(url)
                        response_time = time.time() - start_time
                        print(f"页面响应时间: {response_time:.2f}秒")
                        logging.info(f"页面响应时间: {response_time:.2f}秒")
                        
                        current_delay = get_adaptive_delay(current_delay, response_time)
                        print(f"调整后延迟: {current_delay:.2f}秒")
                        logging.info(f"调整后延迟: {current_delay:.2f}秒")
                        
                        time.sleep(current_delay)
                        
                        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                        time.sleep(2)
                        
                        page_source = driver.page_source
                        soup = BeautifulSoup(page_source, 'html.parser')
                        
                        data = []
                        paragraphs = soup.find_all('p')
                        for i, p in enumerate(paragraphs, 1):
                            text = p.get_text().strip()
                            if text:
                                data.append({
                                    'id': i,
                                    'type': 'paragraph',
                                    'content': text,
                                    'tag': p.name,
                                    'class': ' '.join(p.get('class', []))
                                })
                        
                        lists = soup.find_all(['ul', 'ol'])
                        for i, lst in enumerate(lists, len(data) + 1):
                            items = lst.find_all('li')
                            list_text = '\n'.join([item.get_text().strip() for item in items if item.get_text().strip()])
                            if list_text:
                                data.append({
                                    'id': i,
                                    'type': 'list',
                                    'content': list_text,
                                    'tag': lst.name,
                                    'class': ' '.join(lst.get('class', []))
                                })
                        
                        tables = soup.find_all('table')
                        for i, table in enumerate(tables, len(data) + 1):
                            rows = table.find_all('tr')
                            table_text = '\n'.join([' | '.join([cell.get_text().strip() for cell in row.find_all(['td', 'th'])]) for row in rows])
                            if table_text:
                                data.append({
                                    'id': i,
                                    'type': 'table',
                                    'content': table_text,
                                    'tag': table.name,
                                    'class': ' '.join(table.get('class', []))
                                })
                        
                        headings = []
                        for level in range(1, 7):
                            heading_tags = soup.find_all(f'h{level}')
                            for tag in heading_tags:
                                headings.append({
                                    'level': f'h{level}',
                                    'title': tag.get_text().strip(),
                                    'id': tag.get('id', ''),
                                    'class': ' '.join(tag.get('class', []))
                                })
                        
                        local_data.extend(data)
                        local_headings.extend(headings)
                        
                        internal_links = []
                        for a_tag in soup.find_all('a', href=True):
                            href = a_tag.get('href')
                            if a_tag.get('rel') and 'nofollow' in a_tag.get('rel'):
                                continue
                            
                            full_url = urljoin(url, href)
                            parsed_base = urlparse(base_url)
                            parsed_link = urlparse(full_url)
                            
                            if (parsed_link.scheme in ['http', 'https'] and 
                                parsed_link.netloc == parsed_base.netloc):
                                clean_url = parsed_link._replace(fragment='', query='').geturl()
                                internal_links.append(clean_url)
                        
                        internal_links = list(set(internal_links))
                        print(f"线程 {worker_id} 提取到 {len(internal_links)} 个内部链接")
                        logging.info(f"线程 {worker_id} 提取到 {len(internal_links)} 个内部链接")
                        
                        for link in internal_links[:20]:
                            link_hash = hashlib.md5(link.encode()).hexdigest()
                            with lock:
                                if link_hash not in visited_urls:
                                    url_queue.put((link, depth + 1))
                        
                        break
                    finally:
                        driver_pool.return_driver(driver)
                        time.sleep(current_delay)
                except Exception as e:
                    retries += 1
                    print(f"线程 {worker_id} 爬取失败 (重试 {retries}/{max_retries}): {e}")
                    logging.error(f"线程 {worker_id} 爬取失败 (重试 {retries}/{max_retries}): {e}")
                    current_delay = current_delay * 1.5
                    print(f"遇到错误，增加延迟至: {current_delay:.2f}秒")
                    time.sleep(current_delay)
                    if retries >= max_retries:
                        print(f"线程 {worker_id} 爬取 {url} 失败，已达到最大重试次数")
                        logging.error(f"线程 {worker_id} 爬取 {url} 失败，已达到最大重试次数")
        except queue.Empty:
            break
        except Exception as e:
            print(f"线程 {worker_id} 爬取失败: {e}")
            logging.error(f"线程 {worker_id} 爬取失败: {e}")
        finally:
            url_queue.task_done()
            
            with lock:
                all_data.extend(local_data)
                all_headings.extend(local_headings)
                local_data.clear()
                local_headings.clear()

def main():
    parser = argparse.ArgumentParser(description='自动登录爬虫')
    parser.add_argument('--login-url', default='https://www.nwafu.edu.cn/', help='登录页面URL')
    parser.add_argument('--target-url', default='https://www.nwafu.edu.cn/', help='目标页面URL')
    parser.add_argument('--max-depth', type=int, default=2, help='最大爬取深度')
    parser.add_argument('--num-threads', type=int, default=3, help='线程数')
    parser.add_argument('--crawl-type', type=int, default=3, help='爬取方式 (1: 单页, 2: 翻页, 3: 深度)')
    parser.add_argument('--config', action='store_true', help='使用配置文件')
    parser.add_argument('--output-format', default='json', choices=['json', 'csv'], help='输出格式 (json或csv)')
    args = parser.parse_args()
    
    config = load_config()
    if config and args.config:
        try:
            login_url = config.get('Crawler', 'login_url', fallback=args.login_url)
            target_url = config.get('Crawler', 'target_url', fallback=args.target_url)
            max_depth = config.getint('Crawler', 'max_depth', fallback=args.max_depth)
            num_threads = config.getint('Crawler', 'num_threads', fallback=args.num_threads)
            crawl_type = config.getint('Crawler', 'crawl_type', fallback=args.crawl_type)
            output_format = config.get('Crawler', 'output_format', fallback=args.output_format)
            print("已从配置文件加载参数")
            logging.info("已从配置文件加载参数")
        except Exception as e:
            print(f"加载配置文件失败: {e}，使用命令行参数")
            logging.error(f"加载配置文件失败: {e}，使用命令行参数")
            login_url = args.login_url
            target_url = args.target_url
            max_depth = args.max_depth
            num_threads = args.num_threads
            crawl_type = args.crawl_type
            output_format = args.output_format
    else:
        login_url = args.login_url
        target_url = args.target_url
        max_depth = args.max_depth
        num_threads = args.num_threads
        crawl_type = args.crawl_type
        output_format = args.output_format
    
    if not any([args.login_url != 'https://www.nwafu.edu.cn/', args.target_url != 'https://www.nwafu.edu.cn/', 
                args.max_depth != 2, args.num_threads != 3, args.crawl_type != 3]):
        login_url = input("请输入登录页面URL (默认: https://www.nwafu.edu.cn/，直接按回车跳过登录): ") or "https://www.nwafu.edu.cn/"
        target_url = input("请输入目标页面URL (默认: https://www.nwafu.edu.cn/): ") or "https://www.nwafu.edu.cn/"
        crawl_type = int(input("请选择爬取方式 (1: 单页爬取, 2: 翻页爬取, 3: 深度爬取): ") or "3")
        if crawl_type == 3:
            max_depth = int(input("请输入最大爬取深度 (默认: 2): ") or "2")
            num_threads = int(input("请输入线程数 (默认: 3): ") or "3")
        output_format = input("请选择输出格式 (json/csv，默认json): ") or "json"
    
    crawler = AutoLoginCrawler()
    
    try:
        if login_url and login_url != "https://www.nwafu.edu.cn/":
            username = input("请输入用户名: ")
            password = input("请输入密码: ")
            
            if not crawler.login(login_url, username, password):
                print("登录失败，退出程序")
                logging.error("登录失败，退出程序")
                crawler.close()
                exit()
        else:
            print("跳过登录步骤")
            logging.info("跳过登录步骤")
        
        robots_content = crawler.check_robots_txt(target_url)
        
        sitemap_urls = fetch_sitemap(target_url)
        
        if crawl_type == 1:
            data, headings, metadata = crawler.crawl_data(target_url)
            
            if output_format == 'json':
                crawler.save_data_json(data)
            else:
                crawler.save_data_csv(data)
            
            crawler.save_headings(headings)
            crawler.save_metadata(metadata)
            
            print("\n爬取完成！")
            print(f"共提取 {len(data)} 条内容")
            print(f"共提取 {len(headings)} 个标题")
            logging.info(f"爬取完成！共提取 {len(data)} 条内容，{len(headings)} 个标题")
        elif crawl_type == 2:
            all_data = []
            all_headings = []
            current_url = target_url
            page_count = 1
            
            while True:
                print(f"\n正在爬取第 {page_count} 页: {current_url}")
                logging.info(f"正在爬取第 {page_count} 页: {current_url}")
                data, headings, metadata = crawler.crawl_data(current_url)
                all_data.extend(data)
                all_headings.extend(headings)
                
                next_page_url = crawler.find_next_page()
                if next_page_url:
                    current_url = next_page_url
                    page_count += 1
                    continue_crawl = input(f"已爬取 {page_count-1} 页，是否继续爬取下一页？(y/n，默认y): ").lower() != 'n'
                    if not continue_crawl:
                        break
                else:
                    print("未找到下一页链接，结束爬取")
                    logging.info("未找到下一页链接，结束爬取")
                    break
            
            if output_format == 'json':
                crawler.save_data_json(all_data, "crawled_data_all_pages.json")
            else:
                crawler.save_data_csv(all_data, "crawled_data_all_pages.csv")
            
            crawler.save_headings(all_headings, "headings_all_pages.csv")
            
            print("\n爬取完成！")
            print(f"共爬取 {page_count} 页")
            print(f"共提取 {len(all_data)} 条内容")
            print(f"共提取 {len(all_headings)} 个标题")
            logging.info(f"翻页爬取完成！共爬取 {page_count} 页")
        elif crawl_type == 3:
            print(f"开始深度爬取，最大深度: {max_depth}，线程数: {num_threads}")
            logging.info(f"开始深度爬取，最大深度: {max_depth}，线程数: {num_threads}")
            
            url_queue = queue.Queue(maxsize=1000)
            visited_urls = load_crawled_urls()
            all_data = []
            all_headings = []
            lock = threading.Lock()
            
            driver_pool = DriverPool(pool_size=num_threads)
            
            user_agents = [
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0",
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/89.0.4389.82 Safari/537.36"
            ]
            
            for url in sitemap_urls:
                url_hash = hashlib.md5(url.encode()).hexdigest()
                with lock:
                    if url_hash not in visited_urls:
                        url_queue.put((url, 1))
            
            url_queue.put((target_url, 1))
            
            threads = []
            for i in range(num_threads):
                thread = threading.Thread(target=crawl_worker, args=(i+1, url_queue, visited_urls, max_depth, robots_content, all_data, all_headings, lock, target_url, user_agents, driver_pool))
                thread.daemon = True
                thread.start()
                threads.append(thread)
            
            url_queue.join()
            
            for thread in threads:
                thread.join()
            
            driver_pool.close_all()
            
            if output_format == 'json':
                crawler.save_data_json(all_data, "crawled_data_depth.json")
            else:
                crawler.save_data_csv(all_data, "crawled_data_depth.csv")
            
            crawler.save_headings(all_headings, "headings_depth.csv")
            
            with open("crawled_urls.txt", "w", encoding="utf-8") as f:
                for url in visited_urls:
                    f.write(url + "\n")
            print(f"爬取的URL列表已保存到: crawled_urls.txt")
            logging.info(f"爬取的URL列表已保存到: crawled_urls.txt")
            
            print("\n深度爬取完成！")
            print(f"共访问 {len(visited_urls)} 个页面")
            print(f"共提取 {len(all_data)} 条内容")
            print(f"共提取 {len(all_headings)} 个标题")
            logging.info(f"深度爬取完成！共访问 {len(visited_urls)} 个页面")
        else:
            print("无效的爬取方式")
            logging.error("无效的爬取方式")
    finally:
        crawler.close()
        print(f"\n爬取任务完成，日志已保存到: crawler.log")
        logging.info("爬取任务完成")

if __name__ == "__main__":
    main()