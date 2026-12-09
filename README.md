# Longchao 技术笔记

面向 FDE、企业 AI 落地和 Agent 工程的个人技术分享。线上地址为 <https://jczai.com/>。

## 编辑与预览

文章源文件放在 `content/`，公共样式和图片放在 `site/assets/`。使用 Python 3 生成静态页面，核心构建不需要第三方包。

```bash
python3 build.py
python3 -m http.server 4173 --directory docs
```

在 <http://127.0.0.1:4173/> 查看。提交生成的 `docs/` 和源文件，GitHub Pages 从 `main` 分支的 `/docs` 发布。自定义域名由 `site/CNAME` 同步到发布目录。
