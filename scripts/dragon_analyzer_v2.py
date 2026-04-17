#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A股龙头股分析器 - 盘后分析，输出次日策略"""

import akshare as ak
import pandas as pd
from datetime import datetime, timedelta

print("=" * 60)
print("📈 A股龙头股分析报告")
print(f"📅 日期: {datetime.now().strftime('%Y-%m-%d')}")
print("=" * 60)
print()

# 获取今日数据
zt_df = ak.stock_zt_pool_em(date=datetime.now().strftime("%Y%m%d"))
print(f"✅ 获取到 {len(zt_df)} 只涨停股票数据\n")

# 获取昨日数据
yesterday_df = ak.stock_zt_pool_em(date=(datetime.now() - timedelta(days=1)).strftime("%Y%m%d"))

# 连板分布统计
board_dist = {}
for _, row in zt_df.iterrows():
    b = int(row.get('连板数', 0)) if pd.notna(row.get('连板数', 0)) else 0
    board_dist[b] = board_dist.get(b, 0) + 1

print("-" * 60)
print("📊 市场情绪概览")
print("-" * 60)
print(f"涨停家数: {len(zt_df)}")
print("连板分布:")
for b in sorted(board_dist.keys(), reverse=True):
    print(f"  {b}板: {board_dist[b]:3d}只 {'█' * board_dist[b]}")
print()

# 连板晋级统计（必看）
stats = {'首板': 0, '1进2': 0, '2进3': 0, '昨日1板数': 0, '昨日2板数': 0, '1进2成功率': 0, '2进3成功率': 0}

for _, row in zt_df.iterrows():
    boards = int(row.get('连板数', 0)) if pd.notna(row.get('连板数', 0)) else 0
    if boards == 1: stats['首板'] += 1
    elif boards == 2: stats['1进2'] += 1
    elif boards == 3: stats['2进3'] += 1

if yesterday_df is not None:
    for _, row in yesterday_df.iterrows():
        boards = int(row.get('连板数', 0)) if pd.notna(row.get('连板数', 0)) else 0
        if boards == 1: stats['昨日1板数'] += 1
        elif boards == 2: stats['昨日2板数'] += 1
    
    if stats['昨日1板数'] > 0:
        stats['1进2成功率'] = round(stats['1进2'] / stats['昨日1板数'] * 100, 1)
    if stats['昨日2板数'] > 0:
        stats['2进3成功率'] = round(stats['2进3'] / stats['昨日2板数'] * 100, 1)

print("-" * 60)
print("📈 连板晋级统计（必看）")
print("-" * 60)
print(f"首板家数: {stats['首板']}只")
print(f"1进2家数: {stats['1进2']}只 (昨日{stats['昨日1板数']}只首板，晋级率{stats['1进2成功率']}%)")
print(f"2进3家数: {stats['2进3']}只 (昨日{stats['昨日2板数']}只2板，晋级率{stats['2进3成功率']}%)")

if stats['昨日1板数'] > 0:
    if stats['1进2成功率'] >= 30:
        print("💡 1进2晋级率高，市场情绪好，积极参与")
    elif stats['1进2成功率'] <= 15:
        print("⚠️ 1进2晋级率低，市场情绪差，谨慎参与")

if stats['昨日2板数'] > 0:
    if stats['2进3成功率'] >= 50:
        print("💡 2进3晋级率高，接力情绪好")
    elif stats['2进3成功率'] <= 30:
        print("⚠️ 2进3晋级率低，高位接力需回避")
print()

# 按行业分组
industry_map = {}
for _, row in zt_df.iterrows():
    industry = row.get('所属行业', '')
    if pd.notna(industry) and industry:
        if industry not in industry_map:
            industry_map[industry] = []
        industry_map[industry].append({
            'code': row.get('代码', ''),
            'name': row.get('名称', ''),
            'first_time': row.get('首次封板时间', ''),
            'boards': int(row.get('连板数', 0)) if pd.notna(row.get('连板数', 0)) else 0,
            'amount': float(row.get('封板资金', 0)) if pd.notna(row.get('封板资金', 0)) else 0
        })

# 找出有2只以上涨停的行业
dragons = []
for industry, stocks in industry_map.items():
    if len(stocks) < 2:
        continue
    stocks_sorted = sorted(stocks, key=lambda x: (-x['boards'], x['first_time']))
    leader = stocks_sorted[0]
    followers = stocks_sorted[1:6]
    
    score = min(leader['boards'] * 20, 60) + min(len(stocks) * 5, 20)
    if leader['amount'] > 100000000: score += 10
    if leader['first_time'] <= '093500': score += 10
    
    boards = leader['boards']
    if boards >= 5: risk, action, note = "高", "谨慎接力", "高位股，只做放量分歧后回封"
    elif boards == 4: risk, action, note = "中高", "观察", "次日5板是道坎"
    elif boards == 3: risk, action, note = "中", "重点观察", "3进4是兵家必争之地"
    elif boards == 2: risk, action, note = "中低", "积极关注", "2进3是最佳参与点"
    else: risk, action, note = "低", "首板筛选", "观察次日1进2机会"
    
    if len(stocks) >= 5: note += " | 板块强度不错"
    
    dragons.append({
        'industry': industry, 'leader': leader, 'followers': followers,
        'strength': len(stocks), 'score': min(score, 100),
        'strategy': {'risk_level': risk, 'action': action, 'note': note}
    })

dragons.sort(key=lambda x: -x['score'])

print(f"提取到 {len(industry_map)} 个行业，其中 {len(dragons)} 个有2只以上涨停股")
print()

print("-" * 60)
print("🐉 龙头股详细分析 (按强度排序)")
print("-" * 60)
print()

for i, d in enumerate(dragons[:10], 1):
    leader = d['leader']
    strategy = d['strategy']
    stars = d['score'] // 20
    
    print(f"【TOP {i}】{d['industry']}")
    print(f"  龙头: {leader['name']}({leader['code']})")
    print(f"  连板: {leader['boards']}板 | 首次封板: {leader['first_time']}")
    print(f"  封单: {leader['amount']/100000000:.2f}亿 | 板块个股: {d['strength']}只")
    print(f"  综合评分: {'⭐' * stars}{'☆' * (5-stars)} ({d['score']})")
    print()
    print(f"  📌 次日策略:")
    print(f"     风险等级: {strategy['risk_level']}")
    print(f"     操作建议: {strategy['action']}")
    print(f"     备注: {strategy['note']}")
    print()
    if d['followers']:
        names = [f"{f['name']}({f['boards']}板)" for f in d['followers'][:3]]
        print(f"  跟风股: {'、'.join(names)}")
    print("-" * 40)
    print()

print("=" * 60)
print("📋 次日操作总结")
print("=" * 60)

focus = [d for d in dragons if d['leader']['boards'] in [2, 3] and d['score'] >= 60]
if focus:
    print("\n🔥 重点观察标的 (2-3板最佳):")
    for d in focus[:5]:
        l = d['leader']
        print(f"   • {l['name']}({l['code']}) - {d['industry']} {l['boards']}进{l['boards']+1}")

high = [d for d in dragons if d['leader']['boards'] >= 5]
if high:
    print("\n⚠️ 高位股 (谨慎接力):")
    for d in high[:3]:
        l = d['leader']
        print(f"   • {l['name']}({l['code']}) - {l['boards']}板")

print("\n" + "=" * 60)
print("💡 操作建议:")
print("   1. 次日只关注早盘10点前涨停的龙头")
print("   2. 缩量加速不追，只做放量分歧后的回封")
print("   3. 买不到龙头就空仓，不做跟风")
print("   4. 严格执行止损，断板即走")
print("=" * 60)
