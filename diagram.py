import pandas as pd
import matplotlib.pyplot as plt

# 设置中文字体，防止图表显示方框乱码（Windows/Mac通用）
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'PingFang SC']  # 优先使用黑体
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

# 1. 读取你的结果文件
file_path = "宜宾地震01_SOPMI_最终结果.xlsx"  # 如果文件名不同，请改这里
df = pd.read_excel(file_path, engine='openpyxl')

# 2. 统计“情感标签”这一列的数量
# 注意：如果你的标签里有“无法判断”，它也会被统计进去；若不想显示它，可以加过滤条件去掉空值
counts = df['情感标签'].value_counts()

print("统计结果如下：")
print(counts)

# 3. 开始绘图
plt.figure(figsize=(8, 8))  # 画布大小（正方形适合画饼图）

# 自定义颜色：让负面为深色显眼，正面为暖色，中性为灰色
colors = {
    '负面': '#d9534f',  # 红色系
    '中性': '#f0ad4e',  # 橙色系
    '正面': '#5cb85c',  # 绿色系
    '无法判断': '#cccccc'  # 灰色
}
# 按统计结果的顺序提取颜色
pie_colors = [colors.get(label, '#cccccc') for label in counts.index]

# 画饼图
# autopct 显示百分比，startangle=90 让第一个扇形从12点钟方向开始
patches, texts, autotexts = plt.pie(
    counts,
    labels=counts.index,
    autopct='%1.1f%%',
    startangle=90,
    colors=pie_colors,
    textprops={'fontsize': 14}  # 标签字体大小
)

# 调整百分比文字颜色为白色，更清晰
for text in autotexts:
    text.set_color('white')
    text.set_fontweight('bold')

plt.title('宜宾地震舆情情感分布 (SO-PMI)', fontsize=18, pad=20)

# 4. 保存图片（可选）
plt.savefig('情感分布扇形图.png', dpi=300, bbox_inches='tight')
print("\n✅ 图片已保存为: 情感分布扇形图2.png")

# 5. 显示图表
plt.show()