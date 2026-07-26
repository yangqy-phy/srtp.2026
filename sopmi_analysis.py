import pandas as pd
import requests
import jieba
import math
import time
from collections import defaultdict, Counter
from readability import Document
from bs4 import BeautifulSoup

# ====================== 配置 ======================
FILE_PATH = "宜宾地震01.xlsx"
OUTPUT_PATH = "宜宾地震01_SOPMI_最终结果.xlsx"
CORPUS_FILE = "corpus.txt"
SEED_FILE = "seed_words.txt"
WINDOW_SIZE = 5
SLEEP_INTERVAL = 1
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
# =================================================

def get_article_text(url):
    try:
        headers = {"User-Agent": USER_AGENT}
        resp = requests.get(url, headers=headers, timeout=10)
        resp.encoding = resp.apparent_encoding or 'utf-8'
        html = resp.text
        doc = Document(html)
        soup = BeautifulSoup(doc.summary(), 'html.parser')
        text = soup.get_text(separator='\n').strip()
        if len(text) >= 20:
            return text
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

# ---------- 1. 读取种子词 ----------
print("读取种子词...")
pos_seeds = []
neg_seeds = []
with open(SEED_FILE, 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        parts = line.split('\t')
        if len(parts) == 2:
            word, label = parts[0].strip(), parts[1].strip()
            if label == 'pos':
                pos_seeds.append(word)
            elif label == 'neg':
                neg_seeds.append(word)

print(f"正面种子词: {len(pos_seeds)} 个, 负面种子词: {len(neg_seeds)} 个")
if not pos_seeds or not neg_seeds:
    print("⚠️ 种子词为空！检查 seed_words.txt 格式")
    exit()

# ---------- 2. 读取语料 ----------
print("读取语料...")
all_tokens = []
with open(CORPUS_FILE, 'r', encoding='utf-8') as f:
    for line in f:
        words = line.strip().split()
        if len(words) >= 3:
            all_tokens.append(words)
print(f"有效文档数: {len(all_tokens)}")
if not all_tokens:
    print("⚠️ 语料为空！")
    exit()

# ---------- 3. 统计词频 ----------
word_freq = Counter()
for doc in all_tokens:
    word_freq.update(doc)
total_words = sum(word_freq.values())
print(f"总词数: {total_words}, 不同词数: {len(word_freq)}")

# ---------- 4. 共现统计 ----------
seed_set = set(pos_seeds + neg_seeds)
co_occur = defaultdict(Counter)

for doc in all_tokens:
    for idx, word in enumerate(doc):
        if word not in seed_set:
            continue
        start = max(0, idx - WINDOW_SIZE)
        end = min(len(doc), idx + WINDOW_SIZE + 1)
        for j in range(start, end):
            if j != idx:
                co_occur[word][doc[j]] += 1

print(f"共现统计完成，共 {len(co_occur)} 个种子词出现在语料中")

# ---------- 5. 计算 SO-PMI ----------
def calc_pmi(word, seed, co_count):
    p_xy = co_count / total_words
    p_x = word_freq.get(word, 0) / total_words
    p_y = word_freq.get(seed, 0) / total_words
    if p_x == 0 or p_y == 0 or p_xy == 0:
        return 0.0
    return math.log2(p_xy / (p_x * p_y + 1e-10))

candidate_scores = defaultdict(float)

for seed, co_dict in co_occur.items():
    for word, co_count in co_dict.items():
        if word in seed_set:
            continue
        pmi = calc_pmi(word, seed, co_count)
        if seed in pos_seeds:
            candidate_scores[word] += pmi
        else:
            candidate_scores[word] -= pmi

# 归一化
for word in candidate_scores:
    candidate_scores[word] = candidate_scores[word] / (word_freq.get(word, 1) + 1)

# ---------- 6. 构造情感词典（低阈值） ----------
pos_dict = {}
neg_dict = {}

for word, score in candidate_scores.items():
    if score > 0.05:
        pos_dict[word] = score
    elif score < -0.05:
        neg_dict[word] = abs(score)

# 强制加入种子词
for w in pos_seeds:
    pos_dict[w] = 1.0
for w in neg_seeds:
    neg_dict[w] = 1.0

print(f"\n✅ 扩展后正面词数: {len(pos_dict)}, 负面词数: {len(neg_dict)}")
print(f"正面词示例: {list(pos_dict.keys())[:15]}")
print(f"负面词示例: {list(neg_dict.keys())[:15]}")

# ---------- 7. 情感分析 ----------
def calc_sentiment(text):
    if not text or len(text) < 10:
        return 0.5
    words = jieba.lcut(text)
    pos_score, neg_score = 0.0, 0.0
    for w in words:
        if w in pos_dict:
            pos_score += pos_dict[w]
        if w in neg_dict:
            neg_score += neg_dict[w]
    total = pos_score + neg_score
    if total == 0:
        return 0.5
    return pos_score / total

df = pd.read_excel(FILE_PATH, engine='openpyxl')
df['情感分数'] = None
df['情感标签'] = None

print("\n开始逐条情感分析...")
for idx, row in df.iterrows():
    url = row['链接']
    print(f"处理第 {idx+1}/{len(df)} 条")
    article = get_article_text(url)
    if not article:
        df.at[idx, '情感标签'] = '无法判断'
        continue
    score = calc_sentiment(article)
    df.at[idx, '情感分数'] = score
    if score >= 0.6:
        label = '正面'
    elif score <= 0.4:
        label = '负面'
    else:
        label = '中性'
    df.at[idx, '情感标签'] = label
    print(f"  → {label} (分数: {score:.4f})")
    time.sleep(SLEEP_INTERVAL)

df.to_excel(OUTPUT_PATH, index=False, engine='openpyxl')
print(f"\n🎉 完成！结果已保存至: {OUTPUT_PATH}")