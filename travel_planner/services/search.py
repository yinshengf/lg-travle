"""
LangGraph 旅行规划工作流 - 联网搜索模块
使用 Tavily API 进行真实网络搜索，配合大模型提取结构化数据
"""
import os
import json
import re
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# Tavily API 配置
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")


def _call_llm_for_extraction(prompt: str, system_prompt: str) -> Optional[Dict]:
    """使用大模型从文本中提取或生成结构化数据"""
    try:
        from travel_planner.services.llm import call_llm

        response = call_llm(prompt, system_prompt)
        response = response.strip()

        # 清理 markdown 代码块
        if response.startswith("```"):
            response = re.sub(r'^```(?:json)?\s*', '', response)
            response = re.sub(r'\s*```$', '', response)

        # 提取 JSON
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())

        return None
    except Exception as e:
        print(f"⚠️ LLM 处理数据失败: {e}")
        return None


class WebSearcher:
    """联网搜索器"""

    def __init__(self):
        self.api_key = TAVILY_API_KEY
        self._client = None

    def _get_client(self):
        """获取 Tavily 客户端（懒加载）"""
        if self._client is None and self.api_key:
            try:
                from tavily import TavilyClient
                self._client = TavilyClient(api_key=self.api_key)
                print("🔍 Tavily 搜索服务已连接")
            except ImportError:
                print("⚠️ tavily-python 未安装，请运行: pip install tavily-python")
            except Exception as e:
                print(f"⚠️ Tavily 连接失败: {e}")
        return self._client

    def search(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """
        执行搜索

        Args:
            query: 搜索查询
            max_results: 最大结果数

        Returns:
            搜索结果列表
        """
        client = self._get_client()

        if client is None:
            print(f"⚠️ 搜索服务不可用，查询: {query}")
            return []

        try:
            print(f"🔍 正在搜索: {query}")
            response = client.search(query, max_results=max_results)

            results = []
            for item in response.get("results", []):
                results.append({
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "content": item.get("content", ""),
                    "score": item.get("score", 0),
                })

            print(f"✅ 找到 {len(results)} 个搜索结果")
            return results

        except Exception as e:
            print(f"⚠️ 搜索失败: {e}")
            return []

    def search_transportation(
        self,
        origin: str,
        destination: str,
        preferences: List[str] = None
    ) -> List[Dict[str, Any]]:
        """搜索交通方案（使用大模型提取结构化数据）"""
        query = f"{origin}到{destination}高铁动车航班 具体车次时间价格 2025"
        results = self.search(query, max_results=10)

        if not results:
            return []

        # 合并所有搜索结果
        all_content = "\n\n".join([
            f"标题: {r.get('title', '')}\n内容: {r.get('content', '')}"
            for r in results[:6]
        ])

        # 使用大模型生成结构化交通数据
        system_prompt = """你是一个交通规划专家。请根据搜索到的线索，生成从出发地到目的地的合理交通方案。

要求：
1. 只返回纯 JSON，不要任何解释或额外文字
2. 不要使用 markdown 代码块
3. 返回格式：{"options":[{"name":"G1234","type":"高铁","departure_time":"08:00","arrival_time":"10:30","duration":"2小时30分","cost":553}]}
4. 必须生成 3-5 个真实存在的车次/航班
5. 车次格式：高铁G开头（如G1234），动车D开头（如D5566）
6. 时间要合理（出发时间早于到达时间）
7. 价格要合理（高铁约200-600元，飞机约500-1500元）
8. 基于常识生成，不要返回空数组"""

        prompt = f"""根据以下搜索线索，生成从 {origin} 到 {destination} 的具体交通方案：

搜索结果：
{all_content}

请生成 3-5 个真实合理的车次/航班，返回 JSON。"""

        extracted = _call_llm_for_extraction(prompt, system_prompt)

        if extracted and "options" in extracted:
            options = extracted["options"]
            # 添加额外字段
            for opt in options:
                opt["source"] = "AI提取"
                opt["available"] = True

            print(f"✅ AI 提取到 {len(options)} 个交通方案")
            return options

        # Fallback: 使用简单解析
        print("⚠️ 使用简单解析模式")
        return self._simple_parse_transportation(results, origin, destination)

    def _simple_parse_transportation(self, results: List[Dict], origin: str, destination: str) -> List[Dict]:
        """简单解析交通数据（fallback）"""
        options = []
        for i, r in enumerate(results[:4]):
            options.append({
                "type": self._detect_transport_type(r.get("title", ""), r.get("content", "")),
                "name": r.get("title", f"方案{i+1}")[:50],
                "source": r.get("url", ""),
                "info": r.get("content", "")[:200],
                "available": True,
            })
        return options

    def search_accommodation(
        self,
        location: str,
        room_type: str = "标准间",
        budget: float = 500
    ) -> List[Dict[str, Any]]:
        """搜索住宿方案（使用大模型提取结构化数据）"""
        query = f"{location}推荐酒店住宿 具体酒店名称价格评分 2025"
        results = self.search(query, max_results=10)

        if not results:
            return []

        # 合并所有搜索结果
        all_content = "\n\n".join([
            f"标题: {r.get('title', '')}\n内容: {r.get('content', '')}"
            for r in results[:6]
        ])

        # 使用大模型生成结构化住宿数据
        system_prompt = """你是一个酒店预订专家。请根据搜索到的线索，生成目的地的合理酒店推荐。

要求：
1. 只返回纯 JSON，不要任何解释或额外文字
2. 不要使用 markdown 代码块
3. 返回格式：{"hotels":[{"name":"镇江万达嘉华酒店","type":"五星级酒店","price_per_night":450,"rating":4.8}]}
4. 必须生成 3-5 个真实存在的酒店
5. 酒店类型：五星级酒店/四星级酒店/商务酒店/经济酒店/民宿
6. 价格要合理（五星400-800，四星300-500，经济100-250）
7. 评分在 4.0-5.0 之间
8. 基于常识生成，不要返回空数组"""

        prompt = f"""根据以下搜索线索，生成 {location} 的具体酒店推荐：

搜索结果：
{all_content}

请生成 3-5 个真实合理的酒店，返回 JSON。"""

        extracted = _call_llm_for_extraction(prompt, system_prompt)

        if extracted and "hotels" in extracted:
            options = extracted["hotels"]
            # 添加额外字段
            for opt in options:
                opt["source"] = "AI提取"
                opt["room_type"] = room_type

            print(f"✅ AI 提取到 {len(options)} 个酒店")
            return options

        # Fallback: 使用简单解析
        print("⚠️ 使用简单解析模式")
        return self._simple_parse_accommodation(results, location, room_type)

    def _simple_parse_accommodation(self, results: List[Dict], location: str, room_type: str) -> List[Dict]:
        """简单解析住宿数据（fallback）"""
        options = []
        for i, r in enumerate(results[:3]):
            options.append({
                "name": r.get("title", f"{location}酒店{i+1}")[:50],
                "type": self._detect_hotel_type(r.get("title", "")),
                "source": r.get("url", ""),
                "info": r.get("content", "")[:200],
                "room_type": room_type,
            })
        return options

    def search_attractions(
        self,
        location: str,
        interests: List[str] = None
    ) -> List[Dict[str, Any]]:
        """搜索景点（使用大模型提取结构化数据）"""
        interests_str = " ".join(interests) if interests else ""
        query = f"{location}必去景点推荐 具体景点名称门票价格 2025"
        results = self.search(query, max_results=10)

        if not results:
            return []

        # 合并所有搜索结果
        all_content = "\n\n".join([
            f"标题: {r.get('title', '')}\n内容: {r.get('content', '')}"
            for r in results[:8]
        ])

        # 使用大模型生成结构化景点数据
        system_prompt = """你是一个景点推荐专家。请根据搜索到的线索，生成目的地的合理景点推荐。

要求：
1. 只返回纯 JSON，不要任何解释或额外文字
2. 不要使用 markdown 代码块
3. 返回格式：{"attractions":[{"name":"金山寺","type":"文化","rating":4.8,"cost":50,"duration":"2-3小时"}]}
4. 必须生成 5-8 个真实存在的景点
5. 景点类型：文化/美食/自然/购物/娱乐/地标/历史
6. 免费景点 cost 填 0
7. 评分在 4.0-5.0 之间
8. duration 格式如"2-3小时"、"半天"、"1天"
9. 基于常识生成，不要返回空数组"""

        prompt = f"""根据以下搜索线索，生成 {location} 的具体景点推荐：

搜索结果：
{all_content}

用户兴趣：{interests_str}

请生成 5-8 个真实合理的景点，返回 JSON。"""

        extracted = _call_llm_for_extraction(prompt, system_prompt)

        if extracted and "attractions" in extracted:
            attractions = extracted["attractions"]
            # 添加额外字段
            for attr in attractions:
                attr["source"] = "AI提取"
                attr["info"] = f"AI从搜索结果中提取"

            print(f"✅ AI 提取到 {len(attractions)} 个景点")
            return attractions

        # Fallback: 使用简单解析
        print("⚠️ 使用简单解析模式")
        return self._simple_parse_attractions(results, location, interests)

    def _simple_parse_attractions(self, results: List[Dict], location: str, interests: List[str]) -> List[Dict]:
        """简单解析景点数据（fallback）"""
        attractions = []
        for r in results[:8]:
            title = r.get("title", "")
            content = r.get("content", "")

            attractions.append({
                "name": self._extract_attraction_name(title)[:30],
                "type": self._detect_attraction_type(title, content, interests),
                "source": r.get("url", ""),
                "info": content[:300],
                "rating": 4.5,
            })

        return attractions

    def _detect_transport_type(self, title: str, content: str) -> str:
        """检测交通类型"""
        text = title + content
        if "航班" in text or "飞机" in text or "航空" in text:
            return "飞机"
        elif "高铁" in text or "火车" in text or "动车" in text:
            return "高铁"
        elif "大巴" in text or "汽车" in text or "客车" in text:
            return "汽车"
        else:
            return "其他"

    def _detect_hotel_type(self, title: str) -> str:
        """检测酒店类型"""
        if "五星" in title or "豪华" in title:
            return "五星级酒店"
        elif "四星" in title or "商务" in title:
            return "四星级酒店"
        elif "青旅" in title or "青年旅舍" in title:
            return "青旅"
        elif "民宿" in title:
            return "民宿"
        else:
            return "酒店"

    def _detect_attraction_type(self, title: str, content: str, interests: List[str]) -> str:
        """检测景点类型"""
        text = title + content

        type_keywords = {
            "文化": ["博物馆", "古迹", "历史", "文化", "古镇", "寺庙"],
            "美食": ["美食", "小吃", "餐厅", "餐饮", "吃货"],
            "购物": ["购物", "商场", "步行街", "商业", "市场"],
            "自然": ["公园", "山", "湖", "自然", "风景", "景区"],
            "娱乐": ["迪士尼", "游乐园", "娱乐", "主题公园"],
            "地标": ["地标", "标志性", "著名", "网红打卡"],
        }

        for type_name, keywords in type_keywords.items():
            for kw in keywords:
                if kw in text:
                    return type_name

        if interests:
            for interest in interests:
                if interest in text:
                    return interest

        return "景点"

    def _extract_attraction_name(self, title: str) -> str:
        """从标题提取景点名称"""
        # 移除常见前缀
        prefixes = ["推荐", "必去", "攻略", "旅游", "景点", "十大", "TOP"]
        name = title
        for prefix in prefixes:
            if prefix in name:
                name = name.replace(prefix, "").strip()

        # 提取核心名称（简化）
        if "：" in name or ":" in name:
            parts = name.split("：") if "：" in name else name.split(":")
            name = parts[-1].strip()

        return name[:30] if len(name) > 30 else name


# 全局搜索器实例
_searcher_instance: Optional[WebSearcher] = None


def get_searcher() -> WebSearcher:
    """获取搜索器实例"""
    global _searcher_instance
    if _searcher_instance is None:
        _searcher_instance = WebSearcher()
    return _searcher_instance


def web_search(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """便捷搜索函数"""
    return get_searcher().search(query, max_results)
