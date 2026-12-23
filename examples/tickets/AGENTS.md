# 工单系统开发约定

本地开发与验收环境。后端用 FastAPI 和 SQLite，页面使用原生 HTML 和 JavaScript。
- app.py 负责校验输入和写库。SQL 使用参数绑定。
- 工单状态只有待处理、处理中、已解决。解决时必须填写处理结果。
- 页面用 textContent 显示工单内容。不要把用户输入拼进 HTML。
- 测试用临时数据库，不读写使用者的 tickets.db。
- 每次改动运行 python -m pytest -q，说明改了哪些文件和未验证的路径。
