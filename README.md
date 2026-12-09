# Longchao 技术笔记

面向 FDE、企业 AI 落地和 Agent 工程的个人技术分享。线上地址为 <https://jczai.com/>。

## 编辑与预览

飞书源资料保存在项目旁边的 `fde-source/`。导入后的原文放在 `content/original/`，图片放在 `site/assets/original/`。变更资料后先按 [AGENTS.md](AGENTS.md) 核对和导入，常规构建只需要 Python 3。项目沟通模拟器的案例单独保存在 `site/assets/simulator-cases.js`。

```bash
python3 build.py
python3 -m http.server 4173 --directory docs
```

在 <http://127.0.0.1:4173/> 查看。提交生成的 `docs/` 和源文件，GitHub Pages 从 `main` 分支的 `/docs` 发布。自定义域名由 `site/CNAME` 同步到发布目录。
