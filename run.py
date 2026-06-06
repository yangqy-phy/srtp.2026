import requests
from bs4 import BeautifulSoup
import pandas as pd
import time

# 这里放你要反复测试的关键词列表
keywords = [
    "陕西 甘泉 山体崩塌 桥梁",
    " 甘泉 桥梁 垮塌 滑坡",
    "延安 地质灾害 冲垮 公路桥",
    "山体崩塌 冲垮 桥梁 陕西"
]

# 存储所有结果
all_results = []

def baidu_search(keyword, pages=2):
    """
    模拟百度搜索，返回前pages页的结果链接和标题
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    results = []
    for page in range(1, pages+1):
        # 百度每页10条，pn=(page-1)*10
        params = {
            "wd": keyword,
            "pn": (page-1)*10
        }
        try:
            r = requests.get("https://www.baidu.com/s", headers=headers, params=params, timeout=10)
            r.encoding = "utf-8"
            soup = BeautifulSoup(r.text, "html.parser")
            # 百度搜索结果链接在 h3 下 a 标签
            for h3 in soup.find_all("h3"):
                a = h3.find("a")
                if a and a.get("href"):
                    link = a["href"]
                    title = a.get_text(strip=True)
                    # 百度结果链接是跳转链接，需要提取真实url（可选，也可以直接用）
                    results.append({
                        "关键词": keyword,
                        "标题": title,
                        "链接": link,
                        "来源平台": "百度搜索"
                    })
            time.sleep(1)  # 礼貌等待，避免被封
        except Exception as e:
            print(f"搜索关键词 {keyword} 第 {page} 页出错：{e}")
    return results

# 循环每个关键词
for kw in keywords:
    print(f"正在搜索：{kw}")
    res = baidu_search(kw, pages=2)   # 每个关键词只搜前2页，你可以改成3或5
    all_results.extend(res)
    time.sleep(2)

# 保存到Excel
df = pd.DataFrame(all_results)
df.to_excel("百度搜索_报道链接.xlsx", index=False)
print(f"完成！共获取 {len(df)} 条结果，已保存到 百度搜索_报道链接.xlsx")