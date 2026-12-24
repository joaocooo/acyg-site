# AI 极速补给站 · 纯静态 SEO 导购目录（www.acyg.cc）

面向 Google 与 Bing 收录的纯静态导购门面，自动同步 [AI 极速补给站（vipai.pro）](https://www.vipai.pro/) 公开商品目录，零后端、零数据库、零第三方依赖（仅 Python 3 标准库）。

## 目录结构

- `build_site.py`：拉取 `vipai.pro` 公开分类与商品，原子构建简体 `/` + 繁体 `/zh-tw/` 全套静态站、JSON-LD、`robots.txt`、`sitemap.xml`、`CNAME`、`.nojekyll` 与可选 Bing IndexNow 推送。
- `sc2tc.py`：零依赖简体转繁體（台港用词适配）。
- `content/guides.json`：4 大品类对比专区、12 个主流 AI Agent 官网入口与 5 篇购前避坑指南。
- `assets/`：前端样式（`styles.css`）、交互脚本（`app.js`）与本地矢量图标（`icons/`）。
- `data/`：商品目录离线快照（`snapshot.json`）与自定义 `1:1` WebP 商品封面（`images/`）。
- `test_build.py`：静态产物自动验收（内链、JSON-LD、sitemap、CNAME、繁体转换与隐私泄漏检查）。
- `.github/workflows/deploy-pages.yml`：GitHub Actions 自动构建与 GitHub Pages 部署工作流。

## 常用命令

```bash
# 1. 拉取 vipai.pro 最新商品并生成静态站
python3 build_site.py

# 2. 离线重生成（使用 data/snapshot.json 缓存）
python3 build_site.py --offline

# 3. 验收产物完整性
python3 test_build.py

# 4. 本地预览
python3 -m http.server 4188 --bind 127.0.0.1 -d dist
```

## GitHub Pages 部署

1. 在仓库 `Settings → Pages` 中将 `Source` 设为 **GitHub Actions**，自定义域名填写 `www.acyg.cc` 并开启 **Enforce HTTPS**。
2. 在域名 DNS 中配置 `www` 的 `CNAME` 记录指向 `<username>.github.io`。
3. 推送到 `main` 分支（或每日定时工作流触发）后自动构建、校验并发布 `dist/`。
