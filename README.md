# GITHUB top stars gharchive

这是一个用于统计 GitHub 上每天（或任意时段）STAR 增长最多仓库的工具，基于 GH Archive（https://www.gharchive.org/）的 hourly 事件流。

简短说明（可放到仓库右侧 Description）：
统计 GitHub 公共事件流中每个仓库在指定时段内新增的 stars（基于 GH Archive 的 WatchEvent action="started"）。

版本：0.1.0

主要文件
- top_stars_gharchive.py：主脚本，使用 GH Archive 的 hourly json.gz 文件统计 star 事件并输出 Top N。
- VERSION：当前版本号（0.1.0）。

快速开始

先安装依赖（需要 Python 3.8+）：

```bash
pip install requests
```

示例用法（均以 UTC 计）：

- 分析最近 24 小时并输出 Top 20：

```bash
python top_stars_gharchive.py --last-hours 24 --top 20
```

- 分析指定 UTC 日期（例如 2026-04-24）的 24 小时：

```bash
python top_stars_gharchive.py --date 2026-04-24 --top 20
```

注意事项
- GH Archive 的时间为 UTC，如果你需要按本地时间统计，请自行换算。
- 脚本会并发下载 hourly 文件，请确保运行环境允许外网访问并有足够带宽与临时存储。
- GH Archive 仅包含公开事件，私有仓库与非公开事件不会出现在统计内。

常见问题与建议
- 如果运行环境无法安装第三方库，我可以提供仅使用标准库（urllib）的替代实现。
- 如果数据量大或希望长期保存历史结果，建议把 GH Archive 的数据载入 BigQuery 公共数据集并用 SQL 聚合。

如何把短描述放到 GitHub 仓库右侧（Repository description）

1. 在仓库页面点击 Settings -> Repository name & description（或直接在仓库首页点击右上方的 "Add a description"）。
2. 将以下文本粘贴到 Description 字段：

```
统计 GitHub 公共事件流中每个仓库在指定时段内新增的 stars（基于 GH Archive）。
```

3. 可选地在 Topics 中添加关键词：gharchive, stars, analytics, github

贡献
欢迎提交 issue 或 pull request。若要贡献代码：

1. fork 本仓库
2. 新建分支并提交改动
3. 发起 Pull Request

许可证
默认未指定。若需要我可以为仓库添加 MIT 或 Apache-2.0 许可证文件。
