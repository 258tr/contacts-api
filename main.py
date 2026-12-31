import json
import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from config import API_KEY

app = FastAPI()

DATA_FILE = "contacts.json"


class Contact(BaseModel):
    name: str
    phone: str


class AskRequest(BaseModel):
    question: str


# ---------- 数据读写 ----------

def load_contacts():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_contacts(contacts):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(contacts, f, ensure_ascii=False, indent=2)


# ---------- 接口 ----------

@app.get("/")
def read_root():
    return {"message": "通讯录 API 已启动"}


@app.get("/contacts")
def list_contacts():
    return load_contacts()


@app.post("/contacts")
def create_contact(contact: Contact):
    contacts = load_contacts()
    contacts.append(contact.model_dump())
    save_contacts(contacts)
    return {"message": f"已添加 {contact.name}"}


@app.get("/contacts/{name}")
def get_contact(name: str):
    for c in load_contacts():
        if c["name"] == name:
            return c
    raise HTTPException(status_code=404, detail="没找到这个人")


@app.delete("/contacts/{name}")
def delete_contact(name: str):
    contacts = load_contacts()
    target = None
    for c in contacts:
        if c["name"] == name:
            target = c
            break
    if target is None:
        raise HTTPException(status_code=404, detail="没找到这个人")
    contacts.remove(target)
    save_contacts(contacts)
    return {"message": f"已删除 {name}"}


# ---------- 给模型用的工具 ----------

def tool_list():
    return json.dumps(load_contacts(), ensure_ascii=False)


def tool_find(name: str):
    for c in load_contacts():
        if c["name"] == name:
            return json.dumps(c, ensure_ascii=False)
    return f"没有找到名为 {name} 的联系人"


def tool_delete(name: str):
    contacts = load_contacts()
    target = None
    for c in contacts:
        if c["name"] == name:
            target = c
            break
    if target is None:
        return f"没有找到名为 {name} 的联系人"
    contacts.remove(target)
    save_contacts(contacts)
    return f"已删除 {name}"


def tool_add(name: str, phone: str):
    contacts = load_contacts()
    contacts.append({"name": name, "phone": phone})
    save_contacts(contacts)
    return f"已添加 {name}，电话 {phone}"


def call_tool(name: str, args: dict):
    if name == "list_contacts":
        return tool_list()
    if name == "find_contact":
        return tool_find(args.get("name", ""))
    if name == "delete_contact":
        return tool_delete(args.get("name", ""))
    if name == "add_contact":
        return tool_add(args.get("name", ""), args.get("phone", ""))
    return f"未知工具: {name}"


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_contacts",
            "description": "列出通讯录里的所有联系人",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_contact",
            "description": "按姓名查找联系人",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string", "description": "联系人姓名"}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_contact",
            "description": "按姓名删除联系人",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string", "description": "要删除的联系人姓名"}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_contact",
            "description": "新增联系人",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "phone": {"type": "string"},
                },
                "required": ["name", "phone"],
            },
        },
    },
]


# ---------- AI 接口 ----------

@app.post("/ask")
def ask(req: AskRequest):
    messages = [
        {"role": "system", "content": "你是通讯录助手。需要查看或修改通讯录时，必须调用提供的工具，不要凭空编造结果。"},
        {"role": "user", "content": req.question},
    ]

    for _ in range(3):
        payload = {"model": "deepseek-chat", "messages": messages, "tools": TOOLS}
        r = requests.post(
            "https://api.deepseek.com/chat/completions",
            json=payload,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
            },
            timeout=60,
        )
        if r.status_code != 200:
            raise HTTPException(status_code=502, detail=r.text[:200])

        msg = r.json()["choices"][0]["message"]
        messages.append(msg)

        if not msg.get("tool_calls"):
            return {"answer": msg["content"]}

        for tc in msg["tool_calls"]:
            name = tc["function"]["name"]
            args = json.loads(tc["function"]["arguments"])
            result = call_tool(name, args)
            messages.append({
                "role": "tool",
                "tool_call_id": tc["id"],
                "content": result,
            })

    return {"answer": "抱歉，这个问题我没能处理完。"}