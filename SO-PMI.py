import pandas as pd
import requests
import time
import jieba
import cntext as ct
from readability import Document
from bs4 import BeautifulSoup

# ------------------ 配置区 ------------------
FILE_PATH = "宜宾地震01.xlsx"
OUTPUT_PATH = "宜宾地震01_SOPMI结果.xlsx"
SLEEP_INTERVAL = 1
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

# 【问题1解答】宜宾地震专属种子词（强烈建议根据你的数据进一步调整）
POSITIVE_SEED = ['救援', '安全', '转移', '安置', '支援', '有序', '脱险', '平安', '捐款', '致敬']
NEGATIVE_SEED = ['被困', '伤亡', '倒塌', '废墟', '疏散', '恐慌', '严重', '余震', '损失', '悲痛']
# -----------------------------------------

def get_article_text(url):
    """万能提取器：先抓正文，正文太短则自动降级抓标题+描述（适配视频）"""
    try:
        headers = {"User-Agent": USER_AGENT}
        resp = requests.get(url, headers=headers, timeout=10)
        resp.encoding = resp.apparent_encoding or 'utf-8'
        html = resp.text

        # 方案一：尝试抓取长正文
        doc = Document(html)
        soup = BeautifulSoup(doc.summary(), 'html.parser')
        text = soup.get_text(separator='\n').strip()
        if len(text) >= 20:
            return text

        # 【问题2解答】方案二（降级）：针对视频，提取标题 + meta描述
        soup = BeautifulSoup(html, 'html.parser')
        title = soup.find('title')
        title_text = title.get_text().strip() if title else ""
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if not meta_desc:
            meta_desc = soup.find('meta', attrs={'property': 'og:description'})
        desc_text = meta_desc.get('content', '').strip() if meta_desc else ""
        final_text = title_text + "。 " + desc_text
        return final_text if len(final_text) > 10 else None
    except Exception:
        return None

# ---------- 1. 读取数据并抓取语料 ----------
print("正在读取Excel并抓取文章用于构建SO-PMI词典...")
df = pd.read_excel(FILE_PATH, engine='openpyxl')

raw_corpus = []
for idx, row in df.iterrows():
    url = row['链接']
    text = get_article_text(url)
    if text:
        raw_corpus.append(text)
    time.sleep(SLEEP_INTERVAL)

print(f"成功获取 {len(raw_corpus)} 篇有效文本")

# ---------- 2. 使用cntext的SoPmi构建领域情感词典 ----------
# 对语料进行分词（SoPmi需要分词后的文本，以空格分隔）
segmented_corpus = [' '.join(jieba.cut(text)) for text in raw_corpus]

# 初始化SoPmi并训练
sopmi = ct.SoPmi(
    positive_seed=POSITIVE_SEED,
    negative_seed=NEGATIVE_SEED,
    documents=segmented_corpus
)
sopmi.expand_dict()
print("SO-PMI领域情感词典构建完成！")

# 获取扩充后的情感词典
pos_dict = sopmi.pos_dict
neg_dict = sopmi.neg_dict
print(f"正面词数: {len(pos_dict)}，负面词数: {len(neg_dict)}")

# ---------- 3. 对每篇文章进行情感分析 ----------
def calculate_sentiment(text):
    """基于扩充后的词典计算情感得分，返回0~1浮点数"""
    if not text or len(text) < 10:
        return 0.5
    words = jieba.lcut(text)
    pos_score, neg_score = 0, 0
    for word in words:
        if word in pos_dict:
            pos_score += pos_dict[word]
        if word in neg_dict:
            neg_score += abs(neg_dict[word])
    total = pos_score + neg_score
    if total == 0:
        return 0.5
    return pos_score / total

df['情感分数'] = None
df['情感标签'] = None

print("\n开始逐条进行情感分析...")
for idx, row in df.iterrows():
    url = row['链接']
    print(f"\n处理第 {idx+1}/{len(df)} 条")
    article = get_article_text(url)
    if not article:
        df.at[idx, '情感标签'] = '无法判断'
        continue
    score = calculate_sentiment(article)
    df.at[idx, '情感分数'] = score
    if score >= 0.6:
        df.at[idx, '情感标签'] = '正面'
    elif score <= 0.4:
        df.at[idx, '情感标签'] = '负面'
    else:
        df.at[idx, '情感标签'] = '中性'
    print(f"  → {df.at[idx, '情感标签']} (分数: {score:.4f})")
    time.sleep(SLEEP_INTERVAL)

df.to_excel(OUTPUT_PATH, index=False, engine='openpyxl')
print(f"\n🎉 完成！结果已保存至: {OUTPUT_PATH}")