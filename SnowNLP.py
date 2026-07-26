import pandas as pd
import requests
import time
from readability import Document
from bs4 import BeautifulSoup
from snownlp import SnowNLP

# ------------------ 配置区 ------------------
FILE_PATH = "宜宾地震01.xlsx"        # 你的Excel文件名
OUTPUT_PATH = "宜宾地震01_结果.xlsx"  # 输出文件名
SLEEP_INTERVAL = 1                  # 每次请求间隔秒数，避免被封
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
# -----------------------------------------

def get_article_text(url):
    """
    从链接中提取文章正文文本，如果正文过短则降级使用标题+描述。
    返回提取到的文本，如果完全失败则返回 None。
    """
    try:
        headers = {"User-Agent": USER_AGENT}
        resp = requests.get(url, headers=headers, timeout=10)
        resp.encoding = resp.apparent_encoding or 'utf-8'
        html = resp.text

        # 1. 使用 readability-lxml 提取正文
        doc = Document(html)
        content = doc.summary()  # 提取的HTML片段，含<p>标签
        # 用BeautifulSoup提取纯文本
        soup = BeautifulSoup(content, 'html.parser')
        text = soup.get_text(separator='\n').strip()
        
        # 如果正文太短（少于20个字符），认为提取失败，改用降级方案
        if len(text) < 20:
            raise ValueError("正文过短，启用降级方案")

        return text

    except Exception as e:
        # 降级方案：提取标题 + meta描述
        try:
            soup = BeautifulSoup(html, 'html.parser')
            title = soup.find('title')
            title_text = title.get_text().strip() if title else ""

            meta_desc = soup.find('meta', attrs={'name': 'description'})
            desc_text = meta_desc.get('content', '').strip() if meta_desc else ""

            # 组合成“伪正文”
            fallback_text = title_text + "。 " + desc_text
            if len(fallback_text) > 10:
                return fallback_text
            else:
                return None  # 连降级都拿不到有效文本
        except:
            return None


def sentiment_score(text):
    """使用SnowNLP计算情感分数，返回0~1浮点数"""
    if not text or len(text) < 5:
        return None
    try:
        return SnowNLP(text).sentiments
    except:
        return None


def sentiment_label(score):
    """根据分数给标签"""
    if score is None:
        return "无法判断"
    elif score < 0.4:
        return "负面"
    elif score < 0.6:
        return "中性"
    else:
        return "正面"


# ------------------ 主程序 ------------------
if __name__ == "__main__":
    print("正在读取Excel文件...")
    df = pd.read_excel(FILE_PATH, engine='openpyxl')
    print(f"共读取 {len(df)} 行数据。")

    # 新增两列
    df['情感分数'] = None
    df['情感标签'] = None

    for idx, row in df.iterrows():
        url = row['链接']
        print(f"\n正在处理第 {idx+1}/{len(df)} 条: {url}")
        
        # 1. 提取正文
        article = get_article_text(url)
        if article is None:
            print("  ⚠️ 无法提取有效文本，跳过此条")
            continue
        
        # 2. 情感分析
        score = sentiment_score(article)
        if score is None:
            print("  ⚠️ 情感分析失败")
            continue
        
        label = sentiment_label(score)
        df.at[idx, '情感分数'] = score
        df.at[idx, '情感标签'] = label
        print(f"  ✅ 情感分数: {score:.4f}  →  {label}")
        print(f"  文本预览: {article[:50]}...")
        
        # 3. 休眠，防止请求过快
        time.sleep(SLEEP_INTERVAL)

    # 保存结果
    df.to_excel(OUTPUT_PATH, index=False, engine='openpyxl')
    print(f"\n🎉 处理完成！结果已保存至: {OUTPUT_PATH}")