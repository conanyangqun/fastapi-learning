## 学习计划阶段0的项目

开发一个笔记/书签管理API，实现CRUD + 搜索 + 流式导出 + JWT登录。

定义数据模型。

存储用内存dict，不要提前引入SQLAlchemy。

9个接口如下：

```
POST /auth/register # 注册
POST /auth/login # 登录
GET /notes # 返回所有笔记，列表分页
POST /notes # 新建笔记
GET /notes/<note_id> # 获取某个笔记的详情
PUT /notes/<note_id> # 全量更新某个笔记
PATCH /notes/<note_id> # 部分更新某个笔记
DELETE /notes/<note_id> # 删除某个笔记
GET /notes/search?q=&tag= # 按关键词、标签搜索笔记
GET /notes/export/stream # 流式逐条导出所有笔记
POST /notes/<node_id>/archive # 用后台任务模拟后台归档
```

实现1个中间件，打印每个请求处理的时间。

验收清单：
- `/docs`下自动生成OpenAPI文档的9个接口，每个schema字段有类型和约束。
- 未带JWT访问`/notes`返回401，带有效token只能看到自己的笔记。
- 传非法数据时返回422，错误信息可定位到字段。
- `curl -N`或浏览器访问`/notes/export/stream`时，观察到笔记逐条吐出。
- 用`TestClient`编写3-5个接口测试，覆盖登录、CRUD、鉴权失败。

目的：用最小代码量探索FastAPI + Pydantic核心机制，产出为agent服务的后端骨架。不做数据库连接、前端页面、用户邮箱验证、权限角色体系、缓存、Docker打包。
