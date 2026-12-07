import os
import secrets

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException

app = FastAPI()
load_dotenv()

WEBHOOK_SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET")
HOST_IP = str(os.getenv("HOST_IP"))


@app.post("/telegram/webhook")
def telegram_webhook(
    update: dict,
    token: str = Header(default="", alias="X-Telegram-Bot-Api-Secret-Token"),
):
    if not secrets.compare_digest(token.encode(), WEBHOOK_SECRET.encode()):
        raise HTTPException(status_code=403)

    print(f"Telegram update_id={update.get('update_id')}", flush=True)
    return {"ok": True}


if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host=HOST_IP,
        port=8000,
    )
