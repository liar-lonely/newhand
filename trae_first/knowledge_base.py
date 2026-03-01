import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from trae_first.knowledge_storage import KnowledgeStorage

class KnowledgeBase:
    def __init__(self, storage_path="knowledge_base.json"):
        self.storage = KnowledgeStorage(storage_path)
        self.current_category = None
    
    def add(self, title, content, category="default", tags=None):
        return self.storage.add_entry(title, content, category, tags)
    
    def update(self, entry_id, **kwargs):
        return self.storage.update_entry(entry_id, **kwargs)
    
    def delete(self, entry_id):
        return self.storage.delete_entry(entry_id)
    
    def get(self, entry_id):
        return self.storage.get_entry(entry_id)
    
    def search(self, keyword, field="title"):
        return self.storage.search(keyword, field)
    
    def find_by_category(self, category):
        return self.storage.get_by_category(category)
    
    def list_categories(self):
        return self.storage.get_all_categories()
    
    def stats(self):
        return self.storage.get_statistics()
    
    def export(self, category, filename=None):
        return self.storage.export_category(category, filename)
    
    def import_data(self, import_file):
        return self.storage.import_entries(import_file)


class SmartSearch:
    def __init__(self, knowledge_base):
        self.kb = knowledge_base
    
    def search_all(self, keyword):
        results = {
            "title_matches": [],
            "content_matches": [],
            "tag_matches": []
        }
        
        results["title_matches"] = self.kb.search(keyword, "title")
        results["content_matches"] = self.kb.search(keyword, "content")
        
        for entry in self.kb.search(keyword, "tags"):
            if entry not in results["tag_matches"]:
                results["tag_matches"].append(entry)
        
        return results
    
    def fuzzy_search(self, keyword, threshold=0.3):
        stats = self.kb.stats()
        if stats["total_entries"] == 0:
            return []
        
        kb_obj = self.kb.storage
        all_entries = kb_obj.knowledge_data["entries"]
        
        matches = []
        keyword_lower = keyword.lower()
        
        for entry in all_entries:
            title_score = self._calculate_similarity(keyword_lower, entry.get("title", "").lower())
            content_score = self._calculate_similarity(keyword_lower, entry.get("content", "").lower()[:100])
            
            if title_score >= threshold or content_score >= threshold:
                matches.append({
                    "entry": entry,
                    "score": max(title_score, content_score),
                    "match_type": "title" if title_score >= content_score else "content"
                })
        
        return sorted(matches, key=lambda x: x["score"], reverse=True)
    
    def _calculate_similarity(self, s1, s2):
        if not s1 or not s2:
            return 0
        
        if s1 in s2 or s2 in s1:
            return 0.8
        
        if any('\u4e00' <= c <= '\u9fff' for c in s1 + s2):
            common_chars = sum(1 for c in s1 if c in s2)
            max_len = max(len(s1), len(s2))
            if max_len == 0:
                return 0
            return common_chars / max_len
        
        s1_set = set(s1)
        s2_set = set(s2)
        
        intersection = len(s1_set & s2_set)
        union = len(s1_set | s2_set)
        
        if union == 0:
            return 0
        
        return intersection / union
    
    def related_entries(self, entry_id):
        entry = self.kb.get(entry_id)
        if not entry:
            return []
        
        related = []
        category = entry.get("category")
        tags = entry.get("tags", [])
        
        for cat_entry in self.kb.find_by_category(category):
            if cat_entry["id"] != entry_id:
                related.append(cat_entry)
        
        for tag in tags:
            for search_entry in self.kb.search(tag, "tags"):
                if search_entry["id"] != entry_id and search_entry not in related:
                    related.append(search_entry)
        
        return related[:10]


def demo():
    kb = KnowledgeBase()
    search = SmartSearch(kb)
    
    print("=" * 50)
    print("🔍 知识库调用演示")
    print("=" * 50)
    
    stats = kb.stats()
    print(f"\n📊 当前知识库状态:")
    print(f"   总条目数: {stats['total_entries']}")
    print(f"   分类数: {stats['categories']}")
    
    print(f"\n📂 可用分类:")
    for cat in kb.list_categories():
        print(f"   - {cat}")
    
    print(f"\n🔎 搜索演示:")
    
    results = kb.search("爬虫", "title")
    print(f"   标题搜索'爬虫': 找到 {len(results)} 条")
    
    results = search.search_all("Selenium")
    print(f"   全局搜索'Selenium':")
    print(f"      - 标题匹配: {len(results['title_matches'])} 条")
    print(f"      - 内容匹配: {len(results['content_matches'])} 条")
    print(f"      - 标签匹配: {len(results['tag_matches'])} 条")
    
    print(f"\n🎯 模糊搜索演示:")
    fuzzy_results = search.fuzzy_search("爬虫技术", threshold=0.3)
    print(f"   搜索'爬虫技术': 找到 {len(fuzzy_results)} 条相关结果")
    
    if fuzzy_results:
        print(f"   最佳匹配: {fuzzy_results[0]['entry']['title']} (相似度: {fuzzy_results[0]['score']:.2f})")
    
    print("\n" + "=" * 50)
    print("✅ 演示完成")
    print("=" * 50)


if __name__ == "__main__":
    demo()
