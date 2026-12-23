# 企业工单管理系统

双击「企业工单管理系统.html」体验交互，刷新后重置。请使用虚构数据。

需要保存记录时，使用 Python 3.11 及以上版本和 SQLite 3.35 及以上版本，在解压目录的虚拟环境内执行以下命令。

    python -m pip install -r requirements.txt
    python -m pytest -q
    python -m uvicorn app:app --reload

打开 http://127.0.0.1:8000/ 。数据保存在 tickets.db。接口文档在 /docs。
这是本地验收版本，未实现登录、访问控制和审计，请勿对公网开放。
