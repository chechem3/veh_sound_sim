"""由 GitHub REST API 的 JSON 响应生成三份证据文件：仓库元数据表、发布信息、搜索词与命中数。

用法: python -I github_meta.py <repos JSON 目录> <搜索 JSON 目录>... --out <evidence 目录>
  repos JSON 目录：gh_repos.sh 的输出目录（每个仓库一个 <owner>__<repo>.json，
    另有 release_*.json / releases_*.json 发布信息）
  搜索 JSON 目录：gh_search.sh 各批次的输出目录，按抓取先后传入，顺序要与 QUERIES 一致
只依赖标准库；以隔离模式（-I）运行，路径都通过参数传入。
"""
import hashlib
import json
import os
import sys

# 三轮搜索用过的查询词，顺序与 gh_search.sh 读入的顺序一致（GitHub 仓库搜索，按星数降序，每页 50 条）
QUERIES = [
    [
        "engine sound simulator", "engine sound synth", "Engine-Sim", "car engine sound",
        "engine audio synthesis", "rc engine sound", "engine sound esp32", "vehicle sound simulator",
        "exhaust sound", "active sound design vehicle", "engine sound generator",
        "motor sound simulator", "engine sound arduino", "car sound synthesizer", "engine sound unity",
    ],
    [
        "engine sound esp32", "vehicle sound simulator", "engine sound synthesizer",
        "active sound design", "engine sound teensy", "声浪模拟", "crankshaft audio synthesis",
        "engine order synthesis", "engine sound raspberry", "engine sound android",
    ],
    [
        "Granular-Synthesis-for-Engine-Audio", "topic:engine-sound", "topic:engine-audio",
        "car engine sound simulator", "engine sound stm32", "引擎声浪", "engine_sim", "vehicle audio rpm",
    ],
]


def sha256_of(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_repos(repos_dir, path):
    rows = []
    releases = []
    for name in sorted(os.listdir(repos_dir)):
        if not name.endswith(".json"):
            continue
        full = os.path.join(repos_dir, name)
        if name.startswith("release_") or name.startswith("releases_"):
            releases.append((name, load(full), sha256_of(full)))
            continue
        rows.append((name, load(full), sha256_of(full)))
    rows.sort(key=lambda r: -r[1].get("stargazers_count", 0))
    with open(path, "w", encoding="utf-8", newline="\n") as out:
        out.write("# GitHub 仓库元数据（REST API GET /repos/{owner}/{repo}，2026-12-13 抓取，未认证）\n")
        out.write("# 生成: github_meta.py。列: 仓库 | 星 | fork | 语言 | 许可证(SPDX) | 创建 | 最近推送 | 归档 | 默认分支 | 描述\n")
        out.write("# 许可证一栏的 None 表示 API 没有识别出许可证文件（默认保留全部版权，不能当作可自由使用）\n")
        out.write("# 文件名是查询时用的仓库地址；仓库改名或转移后 API 返回的是新名字，两行指向同一仓库时只列一次\n\n")
        seen = {}
        for name, d, digest in rows:
            if "full_name" not in d:
                out.write(f"## {name}: ERROR {d.get('message')}\n\n")
                continue
            alias = ""
            if d["full_name"] in seen:
                alias = f"；{seen[d['full_name']]} 这个地址现在重定向到它"
            else:
                seen[d["full_name"]] = name[:-5].replace("__", "/")
            lic = (d.get("license") or {}).get("spdx_id")
            out.write(
                f"{d['full_name']} | ★{d['stargazers_count']} | forks {d['forks_count']} | {d['language']} | "
                f"{lic} | 创建 {d['created_at'][:10]} | 推送 {d['pushed_at'][:10]} | "
                f"{'已归档' if d['archived'] else '在库'} | {d['default_branch']} | {d.get('description')}\n"
            )
            out.write(f"    {d['html_url']}  | JSON: {name} sha256 {digest}{alias}\n")
        out.write("\n# 发布信息（REST API /releases/latest 与 /releases?per_page=5）\n\n")
        for name, d, digest in sorted(releases):
            if isinstance(d, dict):
                out.write(f"## {name}: {d.get('message')}  sha256 {digest}\n\n")
                continue
            out.write(f"## {name}  sha256 {digest}\n")
            for x in d:
                assets = "; ".join(
                    f"{a['name']} {a['size']} 字节 下载 {a['download_count']} 次" for a in x.get("assets", [])
                )
                out.write(
                    f"  {x.get('tag_name')} | {x.get('name')} | 发布 {x.get('published_at')} | "
                    f"{'预发布' if x.get('prerelease') else '正式'} | 资产: {assets or '无'}\n"
                )
            out.write("\n")
    return len(rows)


def write_search(search_dirs, path):
    total_lines = []
    for batch_no, (queries, directory) in enumerate(zip(QUERIES, search_dirs), start=1):
        files = sorted(f for f in os.listdir(directory) if f.startswith("search_") and f.endswith(".json"))
        if len(files) != len(queries):
            print(f"警告: 第 {batch_no} 批查询词 {len(queries)} 个，目录里却有 {len(files)} 个文件", file=sys.stderr)
        for query, name in zip(queries, files):
            full = os.path.join(directory, name)
            d = load(full)
            if "items" in d:
                total_lines.append(
                    f"第{batch_no}批 {name[:-5]} | {query} | 命中总数 {d.get('total_count')} | "
                    f"本页返回 {len(d['items'])} | 结果不完整: {d.get('incomplete_results')} | sha256 {sha256_of(full)}"
                )
            else:
                total_lines.append(f"第{batch_no}批 {name[:-5]} | {query} | 失败: {d.get('message')} | sha256 {sha256_of(full)}")
    with open(path, "w", encoding="utf-8", newline="\n") as out:
        out.write("# GitHub 仓库搜索记录（REST API GET /search/repositories，2026-12-13 抓取，未认证）\n")
        out.write("# 参数: sort=stars order=desc per_page=50；查询词只匹配仓库名、描述与主题，不搜 README\n\n")
        out.write("\n".join(total_lines) + "\n")


def main():
    args = sys.argv[1:]
    if "--out" not in args or len(args) < 3:
        sys.exit(__doc__)
    split = args.index("--out")
    repos_dir, search_dirs, out_dir = args[0], args[1:split], args[split + 1]
    n = write_repos(repos_dir, os.path.join(out_dir, "11_github_repos_metadata.txt"))
    write_search(search_dirs, os.path.join(out_dir, "13_github_search_queries.txt"))
    print(f"仓库 {n} 个；证据已写入 {out_dir}")


if __name__ == "__main__":
    main()
