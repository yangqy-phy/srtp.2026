from snownlp import sentiment

# 开始训练（注意：第一个参数是负面，第二个是正面！别搞反）
print("开始训练...")
sentiment.train('neg.txt', 'pos.txt')

# 保存训练好的模型
sentiment.save('my_sentiment.marshal')
print("训练完成！模型已保存为 my_sentiment.marshal")