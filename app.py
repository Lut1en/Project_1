import os
import secrets
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException

app = FastAPI()
load_dotenv()

webhook_secret = os.getenv('TELEGRAM_WEBHOOK_SECRET')


@app.post("/telegram/webhook")
def telegram_webhook(
    update: dict,
    token: str = Header(default="", alias="X-Telegram-Bot-Api-Secret-Token"),
):
    if not secrets.compare_digest(token.encode(), webhook_secret.encode()):
        raise HTTPException(status_code=403)

    print(f"Telegram update_id={update.get('update_id')}", flush=True)
    return {"ok": True}
