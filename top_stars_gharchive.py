#!/usr/bin/env python3
"""
统计 GH Archive（data.gharchive.org）上指定时间段内每个仓库新增的 stars（WatchEvent action="started"），
并按数量排序输出 Top N。

示例：
  # 分析昨天（UTC）的 24 小时，输出 Top 20
  python top_stars_gharchive.py --date 2026-04-24 --top 20

  # 分析最近 24 小时（从现在向后算 24 小时）
  python top_stars_gharchive.py --last-hours 24 --top 30

注意：
- GH Archive 的时间为 UTC。
- 仅统计公开仓库的 star 事件（GH Archive 公开事件）。
- 每小时文件地址形如: https://data.gharchive.org/2026-04-24-0.json.gz ... -23.json.gz
"""
import argparse
import collections
import concurrent.futures
import datetime
import gzip
import io
import json
import sys
from typing import List

import requests

GHARCHIVE_BASE = "https://data.gharchive.org"


def hour_urls_for_date(date_utc: datetime.date) -> List[str]:
    """返回指定 UTC 日期（00..23）对应的 24 个 hourly 文件 URL"""
    urls = []
    for h in range(24):
        urls.append(f"{GHARCHIVE_BASE}/{date_utc:%Y-%m-%d}-{h}.json.gz")
    return urls


def hour_urls_for_last_hours(last_hours: int) -> List[str]:
    """返回从现在起向后 last_hours 小时对应的 hourly 文件 URL 列表（可能包含跨天）"""
    urls = []
    now = datetime.datetime.utcnow().replace(minute=0, second=0, microsecond=0)
    for i in range(last_hours):
        dt = now - datetime.timedelta(hours=i)
        urls.append(f"{GHARCHIVE_BASE}/{dt:%Y-%m-%d}-{dt.hour}.json.gz")
    # 去重并保持顺序
    seen = set()
    out = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def fetch_and_count(url: str, timeout: int = 60) -> collections.Counter:
    """下载单个 hourly gzip 文件，解析每行 JSON，统计 WatchEvent action=='started' 的 repo 计数"""
    counter = collections.Counter()
    try:
        resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()
        buf = io.BytesIO(resp.content)
        with gzip.GzipFile(fileobj=buf) as f:
            for raw in f:
                try:
                    ev = json.loads(raw)
                except Exception:
                    continue
                if ev.get("type") != "WatchEvent":
                    continue
                payload = ev.get("payload", {})
                # 只统计 'started' action（star）
                if payload.get("action") != "started":
                    continue
                repo = (ev.get("repo") or {}).get("name")
                if repo:
                    counter[repo] += 1
    except Exception as e:
        print(f"[WARN] 下载或解析失败: {url} -> {e}", file=sys.stderr)
    return counter


def aggregate_counts(urls: List[str], workers: int = 6) -> collections.Counter:
    total = collections.Counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futures = {ex.submit(fetch_and_count, u): u for u in urls}
        for fut in concurrent.futures.as_completed(futures):
            url = futures[fut]
            try:
                c = fut.result()
                total.update(c)
            except Exception as e:
                print(f"[ERROR] 处理 {url} 出错: {e}", file=sys.stderr)
    return total


def parse_args():
    p = argparse.ArgumentParser(description="统计 GH Archive 上某段时间内每个仓库新增的 stars（按 WatchEvent）")
    grp = p.add_mutually_exclusive_group(required=True)
    grp.add_argument("--date", type=str,
                     help="UTC 日期，格式 YYYY-MM-DD，表示统计该 UTC 日的 00:00..23:59（24 小时）")
    grp.add_argument("--last-hours", type=int,
                     help="从现在向后统计多少小时（例如 24 表示最近 24 小时）")
    p.add_argument("--top", type=int, default=20, help="输出 Top N 仓库，默认 20")
    p.add_argument("--workers", type=int, default=6, help="并行下载线程数，默认 6")
    return p.parse_args()


def main():
    args = parse_args()
    if args.date:
        try:
            dt = datetime.datetime.strptime(args.date, "%Y-%m-%d").date()
        except ValueError:
            print("日期格式错误，需为 YYYY-MM-DD", file=sys.stderr)
            sys.exit(2)
        urls = hour_urls_for_date(dt)
        print(f"分析 UTC 日期 {dt} 的 24 小时（{len(urls)} 个 hourly 文件）...")
    else:
        if args.last_hours <= 0:
            print("--last-hours 必须大于 0", file=sys.stderr)
            sys.exit(2)
        urls = hour_urls_for_last_hours(args.last_hours)
        print(f"分析最近 {args.last_hours} 小时（共 {len(urls)} 个 hourly 文件，UTC 时间）...")
    # 并行下载与统计
    totals = aggregate_counts(urls, workers=args.workers)
    if not totals:
        print("未找到任何 star 事件（或所有下载失败）。", file=sys.stderr)
        sys.exit(1)
    print(f"\nTop {args.top} repositories by stars in the selected period:\n")
    for i, (repo, cnt) in enumerate(totals.most_common(args.top), start=1):
        print(f"{i:>2}. {repo:40}  {cnt:5d} stars")
    print("\n提示：结果基于 GH Archive（只含公开事件，UTC 时间）。如需长期监控建议将数据入库或使用 BigQuery 公共数据集以便历史查询。")


if __name__ == "__main__":
    main()
