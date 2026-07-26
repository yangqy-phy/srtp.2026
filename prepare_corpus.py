import pandas as pd
import requests
import jieba
import time
from readability import Document
from bs4 import BeautifulSoup

FILE_PATH = "宜宾地震01.xlsx"
OUTPUT_CORPUS = "corpus.txt"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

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

        # 视频降级方案：抓取标题 + 描述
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

df = pd.read_excel(FILE_PATH, engine='openpyxl')
print(f"共读取 {len(df)} 条链接")

with open(OUTPUT_CORPUS, 'w', encoding='utf-8') as f:
    for idx, row in df.iterrows():
        url = row['链接']
        print(f"处理第 {idx+1}/{len(df)} 条: {url}")
        text = get_article_text(url)
        if text:
            # 分词并用空格连接
            seg_list = jieba.cut(text)
            f.write(' '.join(seg_list) + '\n')
            print(f"  ✅ 已写入 ({len(text)} 字)")
        else:
            print(f"  ⚠️ 跳过（无法提取文本）")
        time.sleep(1)

print(f"\n✅ 语料已保存至: {OUTPUT_CORPUS}")