# 自动登录爬虫使用说明

## 功能介绍

本脚本是一个基于Selenium的自动登录爬虫，可以：
1. 自动打开登录页面
2. 自动输入账号密码
3. 登录后访问目标页面
4. 爬取页面数据并保存为CSV文件

## 依赖包

已安装的依赖包：
- selenium: 用于模拟浏览器操作
- beautifulsoup4: 用于解析HTML
- lxml: 用于HTML解析（BeautifulSoup的依赖）

## 使用方法

1. 打开终端，进入项目目录
2. 运行命令：`python auto_login_crawler.py`
3. 根据提示输入登录页面URL（直接按回车使用默认值）
4. 根据提示输入目标页面URL（直接按回车使用默认值）
5. 根据提示输入用户名和密码
6. 等待脚本自动完成登录和爬取过程
7. 查看生成的CSV文件获取爬取结果

## 配置说明

脚本运行时会提示输入以下信息：
- 登录页面URL（默认：https://www.nwafu.edu.cn/）
- 目标页面URL（默认：https://www.nwafu.edu.cn/）
- 用户名和密码

可以直接按回车使用默认值，也可以输入自定义的URL。

## 注意事项

1. 本脚本使用Edge浏览器进行操作，请确保已安装Edge浏览器
2. 登录页面的用户名输入框ID必须为`username`，密码输入框ID必须为`password`
3. 登录按钮必须是`type="submit"`的按钮
4. 如果登录页面结构不同，需要修改`login`方法中的元素定位方式
5. 爬取的数据提取逻辑可能需要根据目标页面的结构进行调整

## 输出文件

运行完成后会生成以下文件：
- `crawled_data.csv`: 爬取的页面内容
- `headings.csv`: 提取的页面标题

## 示例

```bash
$ python auto_login_crawler.py
请输入用户名: your_username
请输入密码: your_password
正在打开登录页面: https://eol.nwafu.edu.cn/
登录成功！
正在访问目标页面: https://eol.nwafu.edu.cn/meol/homepage/common/
数据已保存到: crawled_data.csv
标题已保存到: headings.csv

爬取完成！
共提取 42 条内容
共提取 8 个标题
浏览器已关闭
```