import pandas as pd
import jieba
from snownlp import SnowNLP
import matplotlib.pyplot as plt
import os

# ------------------------------
# 1. 加载自定义情感词典
# ------------------------------
def load_sentiment_dict(file_path='sentiment_dictionary.txt'):
    pos_words = []
    neg_words = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            current = None
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if line == '正面':
                    current = 'pos'
                elif line == '负面':
                    current = 'neg'
                elif current == 'pos':
                    pos_words.append(line)
                elif current == 'neg':
                    neg_words.append(line)
        print(f"正面词数量: {len(pos_words)}，负面词数量: {len(neg_words)}")
        return pos_words, neg_words
    except FileNotFoundError:
        print("错误：找不到 sentiment_dictionary.txt，请确认它在桌面上")
        exit()

# ------------------------------
# 2. 基于规则的分类（返回正面/负面/中性）
# ------------------------------
def rule_based_classify(title, pos_words, neg_words):
    words = jieba.lcut(title)
    pos_score = 0
    neg_score = 0
    for w in words:
        for p in pos_words:
            if p in w or w in p:
                pos_score += 1
                break
        for n in neg_words:
            if n in w or w in n:
                neg_score += 1
                break
    if pos_score > neg_score:
        return '正面'
    elif neg_score > pos_score:
        return '负面'
    else:
        return '中性'

# ------------------------------
# 3. SnowNLP 分类（返回正面/负面/中性）
# ------------------------------
def snownlp_classify(title):
    try:
        score = SnowNLP(title).sentiments
        if score > 0.6:
            return '正面'
        elif score < 0.4:
            return '负面'
        else:
            return '中性'
    except:
        return '中性'

# ------------------------------
# 4. 融合分类（返回单字：正/负/中）
# ------------------------------
def final_classify_single_char(title, pos_words, neg_words):
    rule_result = rule_based_classify(title, pos_words, neg_words)
    if rule_result != '中性':
        return '正' if rule_result == '正面' else '负'
    # 规则中性，用 SnowNLP 兜底
    snow_result = snownlp_classify(title)
    if snow_result == '正面':
        return '正'
    elif snow_result == '负面':
        return '负'
    else:
        return '中'

# ------------------------------
# 5. 主程序
# ------------------------------
if __name__ == '__main__':
    # 检查输入文件是否存在
    input_file = '百度检索.xlsx'
    if not os.path.exists(input_file):
        print(f"错误：找不到 {input_file}，请确认它在桌面上")
        exit()
    
    # 读取 Excel（保留所有列）
    df = pd.read_excel(input_file)
    print(f"共读取 {len(df)} 条新闻，原有列：{df.columns.tolist()}")
    
    # 检查是否有“标题”列
    if '标题' not in df.columns:
        print("错误：Excel 文件中没有名为‘标题’的列。请检查列名。")
        exit()
    
    # 加载词典
    pos_words, neg_words = load_sentiment_dict()
    
    # 对标题列进行分类，得到单字情感
    df['情感'] = df['标题'].apply(lambda x: final_classify_single_char(x, pos_words, neg_words))
    
    # 保存结果（保留原所有列 + 新增的“情感”列）
    output_file = '百度检索_分类结果.xlsx'
    df.to_excel(output_file, index=False)
    print(f"分类完成，已保存到 {output_file}")
    
    # 可选：打印情感分布统计
    print("\n情感分布统计：")
    print(df['情感'].value_counts())
    
    # 绘制饼图
    counts = df['情感'].value_counts()
    plt.rcParams['font.sans-serif'] = ['SimHei']  # 用于显示中文
    plt.pie(counts, labels=counts.index, autopct='%1.1f%%')
    plt.title('百度检索结果情感分类分布')
    plt.savefig('情感分布饼图.png')
    plt.show()
    print("饼图已保存为 情感分布饼图.png")