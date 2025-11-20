import asyncio
import os
from datetime import datetime
from typing import List, Optional
import psutil
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from dotenv import dotenv_values
from .models import Bot, BotProcess, BotStatus, BotLanguage
from . import schemas
from .utils import get_db, get_current_user
from .config import LOG_DIR

router = APIRouter(prefix="/api/bots", tags=["bots"])


def ensure_process_record(bot: Bot, db: Session) -> BotProcess:
    if bot.process:
        return bot.process
    process = BotProcess(bot_id=bot.id, status=BotStatus.stopped.value)
    db.add(process)
    db.commit()
    db.refresh(process)
    return process


def load_env_vars(working_dir: str) -> dict:
    env = os.environ.copy()
    env_path = os.path.join(working_dir, ".env")
    if os.path.exists(env_path):
        env.update(dotenv_values(env_path))
    return env


async def start_bot_process(bot: Bot, process: BotProcess, db: Session) -> BotProcess:
    if process.pid and psutil.pid_exists(process.pid):
        proc = psutil.Process(process.pid)
        if proc.is_running():
            raise HTTPException(status_code=400, detail="Bot already running")

    log_file_path = os.path.join(LOG_DIR, f"bot_{bot.id}.log")
    os.makedirs(LOG_DIR, exist_ok=True)
    log_file = open(log_file_path, "a", buffering=1)

    cmd: List[str]
    if bot.language == BotLanguage.python.value:
        cmd = ["python", bot.entrypoint]
    elif bot.language == BotLanguage.node.value:
        cmd = ["node", bot.entrypoint]
    else:
        raise HTTPException(status_code=400, detail="Unsupported language")

    env = load_env_vars(bot.working_dir)

    process_handle = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=bot.working_dir,
        stdout=log_file,
        stderr=log_file,
        env=env,
    )
    log_file.close()

    process.pid = process_handle.pid
    process.status = BotStatus.running.value
    process.last_started_at = datetime.utcnow()
    process.log_file_path = log_file_path
    db.commit()
    db.refresh(process)
    return process


def stop_bot_process(process: BotProcess, db: Session) -> BotProcess:
    if not process.pid:
        process.status = BotStatus.stopped.value
        process.last_stopped_at = datetime.utcnow()
        db.commit()
        db.refresh(process)
        return process

    try:
        proc = psutil.Process(process.pid)
        if proc.is_running():
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except psutil.TimeoutExpired:
                proc.kill()
    except psutil.NoSuchProcess:
        pass

    process.status = BotStatus.stopped.value
    process.last_stopped_at = datetime.utcnow()
    process.pid = None
    db.commit()
    db.refresh(process)
    return process


def read_bot_logs(log_file_path: str, lines: int = 100) -> List[str]:
    if not log_file_path or not os.path.exists(log_file_path):
        return ["No logs available yet."]
    with open(log_file_path, "r", errors="ignore") as f:
        content = f.readlines()
    return content[-lines:]


@router.get("", response_model=List[schemas.BotRead])
def list_bots(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    bots = db.query(Bot).filter(Bot.user_id == current_user.id).all()
    return bots


@router.post("", response_model=schemas.BotRead)
def create_bot(bot_in: schemas.BotCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    bot = Bot(
        user_id=current_user.id,
        name=bot_in.name,
        language=bot_in.language.value,
        entrypoint=bot_in.entrypoint,
        working_dir=bot_in.working_dir,
    )
    os.makedirs(bot_in.working_dir, exist_ok=True)
    if bot_in.token:
        env_path = os.path.join(bot_in.working_dir, ".env")
        with open(env_path, "w") as f:
            f.write(f"DISCORD_TOKEN={bot_in.token}\n")
    db.add(bot)
    db.commit()
    db.refresh(bot)
    ensure_process_record(bot, db)
    return bot


@router.get("/{bot_id}", response_model=schemas.BotRead)
def get_bot(bot_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.user_id == current_user.id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    return bot


@router.put("/{bot_id}", response_model=schemas.BotRead)
def update_bot(bot_id: int, bot_in: schemas.BotUpdate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.user_id == current_user.id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    if bot_in.name is not None:
        bot.name = bot_in.name
    if bot_in.language is not None:
        bot.language = bot_in.language.value
    if bot_in.entrypoint is not None:
        bot.entrypoint = bot_in.entrypoint
    if bot_in.working_dir is not None:
        bot.working_dir = bot_in.working_dir
    if bot_in.token is not None:
        os.makedirs(bot.working_dir, exist_ok=True)
        env_path = os.path.join(bot.working_dir, ".env")
        with open(env_path, "w") as f:
            f.write(f"DISCORD_TOKEN={bot_in.token}\n")
    db.commit()
    db.refresh(bot)
    return bot


@router.delete("/{bot_id}")
def delete_bot(bot_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.user_id == current_user.id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    if bot.process:
        stop_bot_process(bot.process, db)
    db.delete(bot)
    db.commit()
    return {"detail": "Bot deleted"}


@router.post("/{bot_id}/start")
async def start_bot(bot_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.user_id == current_user.id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    process = ensure_process_record(bot, db)
    process = await start_bot_process(bot, process, db)
    return {"status": process.status, "pid": process.pid}


@router.post("/{bot_id}/stop")
def stop_bot(bot_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.user_id == current_user.id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    process = ensure_process_record(bot, db)
    process = stop_bot_process(process, db)
    return {"status": process.status}


@router.post("/{bot_id}/restart")
async def restart_bot(bot_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.user_id == current_user.id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    process = ensure_process_record(bot, db)
    process = stop_bot_process(process, db)
    process = await start_bot_process(bot, process, db)
    return {"status": process.status, "pid": process.pid}


@router.get("/{bot_id}/status")
def bot_status(bot_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.user_id == current_user.id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    process = ensure_process_record(bot, db)
    running = False
    if process.pid and psutil.pid_exists(process.pid):
        proc = psutil.Process(process.pid)
        running = proc.is_running()
    if not running:
        process.status = BotStatus.stopped.value
        db.commit()
        db.refresh(process)
    return {"status": process.status, "pid": process.pid}


@router.get("/{bot_id}/logs")
def bot_logs(bot_id: int, lines: int = 100, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    bot = db.query(Bot).filter(Bot.id == bot_id, Bot.user_id == current_user.id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    process = ensure_process_record(bot, db)
    log_lines = read_bot_logs(process.log_file_path, lines)
    return {"log": "".join(log_lines)}
