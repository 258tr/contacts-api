# 通讯录 API

一个用 FastAPI 写的通讯录管理服务，支持增删查改，并接入 DeepSeek 大模型，
通过 Function Calling 让自然语言指令能真正操作数据。

## 功能

- 联系人增 / 删 / 查（CRUD）
- JSON 文件持久化
- AI 问答接口 `/ask`：通过 Function Calling 让模型调用工具完成查询、添加、删除
- 自动生成的接口文档（`/docs`）

## 技术栈

Python 3.12 · FastAPI · Pydantic · requests · DeepSeek API

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 服务状态 |
| GET | `/contacts` | 获取全部联系人 |
| POST | `/contacts` | 新增联系人（`name`, `phone`） |
| GET | `/contacts/{name}` | 按姓名查询，不存在返回 404 |
| DELETE | `/contacts/{name}` | 按姓名删除 |
| POST | `/ask` | 自然语言指令，如 `{"question": "把张三删了"}` |

## 运行

```bash
pip install -r requirements.txt
# 设置环境变量 API_KEY 后启动
uvicorn main:app --reload