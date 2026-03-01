import json
import os
from datetime import datetime
from pathlib import Path

class KnowledgeStorage:
    def __init__(self, storage_path="knowledge_base.json"):
        self.storage_path = storage_path
        self.knowledge_data = {
            "metadata": {
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "version": "1.0",
                "total_entries": 0
            },
            "categories": {},
            "entries": []
        }
        self._load()
    
    def _load(self):
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    self.knowledge_data = json.load(f)
            except json.JSONDecodeError:
                print(f"⚠️ 知识库文件损坏，创建新文件")
                self._save()
            except Exception as e:
                print(f"❌ 加载知识库失败: {e}")
    
    def _save(self):
        self.knowledge_data["metadata"]["updated_at"] = datetime.now().isoformat()
        self.knowledge_data["metadata"]["total_entries"] = len(self.knowledge_data["entries"])
        
        with open(self.storage_path, 'w', encoding='utf-8') as f:
            json.dump(self.knowledge_data, f, ensure_ascii=False, indent=2)
    
    def add_entry(self, title, content, category="default", tags=None, metadata=None):
        entry = {
            "id": len(self.knowledge_data["entries"]) + 1,
            "title": title,
            "content": content,
            "category": category,
            "tags": tags or [],
            "metadata": metadata or {},
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        
        if category not in self.knowledge_data["categories"]:
            self.knowledge_data["categories"][category] = []
        
        self.knowledge_data["entries"].append(entry)
        self.knowledge_data["categories"][category].append(entry["id"])
        self._save()
        
        return entry["id"]
    
    def update_entry(self, entry_id, **kwargs):
        for entry in self.knowledge_data["entries"]:
            if entry["id"] == entry_id:
                for key, value in kwargs.items():
                    if key in entry:
                        entry[key] = value
                entry["updated_at"] = datetime.now().isoformat()
                self._save()
                return True
        return False
    
    def delete_entry(self, entry_id):
        for i, entry in enumerate(self.knowledge_data["entries"]):
            if entry["id"] == entry_id:
                category = entry["category"]
                self.knowledge_data["entries"].pop(i)
                if category in self.knowledge_data["categories"]:
                    if entry_id in self.knowledge_data["categories"][category]:
                        self.knowledge_data["categories"][category].remove(entry_id)
                self._save()
                return True
        return False
    
    def get_entry(self, entry_id):
        for entry in self.knowledge_data["entries"]:
            if entry["id"] == entry_id:
                return entry
        return None
    
    def search(self, keyword, field="title"):
        results = []
        for entry in self.knowledge_data["entries"]:
            field_value = entry.get(field, "")
            if isinstance(field_value, str):
                if keyword.lower() in field_value.lower():
                    results.append(entry)
            elif isinstance(field_value, list):
                for item in field_value:
                    if isinstance(item, str) and keyword.lower() in item.lower():
                        results.append(entry)
                        break
        return results
    
    def get_by_category(self, category):
        if category not in self.knowledge_data["categories"]:
            return []
        
        entry_ids = self.knowledge_data["categories"][category]
        return [entry for entry in self.knowledge_data["entries"] if entry["id"] in entry_ids]
    
    def get_all_categories(self):
        return list(self.knowledge_data["categories"].keys())
    
    def get_statistics(self):
        return {
            "total_entries": len(self.knowledge_data["entries"]),
            "categories": len(self.knowledge_data["categories"]),
            "last_updated": self.knowledge_data["metadata"]["updated_at"]
        }
    
    def export_category(self, category, filename=None):
        entries = self.get_by_category(category)
        if not filename:
            filename = f"{category}_export.json"
        
        export_data = {
            "category": category,
            "exported_at": datetime.now().isoformat(),
            "entries": entries
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
        
        return filename
    
    def import_entries(self, import_file):
        try:
            with open(import_file, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            entries = import_data.get("entries", [])
            for entry in entries:
                self.add_entry(
                    title=entry.get("title", ""),
                    content=entry.get("content", ""),
                    category=entry.get("category", "imported"),
                    tags=entry.get("tags", []),
                    metadata=entry.get("metadata", {})
                )
            
            return len(entries)
        except Exception as e:
            print(f"❌ 导入失败: {e}")
            return 0
    
    def clear_all(self):
        self.knowledge_data = {
            "metadata": {
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "version": "1.0",
                "total_entries": 0
            },
            "categories": {},
            "entries": []
        }
        self._save()


def create_sample_knowledge():
    storage = KnowledgeStorage()
    
    sample_entries = [
        {
            "title": "爬虫基本原理",
            "content": "网络爬虫是一种自动获取网页内容的程序，通过URL抓取网页，解析HTML，提取需要的数据。",
            "category": "爬虫技术",
            "tags": ["基础", "原理", "入门"]
        },
        {
            "title": "Selenium使用指南",
            "content": "Selenium是一个Web自动化测试工具，支持多种浏览器。可以用于动态网页的爬取。",
            "category": "爬虫技术",
            "tags": ["Selenium", "自动化", "工具"]
        },
        {
            "title": "Robots协议",
            "content": "Robots.txt文件告诉爬虫哪些页面可以抓取，哪些不可以。遵守robots协议是合法爬取的基础。",
            "category": "爬虫规范",
            "tags": ["法律", "规范", "伦理"]
        },
        {
            "title": "反爬虫策略",
            "content": "常见反爬虫策略包括：IP限制、验证码、User-Agent检测、请求频率限制等。",
            "category": "爬虫技术",
            "tags": ["反爬", "策略", "进阶"]
        },
        {
            "title": "西北农林科技大学",
            "content": "西北农林科技大学是教育部直属的全国重点大学，位于陕西杨凌。",
            "category": "学校信息",
            "tags": ["大学", "陕西", "农林"]
        }
    ]
    
    for entry in sample_entries:
        storage.add_entry(**entry)
    
    print(f"✅ 已创建 {len(sample_entries)} 个示例知识条目")


if __name__ == "__main__":
    create_sample_knowledge()
    storage = KnowledgeStorage()
    stats = storage.get_statistics()
    print(f"\n📊 知识库统计:")
    print(f"   总条目数: {stats['total_entries']}")
    print(f"   分类数: {stats['categories']}")
    print(f"   最后更新: {stats['last_updated']}")
    
    print(f"\n📂 分类列表:")
    for cat in storage.get_all_categories():
        entries = storage.get_by_category(cat)
        print(f"   - {cat}: {len(entries)} 条")
