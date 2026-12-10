# Longchao 技术笔记

- 每次更新网站前，先检查仓库旁边的 `../fde-source/`。比较新增或修改的飞书导出文件与 `content/sources.json` 的文件名和 SHA-256。
- 将新压缩包解压到 `../fde-source/extracted/<压缩包名>/`，保留压缩包和原始导出。使用能验证条目路径的解压方式，忽略 macOS 的 `._*` 文件。
- 用户要求发布飞书原文。阅读新增或变动的资料，确认公开范围；保留标题、正文、列表、引用、表格、代码和配图，保留篇幅与结构，不做摘要替代。按 `article_editorial.py` 统一为内部业务视角并移除项目和案例编号。文章页署名仅显示 Longchao。避免重复收录同一篇，原始导出包、元数据和未核对的附件留在本地。
- 更新文章目录与哈希后，用 `python3 import_feishu.py` 生成原文正文和图片，用 `python3 build.py` 生成静态站。核对本地页面后提交并推送 `main`，验证 GitHub Pages 和 `https://jczai.com/`。线上发布目录是 `/docs`。
- 模拟器场景在 `site/assets/simulator-cases.js`。当前是虚构场景，用户提供真实素材后再替换。

## 本地预览与发布

源资料在仓库旁的 `../fde-source/`，导入后的正文在 `content/original/`，图片在 `site/assets/original/`。常规构建只需要 Python 3。

```bash
python3 build.py
python3 -m http.server 4173 --directory docs
```

访问 <http://127.0.0.1:4173/> 检查页面。提交生成的 `docs/` 和源文件。GitHub Pages 从 `main` 分支的 `/docs` 发布，自定义域名由 `site/CNAME` 同步到发布目录。
