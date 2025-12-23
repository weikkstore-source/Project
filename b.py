import asyncio
import random
import logging
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Union

import aiosqlite
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandObject
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

load_dotenv()

API_TOKEN = os.getenv("BOT_TOKEN", "8296669778:AAHUMuHM9zNcbWexhFEUiQ9agNHiUFRT5rI")
ADMIN_ID = int(os.getenv("ADMIN_ID", "595041765"))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('casino_bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

CASES = {
    "case_basic": {
        "name": "🎁  кейс",
        "price": 1000,
        "rewards": [
            {"type": "gold", "amount": 500, "chance": 40.0, "name": "1"},
            {"type": "gold", "amount": 1000, "chance": 30.0, "name": "2"},
            {"type": "gold", "amount": 2000, "chance": 20.0, "name": "3"},
            {"type": "gold", "amount": 5000, "chance": 9.5, "name": "4"},
            {"type": "skin", "amount": 10000, "chance": 0.5, "name": "5", "skin_name": "★ 6"}
        ]
    },
    "case_premium": {
        "name": "💎 Премиум кейс",
        "price": 5000,
        "rewards": [
            {"type": "gold", "amount": 1000, "chance": 30.0, "name": "Малый приз"},
            {"type": "gold", "amount": 5000, "chance": 25.0, "name": "Средний приз"},
            {"type": "gold", "amount": 10000, "chance": 20.0, "name": "Крупный приз"},
            {"type": "gold", "amount": 25000, "chance": 15.0, "name": "Большой приз"},
            {"type": "gold", "amount": 50000, "chance": 9.0, "name": "Мега джекпот"},
            {"type": "skin", "amount": 100000, "chance": 0.5, "name": "Легендарный скин", "skin_name": "★ 1231231"},
            {"type": "skin", "amount": 50000, "chance": 0.5, "name": "Эпический скин", "skin_name": "★ 123123123"}
        ]
    },
    "case_mega": {
        "name": "🔥 Мега кейс",
        "price": 10000,
        "rewards": [
            {"type": "gold", "amount": 5000, "chance": 25.0, "name": "7"},
            {"type": "gold", "amount": 15000, "chance": 20.0, "name": "8"},
            {"type": "gold", "amount": 30000, "chance": 15.0, "name": "9"},
            {"type": "gold", "amount": 75000, "chance": 10.0, "name": "11"},
            {"type": "gold", "amount": 150000, "chance": 8.0, "name": "М111"},
            {"type": "skin", "amount": 250000, "chance": 0.3, "name": "1111", "skin_name": "★ D123e"},
            {"type": "skin", "amount": 150000, "chance": 0.5, "name": "11111", "skin_name": "★ 123"},
            {"type": "skin", "amount": 100000, "chance": 0.7, "name": "111123", "skin_name": "★ 123"},
            {"type": "skin", "amount": 75000, "chance": 0.5, "name": "23н", "skin_name": "★ 123t"}
        ]
    }
}

SLOT_SYMBOLS = ['🍒', '🍋', '🍊', '🍉', '🔔', '⭐', '7️⃣']
SLOT_PAYTABLE = {
    ('7️⃣', '7️⃣', '7️⃣'): 150,
    ('🔔', '🔔', '🔔'): 25,
    ('⭐', '⭐', '⭐'): 25,
    ('🍉', '🍉', '🍉'): 25,
    ('🍊', '🍊', '🍊'): 25,
    ('🍋', '🍋', '🍋'): 25,
    ('🍒', '🍒', '🍒'): 25,
}

class DiceStates(StatesGroup):
    waiting_for_bet = State()
    waiting_for_dice_count = State()

class SlotStates(StatesGroup):
    waiting_for_bet = State()

class GoldDepositStates(StatesGroup):
    waiting_for_amount = State()
    waiting_for_skin_info = State()

class CardDepositStates(StatesGroup):
    waiting_for_screenshot = State()

class StarsDepositStates(StatesGroup):
    waiting_for_screenshot = State()

class WithdrawStates(StatesGroup):
    waiting_for_amount = State()
    waiting_for_skin_info = State()

class CaseStates(StatesGroup):
    waiting_for_case = State()

DB_PATH = "casino.db"

async def init_db():
    """Инициализация базы данных"""
    async with aiosqlite.connect(DB_PATH) as db:
                await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            balance INTEGER DEFAULT 5000,
            join_date TEXT,
            total_deposited INTEGER DEFAULT 0,
            referral_code TEXT,
            has_30k_achievement INTEGER DEFAULT 0,
            total_games INTEGER DEFAULT 0,
            total_bet_amount INTEGER DEFAULT 0,
            last_active TEXT,
            is_banned INTEGER DEFAULT 0,
            cases_opened INTEGER DEFAULT 0,
            total_case_winnings INTEGER DEFAULT 0
        )
        """)
        
                await db.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            room_id INTEGER PRIMARY KEY AUTOINCREMENT,
            player1 INTEGER,
            player2 INTEGER,
            bet INTEGER,
            dice_count INTEGER,
            status TEXT DEFAULT 'waiting',
            winner INTEGER,
            created_at TEXT,
            completed_at TEXT
        )
        """)
        
                await db.execute("""
        CREATE TABLE IF NOT EXISTS referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referred_id INTEGER,
            referrer_id INTEGER,
            reward_claimed INTEGER DEFAULT 0,
            created_at TEXT
        )
        """)
        
                await db.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount INTEGER,
            reason TEXT,
            transaction_type TEXT,
            timestamp TEXT
        )
        """)
        
                await db.execute("""
        CREATE TABLE IF NOT EXISTS gold_deposit_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount INTEGER,
            skin_info TEXT,
            skin_screenshot TEXT,
            status TEXT DEFAULT 'pending',
            admin_response TEXT,
            admin_skin_screenshot TEXT,
            created_at TEXT,
            resolved_at TEXT
        )
        """)
        
                await db.execute("""
        CREATE TABLE IF NOT EXISTS withdraw_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount INTEGER,
            skin_info TEXT,
            status TEXT DEFAULT 'pending',
            admin_response TEXT,
            created_at TEXT,
            resolved_at TEXT
        )
        """)
        
                await db.execute("""
        CREATE TABLE IF NOT EXISTS card_deposit_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            screenshot_id TEXT,
            status TEXT DEFAULT 'pending',
            admin_response TEXT,
            created_at TEXT,
            resolved_at TEXT
        )
        """)
        
                await db.execute("""
        CREATE TABLE IF NOT EXISTS stars_deposit_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            screenshot_id TEXT,
            status TEXT DEFAULT 'pending',
            admin_response TEXT,
            created_at TEXT,
            resolved_at TEXT
        )
        """)
        
                await db.execute("""
        CREATE TABLE IF NOT EXISTS game_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            game_type TEXT,
            bet_amount INTEGER,
            win_amount INTEGER,
            result TEXT,
            timestamp TEXT
        )
        """)
        
                await db.execute("""
        CREATE TABLE IF NOT EXISTS case_openings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            case_type TEXT,
            case_name TEXT,
            reward_type TEXT,
            reward_amount INTEGER,
            reward_name TEXT,
            skin_name TEXT,
            timestamp TEXT
        )
        """)
        
        await db.commit()
        logger.info("✅ База данных инициализирована")

async def safe_send_message(chat_id: int, text: str, **kwargs) -> bool:
    """Безопасная отправка сообщения"""
    try:
        await bot.send_message(chat_id=chat_id, text=text, **kwargs)
        return True
    except Exception as e:
        logger.error(f"Не удалось отправить сообщение пользователю {chat_id}: {e}")
        return False

async def update_user_last_active(user_id: int):
    """Обновление времени последней активности"""
    async with aiosqlite.connect(DB_PATH) as db:
        last_active = datetime.now().isoformat()
        await db.execute(
            "UPDATE users SET last_active = ? WHERE user_id = ?",
            (last_active, user_id)
        )
        await db.commit()

async def is_user_banned(user_id: int) -> bool:
    """Проверка, забанен ли пользователь"""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT is_banned FROM users WHERE user_id = ?",
            (user_id,)
        )
        row = await cursor.fetchone()
        return bool(row and row[0] == 1) if row else False

async def get_or_create_user(user_id: int, username: str = None) -> Dict:
    """Получение или создание пользователя"""
    await update_user_last_active(user_id)
    
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        
        if not row:
            referral_code = f"REF{user_id}{random.randint(1000, 9999)}"
            join_date = datetime.now().isoformat()
            last_active = datetime.now().isoformat()
            
            await db.execute(
                """INSERT INTO users(user_id, username, balance, join_date, 
                referral_code, total_games, total_bet_amount, last_active, cases_opened, total_case_winnings) 
                VALUES (?, ?, 5000, ?, ?, 0, 0, ?, 0, 0)""",
                (user_id, username, join_date, referral_code, last_active)
            )
            await db.commit()
            
            return {
                "user_id": user_id,
                "username": username,
                "balance": 5000,
                "referral_code": referral_code,
                "has_30k_achievement": 0,
                "total_games": 0,
                "total_bet_amount": 0,
                "last_active": last_active,
                "is_banned": 0,
                "cases_opened": 0,
                "total_case_winnings": 0
            }
        else:
            columns = ["user_id", "username", "balance", "join_date", "total_deposited", 
                      "referral_code", "has_30k_achievement", "total_games", "total_bet_amount",
                      "last_active", "is_banned", "cases_opened", "total_case_winnings"]
            
            result = {}
            for i, col in enumerate(columns):
                if i < len(row):
                    result[col] = row[i]
                else:
                    if col == "last_active":
                        result[col] = datetime.now().isoformat()
                    elif col == "is_banned":
                        result[col] = 0
                    elif col == "cases_opened":
                        result[col] = 0
                    elif col == "total_case_winnings":
                        result[col] = 0
                    else:
                        result[col] = None
            
            return result

async def update_user_balance(user_id: int, amount: int, reason: str = "Игра", 
                             transaction_type: str = "game") -> int:
    """Обновление баланса пользователя"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("BEGIN")
        
        try:
            cursor = await db.execute(
                "SELECT balance FROM users WHERE user_id = ?",
                (user_id,)
            )
            row = await cursor.fetchone()
            
            if not row:
                await db.rollback()
                return 0
            
            current_balance = row[0]
            new_balance = current_balance + amount
            
            if new_balance < 0:
                await db.rollback()
                return current_balance
            
            await db.execute(
                "UPDATE users SET balance = ? WHERE user_id = ?",
                (new_balance, user_id)
            )
            
            if new_balance >= 30000:
                await db.execute(
                    "UPDATE users SET has_30k_achievement = 1 WHERE user_id = ?",
                    (user_id,)
                )
            
            timestamp = datetime.now().isoformat()
            await db.execute(
                """INSERT INTO transactions(user_id, amount, reason, 
                transaction_type, timestamp) VALUES (?, ?, ?, ?, ?)""",
                (user_id, amount, reason, transaction_type, timestamp)
            )
            
            if amount > 0 and transaction_type == 'deposit':
                await db.execute(
                    """UPDATE users SET total_deposited = total_deposited + ? 
                    WHERE user_id = ?""",
                    (amount, user_id)
                )
            
            await db.commit()
            return new_balance
            
        except Exception as e:
            await db.rollback()
            logger.error(f"Ошибка обновления баланса для {user_id}: {e}")
            return 0

async def increment_user_game_stats(user_id: int, bet_amount: int):
    """Увеличение статистики игр"""
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute(
                """UPDATE users SET total_games = total_games + 1, 
                total_bet_amount = total_bet_amount + ? WHERE user_id = ?""",
                (bet_amount, user_id)
            )
            await db.commit()
        except Exception as e:
            logger.error(f"Ошибка обновления статистики для {user_id}: {e}")

async def increment_cases_opened(user_id: int, amount: int):
    """Увеличение счетчика открытых кейсов и суммы выигрышей"""
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute(
                """UPDATE users SET cases_opened = cases_opened + 1, 
                total_case_winnings = total_case_winnings + ? WHERE user_id = ?""",
                (amount, user_id)
            )
            await db.commit()
        except Exception as e:
            logger.error(f"Ошибка обновления статистики кейсов для {user_id}: {e}")

async def log_game_session(user_id: int, game_type: str, bet_amount: int, 
                          win_amount: int, result: str):
    """Логирование игровой сессии"""
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            timestamp = datetime.now().isoformat()
            await db.execute(
                """INSERT INTO game_sessions(user_id, game_type, bet_amount, 
                win_amount, result, timestamp) VALUES (?, ?, ?, ?, ?, ?)""",
                (user_id, game_type, bet_amount, win_amount, result, timestamp)
            )
            await db.commit()
        except Exception as e:
            logger.error(f"Ошибка логирования игровой сессии для {user_id}: {e}")

async def log_case_opening(user_id: int, case_type: str, case_name: str, 
                          reward_type: str, reward_amount: int, reward_name: str, skin_name: str = None):
    """Логирование открытия кейса"""
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            timestamp = datetime.now().isoformat()
            await db.execute(
                """INSERT INTO case_openings(user_id, case_type, case_name, 
                reward_type, reward_amount, reward_name, skin_name, timestamp) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (user_id, case_type, case_name, reward_type, reward_amount, reward_name, skin_name, timestamp)
            )
            await db.commit()
        except Exception as e:
            logger.error(f"Ошибка логирования открытия кейса для {user_id}: {e}")

def get_case_reward(case_type: str) -> Dict:
    """Получение случайной награды из кейса с учетом вероятностей"""
    case = CASES[case_type]
    
        weighted_rewards = []
    for reward in case["rewards"]:
                weight = int(reward["chance"] * 100)
        weighted_rewards.extend([reward] * weight)
    
        if not weighted_rewards:
        return {
            "type": case["rewards"][0]["type"],
            "amount": case["rewards"][0]["amount"],
            "name": case["rewards"][0]["name"],
            "case_name": case["name"],
            "case_type": case_type,
            "skin_name": case["rewards"][0].get("skin_name")
        }
    
        selected_reward = random.choice(weighted_rewards)
    
    return {
        "type": selected_reward["type"],
        "amount": selected_reward["amount"],
        "name": selected_reward["name"],
        "case_name": case["name"],
        "case_type": case_type,
        "skin_name": selected_reward.get("skin_name")
    }

async def create_room(player1: int, bet: int, dice_count: int) -> int:
    """Создание игровой комнаты"""
    async with aiosqlite.connect(DB_PATH) as db:
        created_at = datetime.now().isoformat()
        cursor = await db.execute(
            """INSERT INTO rooms(player1, player2, bet, dice_count, 
            status, created_at) VALUES (?, NULL, ?, ?, 'waiting', ?)""",
            (player1, bet, dice_count, created_at)
        )
        await db.commit()
        return cursor.lastrowid

async def get_room(room_id: int) -> Optional[Dict]:
    """Получение комнаты по ID"""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT * FROM rooms WHERE room_id = ?", (room_id,))
        row = await cursor.fetchone()
        
        if row:
            columns = ["room_id", "player1", "player2", "bet", "dice_count", 
                      "status", "winner", "created_at", "completed_at"]
            
            result = {}
            for i, col in enumerate(columns):
                if i < len(row):
                    result[col] = row[i]
                else:
                    result[col] = None
            
            return result
        return None

async def safe_get_room(room_id: int) -> Optional[Dict]:
    """Безопасное получение комнаты"""
    try:
        room = await get_room(room_id)
        if not room:
            return None
        
        if room['status'] in ['completed', 'cancelled']:
            return None
        
        return room
    except Exception as e:
        logger.error(f"Ошибка получения комнаты {room_id}: {e}")
        return None

async def join_room(room_id: int, player2: int) -> tuple:
    """Подключение к комнате"""
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            cursor = await db.execute(
                """SELECT * FROM rooms WHERE room_id = ? 
                AND player2 IS NULL AND status = 'waiting'""",
                (room_id,)
            )
            room = await cursor.fetchone()
            
            if not room:
                return False, "Комната не найдена или уже занята"
            
            cursor = await db.execute(
                "SELECT balance FROM users WHERE user_id = ?",
                (player2,)
            )
            user = await cursor.fetchone()
            
            if not user:
                return False, "Пользователь не найден"
            
            if user[0] < room[3]:
                return False, "Недостаточно средств для ставки"
            
            await db.execute(
                "UPDATE rooms SET player2 = ?, status = 'ready' WHERE room_id = ?",
                (player2, room_id)
            )
            
            await db.commit()
            return True, "Успешно подключились к комнате"
            
        except Exception as e:
            logger.error(f"Ошибка при подключении к комнате: {e}")
            return False, "Ошибка подключения к комнате"

async def update_room_status(room_id: int, status: str):
    """Обновление статуса комнаты"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE rooms SET status = ? WHERE room_id = ?",
            (status, room_id)
        )
        await db.commit()

async def delete_room(room_id: int):
    """Удаление комнаты"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM rooms WHERE room_id = ?", (room_id,))
        await db.commit()

async def create_gold_deposit_request(user_id: int, amount: int, skin_info: str = None) -> int:
    """Создание заявки на пополнение голдой"""
    async with aiosqlite.connect(DB_PATH) as db:
        created_at = datetime.now().isoformat()
        cursor = await db.execute(
            """INSERT INTO gold_deposit_requests(user_id, amount, skin_info, 
            status, created_at) VALUES (?, ?, ?, 'pending', ?)""",
            (user_id, amount, skin_info, created_at)
        )
        await db.commit()
        return cursor.lastrowid

async def create_withdraw_request(user_id: int, amount: int, skin_info: str = None) -> int:
    """Создание заявки на вывод"""
    async with aiosqlite.connect(DB_PATH) as db:
        created_at = datetime.now().isoformat()
        cursor = await db.execute(
            """INSERT INTO withdraw_requests(user_id, amount, skin_info, 
            status, created_at) VALUES (?, ?, ?, 'pending', ?)""",
            (user_id, amount, skin_info, created_at)
        )
        await db.commit()
        return cursor.lastrowid

async def get_withdraw_requests(status: str = "pending") -> List[Dict]:
    """Получение заявок на вывод"""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT * FROM withdraw_requests WHERE status = ? ORDER BY created_at DESC",
            (status,)
        )
        rows = await cursor.fetchall()
        
        requests = []
        for row in rows:
            requests.append({
                "id": row[0],
                "user_id": row[1],
                "amount": row[2],
                "skin_info": row[3],
                "status": row[4],
                "admin_response": row[5],
                "created_at": row[6],
                "resolved_at": row[7]
            })
        
        return requests

async def update_withdraw_request(request_id: int, status: str, admin_response: str = None):
    """Обновление заявки на вывод"""
    async with aiosqlite.connect(DB_PATH) as db:
        resolved_at = datetime.now().isoformat()
        await db.execute(
            """UPDATE withdraw_requests SET status = ?, admin_response = ?, 
            resolved_at = ? WHERE id = ?""",
            (status, admin_response, resolved_at, request_id)
        )
        await db.commit()

async def get_top_deposits(time_period: str = "day") -> List[Dict]:
    """Получение топа по пополнениям"""
    async with aiosqlite.connect(DB_PATH) as db:
        now = datetime.now()
        
        if time_period == "day":
            start_date = (now - timedelta(days=1)).isoformat()
        elif time_period == "week":
            start_date = (now - timedelta(weeks=1)).isoformat()
        elif time_period == "month":
            start_date = (now - timedelta(days=30)).isoformat()
        else:
            start_date = (now - timedelta(days=1)).isoformat()
        
        query = """
        SELECT u.user_id, u.username, COALESCE(SUM(t.amount), 0) as total_deposit
        FROM users u
        LEFT JOIN transactions t ON u.user_id = t.user_id 
            AND t.transaction_type = 'deposit' 
            AND t.timestamp >= ?
            AND t.amount > 0
        GROUP BY u.user_id
        HAVING total_deposit > 0
        ORDER BY total_deposit DESC
        LIMIT 10
        """
        
        cursor = await db.execute(query, (start_date,))
        rows = await cursor.fetchall()
        
        top_list = []
        for i, row in enumerate(rows, 1):
            username = f"@{row[1]}" if row[1] else f"Игрок {row[0]}"
            top_list.append({
                "rank": i,
                "user_id": row[0],
                "username": username,
                "total_deposit": row[2] or 0
            })
        
        return top_list

async def get_top_games_volume(time_period: str = "day") -> Dict:
    """Получение топа по играм"""
    async with aiosqlite.connect(DB_PATH) as db:
        now = datetime.now()
        
        if time_period == "day":
            start_date = (now - timedelta(days=1)).isoformat()
        elif time_period == "week":
            start_date = (now - timedelta(weeks=1)).isoformat()
        elif time_period == "month":
            start_date = (now - timedelta(days=30)).isoformat()
        else:
            start_date = (now - timedelta(days=1)).isoformat()
        
                query_games_count = """
        SELECT u.user_id, u.username, COUNT(gs.id) as games_count
        FROM users u
        JOIN game_sessions gs ON u.user_id = gs.user_id
        WHERE gs.timestamp >= ?
        GROUP BY u.user_id
        ORDER BY games_count DESC
        LIMIT 10
        """
        
        cursor = await db.execute(query_games_count, (start_date,))
        rows_count = await cursor.fetchall()
        
                query_bet_amount = """
        SELECT u.user_id, u.username, COALESCE(SUM(gs.bet_amount), 0) as total_bet
        FROM users u
        JOIN game_sessions gs ON u.user_id = gs.user_id
        WHERE gs.timestamp >= ?
        GROUP BY u.user_id
        HAVING total_bet > 0
        ORDER BY total_bet DESC
        LIMIT 10
        """
        
        cursor = await db.execute(query_bet_amount, (start_date,))
        rows_amount = await cursor.fetchall()
        
        games_count_list = []
        for i, row in enumerate(rows_count, 1):
            username = f"@{row[1]}" if row[1] else f"Игрок {row[0]}"
            games_count_list.append({
                "rank": i,
                "user_id": row[0],
                "username": username,
                "games_count": row[2]
            })
        
        bet_amount_list = []
        for i, row in enumerate(rows_amount, 1):
            username = f"@{row[1]}" if row[1] else f"Игрок {row[0]}"
            bet_amount_list.append({
                "rank": i,
                "user_id": row[0],
                "username": username,
                "total_bet": row[2]
            })
        
        return {
            "by_games_count": games_count_list,
            "by_bet_amount": bet_amount_list
        }

def main_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton(text="🎲 Играть в кости (PvP)", callback_data="play_dice")],
        [InlineKeyboardButton(text="🎰 Играть в слоты 777", callback_data="play_slots")],
        [InlineKeyboardButton(text="🎁 Открыть кейсы", callback_data="cases_menu")],
        [InlineKeyboardButton(text="💰 Пополнить баланс", callback_data="deposit_menu"),
         InlineKeyboardButton(text="💸 Вывести средства", callback_data="withdraw_menu")],
        [InlineKeyboardButton(text="🏆 Топы", callback_data="top_menu")],
        [InlineKeyboardButton(text="💎 Мой баланс", callback_data="my_balance"),
         InlineKeyboardButton(text="👥 Рефералы", callback_data="referrals")],
        [InlineKeyboardButton(text="ℹ️ Помощь", callback_data="help")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def deposit_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton(text="🌐 Картой", callback_data="deposit_card")],
        [InlineKeyboardButton(text="⭐️ Звездами", callback_data="deposit_stars")],
        [InlineKeyboardButton(text="🎮 Голдой (скины)", callback_data="deposit_gold")],
        [InlineKeyboardButton(text="📱 СБП", callback_data="deposit_sbp")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def withdraw_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton(text="🎮 Вывод голдой", callback_data="withdraw_gold")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def withdraw_amount_keyboard():
    keyboard = [
        [InlineKeyboardButton(text="2500 G", callback_data="withdraw_amount_2500"),
         InlineKeyboardButton(text="3500 G", callback_data="withdraw_amount_3500")],
        [InlineKeyboardButton(text="5500 G", callback_data="withdraw_amount_5500"),
         InlineKeyboardButton(text="10000 G", callback_data="withdraw_amount_10000")],
        [InlineKeyboardButton(text="Другая сумма", callback_data="withdraw_amount_custom")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="withdraw_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def gold_deposit_amount_keyboard():
    keyboard = [
        [InlineKeyboardButton(text="2500 G", callback_data="gold_amount_2500"),
         InlineKeyboardButton(text="3500 G", callback_data="gold_amount_3500")],
        [InlineKeyboardButton(text="5500 G", callback_data="gold_amount_5500"),
         InlineKeyboardButton(text="10000 G", callback_data="gold_amount_10000")],
        [InlineKeyboardButton(text="Другая сумма", callback_data="gold_amount_custom")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="deposit_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def top_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton(text="📊 Топ пополнений", callback_data="top_deposits")],
        [InlineKeyboardButton(text="🎮 Топ по играм", callback_data="top_games")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def top_period_keyboard(top_type: str):
    keyboard = [
        [InlineKeyboardButton(text="📅 За день", callback_data=f"{top_type}_day")],
        [InlineKeyboardButton(text="📅 За неделю", callback_data=f"{top_type}_week")],
        [InlineKeyboardButton(text="📅 За месяц", callback_data=f"{top_type}_month")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="top_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def slot_bet_keyboard():
    """Клавиатура для выбора ставки в слотах"""
    keyboard = [
        [InlineKeyboardButton(text="2500 G", callback_data="slot_bet_2500"),
         InlineKeyboardButton(text="3500 G", callback_data="slot_bet_3500")],
        [InlineKeyboardButton(text="5500 G", callback_data="slot_bet_5500"),
         InlineKeyboardButton(text="10000 G", callback_data="slot_bet_10000")],
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def cases_menu_keyboard():
    """Клавиатура для выбора кейса"""
    keyboard = [
        [InlineKeyboardButton(text=CASES["case_basic"]["name"] + f" - {CASES['case_basic']['price']} G", callback_data="open_case_basic")],
        [InlineKeyboardButton(text=CASES["case_premium"]["name"] + f" - {CASES['case_premium']['price']} G", callback_data="open_case_premium")],
        [InlineKeyboardButton(text=CASES["case_mega"]["name"] + f" - {CASES['case_mega']['price']} G", callback_data="open_case_mega")],
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def case_confirm_keyboard(case_type: str):
    """Клавиатура подтверждения открытия кейса"""
    keyboard = [
        [InlineKeyboardButton(text="✅ Открыть", callback_data=f"confirm_case_{case_type}")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cases_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def after_case_keyboard():
    """Клавиатура после открытия кейса"""
    keyboard = [
        [InlineKeyboardButton(text="🎁 Открыть ещё", callback_data="cases_menu"),
         InlineKeyboardButton(text="📋 Главное меню", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def lobby_keyboard(room_id: int):
    keyboard = [
        [InlineKeyboardButton(text="👀 Проверить подключение", callback_data=f"check_{room_id}")],
        [InlineKeyboardButton(text="❌ Отменить комнату", callback_data=f"cancel_{room_id}")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def ready_keyboard(room_id: int):
    keyboard = [
        [InlineKeyboardButton(text="✅ Я готов начать!", callback_data=f"start_{room_id}")],
        [InlineKeyboardButton(text="❌ Покинуть комнату", callback_data=f"leave_{room_id}")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def after_game_keyboard():
    keyboard = [
        [InlineKeyboardButton(text="🔄 Играть ещё", callback_data="play_dice"),
         InlineKeyboardButton(text="📋 Главное меню", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def sbp_keyboard():
    keyboard = [
        [InlineKeyboardButton(text="✅ Связаться с админом", url="https://t.me/Lepetovskiy")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="deposit_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def back_to_main_keyboard():
    keyboard = [
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

storage = MemoryStorage()
bot = Bot(token=API_TOKEN)
dp = Dispatcher(storage=storage)

@dp.message(Command("start"))
async def cmd_start(message: types.Message, command: CommandObject = None):
    """Обработка команды /start"""
    if await is_user_banned(message.from_user.id):
        await message.answer("❌ Вы заблокированы в этом боте.")
        return
    
    user = await get_or_create_user(message.from_user.id, message.from_user.username)
    
        if command and command.args:
        args = command.args
        
                if args.startswith("room_"):
            try:
                room_id = int(args[5:])
                await handle_room_join(message, room_id)
                return
            except ValueError:
                pass
    
    text = (f"👋 Привет, {message.from_user.full_name}!\n"
            f"💰 Баланс: {user['balance']} G.\n"
            f"🎮 Игр сыграно: {user['total_games']}\n"
            f"🎁 Кейсов открыто: {user['cases_opened']}\n"
            f"💎 Выиграно в кейсах: {user['total_case_winnings']} G\n\n"
            "Используй кнопки ниже:")
    await message.answer(text, reply_markup=main_menu_keyboard())
    logger.info(f"Пользователь {message.from_user.id} запустил бота")

async def handle_room_join(message: types.Message, room_id: int):
    """Обработка подключения к комнате"""
    user_id = message.from_user.id
    room = await safe_get_room(room_id)
    
    if not room:
        await message.answer("❌ Комната не найдена или уже удалена.")
        return
    
    if user_id == room['player1']:
        await message.answer("⚠️ Вы создатель этой комнаты. Ожидайте второго игрока.")
        return
    
    user_data = await get_or_create_user(user_id, message.from_user.username)
    if user_data['balance'] < room['bet']:
        await message.answer(
            f"❌ Недостаточно G для входа в комнату.\n"
            f"Требуется: {room['bet']} G\n"
            f"Ваш баланс: {user_data['balance']} G"
        )
        return
    
    success, msg = await join_room(room_id, user_id)
    
    if success:
        try:
            await bot.send_message(
                room['player1'],
                f"🎉 Игрок @{message.from_user.username or 'Аноним'} подключился к комнате                 f"Ждём подтверждения готовности от обоих игроков.",
                reply_markup=ready_keyboard(room_id)
            )
        except Exception as e:
            logger.error(f"Не удалось уведомить создателя комнаты: {e}")
        
        await message.answer(
            f"✅ Вы подключились к комнате             f"• Ставка: {room['bet']} G\n"
            f"• Кубиков: {room['dice_count']}\n\n"
            f"Ожидаем подтверждения готовности от создателя комната.",
            reply_markup=ready_keyboard(room_id)
        )
        logger.info(f"Пользователь {user_id} подключился к комнате {room_id}")
    else:
        await message.answer(f"❌ {msg}")

@dp.callback_query(F.data == "play_dice")
async def process_play_dice(callback: types.CallbackQuery, state: FSMContext):
    """Начало игры в кости"""
    user = await get_or_create_user(callback.from_user.id)
    if user['balance'] <= 0:
        await callback.message.answer("❌ Недостаточно G. Начни заново: /start")
        await callback.answer()
        return
    
    await callback.message.answer(
        f"🎲 *Игра в кости (PvP)*\n"
        f"💰 Твой баланс: {user['balance']} G.\n"
        f"Введи сумму ставки (целое число):",
        parse_mode="Markdown"
    )
    await state.set_state(DiceStates.waiting_for_bet)
    await callback.answer()

@dp.message(DiceStates.waiting_for_bet)
async def process_dice_bet(message: types.Message, state: FSMContext):
    """Обработка ставки в костях"""
    try:
        bet = int(message.text)
        user = await get_or_create_user(message.from_user.id)
        
        if bet <= 0:
            await message.answer("❌ Ставка должна быть положительной. Попробуй снова:")
            return
        if bet > user['balance']:
            await message.answer(f"❌ Недостаточно G. Баланс: {user['balance']}. Введи меньше:")
            return
        
        await state.update_data(bet=bet)
        await message.answer(f"✅ Ставка {bet} G принята.\nСколько кубиков бросаем? (1-5):")
        await state.set_state(DiceStates.waiting_for_dice_count)
        
    except ValueError:
        await message.answer("❌ Введи целое число:")

@dp.message(DiceStates.waiting_for_dice_count)
async def process_dice_count(message: types.Message, state: FSMContext):
    """Обработка количества кубиков"""
    try:
        dice_count = int(message.text)
        if dice_count < 1 or dice_count > 5:
            await message.answer("❌ Должно быть от 1 до 5 кубиков. Введи снова:")
            return
        
        state_data = await state.get_data()
        bet = state_data['bet']
        user_id = message.from_user.id
        
        room_id = await create_room(user_id, bet, dice_count)
        await state.clear()
        
        user = await get_or_create_user(user_id, message.from_user.username)
        username = f"@{user['username']}" if user['username'] else "Игрок"
        
        room_info = (
            f"🎮 *Комната             f"• Создатель: {username}\n"
            f"• Ставка: {bet} G\n"
            f"• Кубиков: {dice_count}\n"
            f"• Ожидаем второго игрока...\n\n"
            f"*Пригласи друга:*\n"
            f"`https://t.me/{(await bot.get_me()).username}?start=room_{room_id}`\n\n"
            f"Или отправь эту ссылку другу!"
        )
        
        await message.answer(room_info, 
                           parse_mode="Markdown",
                           reply_markup=lobby_keyboard(room_id))
        
    except ValueError:
        await message.answer("❌ Введи целое число от 1 до 5:")

@dp.callback_query(F.data.startswith("check_"))
async def check_room_status(callback: types.CallbackQuery):
    """Проверка статуса комнаты"""
    try:
        room_id = int(callback.data.split("_")[1])
        room = await safe_get_room(room_id)
        
        if not room:
            await callback.answer("❌ Комната не найдена или уже удалена.")
            return
        
        if callback.from_user.id != room['player1']:
            await callback.answer("❌ Ты не создатель комнаты.")
            return
        
        if room['player2']:
            player2_data = await get_or_create_user(room['player2'])
            player2_name = f"@{player2_data['username']}" if player2_data['username'] else "Игрок"
            
            status_text = "✅ Второй игрок подключен!"
            if room['status'] == 'starting':
                status_text = "🔄 Игра запускается..."
            elif room['status'] == 'playing':
                status_text = "🎮 Игра уже началась!"
            
            await callback.message.answer(
                f"{status_text}\n"
                f"• Игрок: {player2_name}\n"
                f"• Статус: {room['status']}\n\n"
                f"{'Нажмите кнопку ⬆️ чтобы начать игру!' if room['status'] == 'ready' else 'Ожидайте результатов...'}",
                reply_markup=ready_keyboard(room_id) if room['status'] == 'ready' else None
            )
        else:
            await callback.message.answer(
                f"🕐 Комната                 f"Статус: {room['status']}\n\n"
                f"Ссылка для приглашения:\n"
                f"`https://t.me/{(await bot.get_me()).username}?start=room_{room_id}`",
                parse_mode="Markdown"
            )
        
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Ошибка в check_room_status: {e}")
        await callback.answer("❌ Ошибка проверки комнаты")

@dp.callback_query(F.data.startswith("start_"))
async def start_game(callback: types.CallbackQuery):
    """Начало игры в комнате"""
    try:
        room_id = int(callback.data.split("_")[1])
        room = await get_room(room_id)
        
        if not room:
            await callback.answer("❌ Комната не найдена.")
            return
        
        user_id = callback.from_user.id
        if user_id not in [room['player1'], room['player2']]:
            await callback.answer("❌ Ты не участник этой комнаты.")
            return
        
        if not room['player2']:
            await callback.answer("❌ Второй игрок ещё не подключился.")
            return
        
        if room['status'] == 'playing':
            await callback.answer("⚠️ Игра уже началась!")
            return
        
        player1_data = await get_or_create_user(room['player1'])
        player2_data = await get_or_create_user(room['player2'])
        
        if player1_data['balance'] < room['bet']:
            await callback.answer("❌ У создателя комнаты недостаточно средств.")
            await safe_send_message(room['player1'], "⚠️ У вас недостаточно средств для игры. Пополните баланс.")
            return
        
        if player2_data['balance'] < room['bet']:
            await callback.answer("❌ У второго игрока недостаточно средств.")
            await safe_send_message(room['player2'], "⚠️ У вас недостаточно средств для игры. Пополните баланс.")
            return
        
        await update_room_status(room_id, "starting")
        
        player1_name = f"@{player1_data['username']}" if player1_data['username'] else "Игрок 1"
        player2_name = f"@{player2_data['username']}" if player2_data['username'] else "Игрок 2"
        
        game_start_msg = (
            f"🎮 *Игра начинается!*\n"
            f"Комната:             f"• {player1_name} vs {player2_name}\n"
            f"• Ставка: {room['bet']} G\n"
            f"• Кубиков: {room['dice_count']}\n\n"
            f"Бросаем кубики..."
        )
        
        await safe_send_message(room['player1'], game_start_msg, parse_mode="Markdown")
        await safe_send_message(room['player2'], game_start_msg, parse_mode="Markdown")
        
        await update_room_status(room_id, "playing")
        await play_dice_game(room_id)
        
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Ошибка в start_game: {e}")
        await callback.answer("❌ Ошибка начала игры")

async def play_dice_game(room_id: int):
    """Основная логика игры в кости"""
    try:
        room = await get_room(room_id)
        if not room:
            logger.error(f"Комната {room_id} не найдена")
            return
        
        if room['status'] != 'playing':
            logger.error(f"Комната {room_id} не в статусе playing: {room['status']}")
            return
        
        player1 = room['player1']
        player2 = room['player2']
        bet = room['bet']
        dice_count = room['dice_count']
        
        logger.info(f"Начало игры в комнате {room_id}: {player1} vs {player2}, ставка: {bet}")
        
        dice_emoji = {1: '⚀', 2: '⚁', 3: '⚂', 4: '⚃', 5: '⚄', 6: '⚅'}
        
        roll1 = [random.randint(1, 6) for _ in range(dice_count)]
        roll2 = [random.randint(1, 6) for _ in range(dice_count)]
        
        roll1_display = ''.join(dice_emoji[d] for d in roll1)
        roll2_display = ''.join(dice_emoji[d] for d in roll2)
        
        score1 = sum(roll1)
        score2 = sum(roll2)
        
        commission = 0.10
        result_text = ""
        win_amount = 0
        winner = None
        loser = None
        
        if score1 > score2:
            winner = player1
            loser = player2
            win_amount = int(bet * 2 * (1 - commission))
            result_text = "🎉 *Победитель: Игрок 1!*"
            result = "win"
        elif score2 > score1:
            winner = player2
            loser = player1
            win_amount = int(bet * 2 * (1 - commission))
            result_text = "🎉 *Победитель: Игрок 2!*"
            result = "win"
        else:
            winner = None
            result_text = "🤝 *Ничья!* Ставки возвращаются."
            result = "draw"
        
        await increment_user_game_stats(player1, bet)
        await increment_user_game_stats(player2, bet)
        await log_game_session(player1, "dice", bet, win_amount if winner == player1 else 0, result)
        await log_game_session(player2, "dice", bet, win_amount if winner == player2 else 0, result)
        
        if winner:
            await update_user_balance(loser, -bet, f"Проигрыш в костях             await update_user_balance(winner, win_amount, f"Выигрыш в костях         
        player1_data = await get_or_create_user(player1)
        player2_data = await get_or_create_user(player2)
        player1_name = f"@{player1_data['username']}" if player1_data['username'] else "Игрок 1"
        player2_name = f"@{player2_data['username']}" if player2_data['username'] else "Игрок 2"
        
        result_message = (
            f"🎲 *Результаты игры             f"*{player1_name}*: {roll1_display} = **{score1}**\n"
            f"*{player2_name}*: {roll2_display} = **{score2}**\n\n"
            f"{result_text}\n"
        )
        
        if winner:
            winner_data = await get_or_create_user(winner)
            winner_name = f"@{winner_data['username']}" if winner_data['username'] else "Победитель"
            result_message += (
                f"🏆 {winner_name} получает **{win_amount}** G (-10% комиссия).\n"
                f"💰 Новый баланс: **{winner_data['balance']}** G."
            )
        
        try:
            await bot.send_message(player1, result_message, parse_mode="Markdown", reply_markup=after_game_keyboard())
        except Exception as e:
            logger.error(f"Не удалось отправить результат игроку {player1}: {e}")
        
        try:
            await bot.send_message(player2, result_message, parse_mode="Markdown", reply_markup=after_game_keyboard())
        except Exception as e:
            logger.error(f"Не удалось отправить результат игроку {player2}: {e}")
        
                async with aiosqlite.connect(DB_PATH) as db:
            completed_at = datetime.now().isoformat()
            await db.execute(
                "UPDATE rooms SET status = 'completed', winner = ?, completed_at = ? WHERE room_id = ?",
                (winner, completed_at, room_id)
            )
            await db.commit()
        
        await asyncio.sleep(2)
        await delete_room(room_id)
        logger.info(f"Комната {room_id} удалена после завершения игры")
        
    except Exception as e:
        logger.error(f"Критическая ошибка в play_dice_game для комнаты {room_id}: {e}")
        import traceback
        logger.error(traceback.format_exc())
        
        try:
            room = await get_room(room_id)
            if room:
                error_msg = "❌ Произошла ошибка в игре. Комната удалена."
                await safe_send_message(room['player1'], error_msg)
                if room['player2']:
                    await safe_send_message(room['player2'], error_msg)
                await delete_room(room_id)
        except:
            pass

@dp.callback_query(F.data == "play_slots")
async def process_play_slots(callback: types.CallbackQuery):
    """Начало игры в слоты"""
    user = await get_or_create_user(callback.from_user.id)
    
    if user['balance'] <= 0:
        await callback.message.answer(
            "❌ *Недостаточно G для игры.*\n"
            f"Ваш баланс: **{user['balance']} G**\n\n"
            "Пополните баланс, чтобы играть.",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard()
        )
        await callback.answer()
        return
    
    await callback.message.answer(
        f"🎰 *Игровой автомат '777'*\n"
        f"💰 Ваш баланс: **{user['balance']} G**\n\n"
        f"*Выберите сумму ставки:*\n\n"
        f"🎮 *Множители для всех игр:*\n"
        f"• 7️⃣7️⃣7️⃣ = **x150**\n"
        f"• 3 одинаковых символа подряд = **x25**",
        parse_mode="Markdown",
        reply_markup=slot_bet_keyboard()
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("slot_bet_"))
async def process_slot_bet(callback: types.CallbackQuery):
    """Обработка ставки в слотах"""
    try:
        amount = int(callback.data.split("_")[2])
        user_id = callback.from_user.id
        user = await get_or_create_user(user_id)
        
        if amount <= 0:
            await callback.answer("❌ Ставка должна быть положительной")
            return
        
        if amount > user['balance']:
            await callback.answer("❌ Недостаточно средств")
            await callback.message.answer(
                f"❌ *Недостаточно G!*\n"
                f"Ставка: **{amount} G**\n"
                f"Баланс: **{user['balance']} G**",
                parse_mode="Markdown"
            )
            return
        
                new_balance = await update_user_balance(user_id, -amount, "Ставка в слотах", "game_bet")
        
                result = [random.choice(SLOT_SYMBOLS) for _ in range(3)]
        
                win_multiplier = 0
        for combination, multiplier in SLOT_PAYTABLE.items():
            if tuple(result) == combination:
                win_multiplier = multiplier
                break
        
                msg = await callback.message.answer("🎰 Барабаны крутятся...")
        await asyncio.sleep(1.5)
        
        slot_display = f"| {' | '.join(result)} |"
        win_amount = 0
        game_result = "loss"
        
        if win_multiplier > 0:
            win_amount = amount * win_multiplier
                        final_balance = await update_user_balance(
                user_id, 
                win_amount, 
                f"Выигрыш в слотах x{win_multiplier}", 
                "win"
            )
            game_result = "win"
            
            if win_multiplier == 150:
                result_text = (
                    f"{slot_display}\n\n"
                    f"🎉🎉🎉 *ДЖЕКПОТ!* 🎉🎉🎉\n\n"
                    f"💰 Выигрыш: **{win_amount} G** (x{win_multiplier})\n"
                    f"💎 Ваш баланс: **{final_balance} G**"
                )
            else:
                result_text = (
                    f"{slot_display}\n\n"
                    f"🎉 *ВЫИГРЫШ!*\n\n"
                    f"💰 Выигрыш: **{win_amount} G** (x{win_multiplier})\n"
                    f"💎 Ваш баланс: **{final_balance} G**"
                )
        else:
            result_text = (
                f"{slot_display}\n\n"
                f"😔 *К сожалению, вы проиграли.*\n\n"
                f"💎 Ваш баланс: **{new_balance} G**"
            )
        
                await increment_user_game_stats(user_id, amount)
        await log_game_session(user_id, "slots", amount, win_amount, game_result)
        
        await msg.edit_text(result_text, parse_mode="Markdown")
        
                keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎰 Крутить ещё", callback_data="play_slots")],
            [InlineKeyboardButton(text="📋 Главное меню", callback_data="main_menu")]
        ])
        await callback.message.answer("Выберите действие:", reply_markup=keyboard)
        
        await callback.answer()
        
    except ValueError:
        await callback.answer("❌ Ошибка обработки ставки")

@dp.callback_query(F.data == "cases_menu")
async def show_cases_menu(callback: types.CallbackQuery):
    """Показать меню кейсов"""
    user = await get_or_create_user(callback.from_user.id)
    
        cases_info = ""
    for case_id, case in CASES.items():
        rewards_text = "\n".join([
            f"   • {reward['name']}: {reward['amount']} G ({reward['chance']}%)"
            for reward in case["rewards"]
        ])
        cases_info += f"{case['name']} - {case['price']} G\n{rewards_text}\n\n"
    
    await callback.message.answer(
        f"🎁 *Система кейсов*\n\n"
        f"💰 Ваш баланс: **{user['balance']} G**\n"
        f"📦 Открыто кейсов: **{user['cases_opened']}**\n"
        f"💎 Выиграно в кейсах: **{user['total_case_winnings']} G**\n\n"
        f"*Доступные кейсы:*\n\n"
        f"{cases_info}"
        f"Выберите кейс для открытия:",
        parse_mode="Markdown",
        reply_markup=cases_menu_keyboard()
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("open_case_"))
async def select_case(callback: types.CallbackQuery, state: FSMContext):
    """Выбор кейса для открытия"""
    try:
        case_type = callback.data.split("_")[2]          case_type_full = f"case_{case_type}"          case = CASES.get(case_type_full)
        
        if not case:
            await callback.answer("❌ Кейс не найден")
            return
        
        user = await get_or_create_user(callback.from_user.id)
        
        if user['balance'] < case["price"]:
            await callback.answer("❌ Недостаточно средств")
            await callback.message.answer(
                f"❌ *Недостаточно G для открытия кейса!*\n\n"
                f"💎 Кейс: **{case['name']}**\n"
                f"💰 Стоимость: **{case['price']} G**\n"
                f"💳 Ваш баланс: **{user['balance']} G**\n\n"
                f"Пополните баланс, чтобы открыть кейс.",
                parse_mode="Markdown"
            )
            return
        
                rewards_text = "\n".join([
            f"• {reward['name']}: {reward['amount']} G ({reward['chance']}%)"
            for reward in case["rewards"]
        ])
        
        await callback.message.answer(
            f"🎁 *{case['name']}*\n\n"
            f"💰 Стоимость: **{case['price']} G**\n"
            f"💳 Ваш баланс: **{user['balance']} G**\n\n"
            f"*Шансы на выигрыш:*\n"
            f"{rewards_text}\n\n"
            f"Открыть кейс?",
            parse_mode="Markdown",
            reply_markup=case_confirm_keyboard(case_type_full)
        )
        
        await state.set_state(CaseStates.waiting_for_case)
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Ошибка выбора кейса: {e}")
        await callback.answer("❌ Ошибка выбора кейса")

@dp.callback_query(F.data.startswith("confirm_case_"))
async def open_case(callback: types.CallbackQuery, state: FSMContext):
    """Открытие кейса"""
    try:
                case_type = callback.data.replace("confirm_case_", "")
        case = CASES.get(case_type)
        
        if not case:
            await callback.answer("❌ Кейс не найден")
            await state.clear()
            return
        
        user_id = callback.from_user.id
        user = await get_or_create_user(user_id)
        
        if user['balance'] < case["price"]:
            await callback.answer("❌ Недостаточно средств")
            await state.clear()
            return
        
                await update_user_balance(user_id, -case["price"], f"Покупка кейса: {case['name']}", "case_purchase")
        
                reward = get_case_reward(case_type)
        
                reward_amount = reward["amount"]
        await update_user_balance(
            user_id, 
            reward_amount, 
            f"Награда из кейса: {reward['name']}", 
            "case_reward"
        )
        
                await increment_cases_opened(user_id, reward_amount)
        
                await log_case_opening(
            user_id, case_type, case["name"], 
            reward["type"], reward_amount, reward["name"], 
            reward.get("skin_name")
        )
        
                msg = await callback.message.answer("🎁 Открываем кейс...")
        await asyncio.sleep(1.5)
        
                updated_user = await get_or_create_user(user_id)
        
                if reward["type"] == "skin":
            result_message = (
                f"🎉 *ПОЗДРАВЛЯЕМ!* 🎉\n\n"
                f"📦 Кейс: **{case['name']}**\n"
                f"🏆 Вы выиграли: **{reward['name']}**\n"
                f"🔪 Скин: **{reward.get('skin_name', 'Редкий скин')}**\n\n"
                f"💰 *Стоимость скина зачислена на баланс:*\n"
                f"📈 Получено: **+{reward_amount} G**\n"
                f"💎 Новый баланс: **{updated_user['balance']} G**"
            )
        else:
            result_message = (
                f"🎉 *Кейс открыт!*\n\n"
                f"📦 Кейс: **{case['name']}**\n"
                f"🎁 Вы выиграли: **{reward['name']}**\n"
                f"💰 Награда: **{reward_amount} G**\n\n"
                f"📈 Получено: **+{reward_amount} G**\n"
                f"💎 Новый баланс: **{updated_user['balance']} G**"
            )
        
        await msg.edit_text(result_message, parse_mode="Markdown")
        
                await callback.message.answer(
            "Что хотите сделать дальше?",
            reply_markup=after_case_keyboard()
        )
        
        await state.clear()
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Ошибка открытия кейса: {e}")
        await callback.answer("❌ Ошибка открытия кейса")
        await state.clear()

@dp.callback_query(F.data.startswith("cancel_"))
async def cancel_room(callback: types.CallbackQuery):
    """Отмена комнаты"""
    try:
        room_id = int(callback.data.split("_")[1])
        room = await get_room(room_id)
        
        if not room:
            await callback.answer("❌ Комната не найдена.")
            return
        
        if callback.from_user.id != room['player1']:
            await callback.answer("❌ Только создатель может отменить комнату.")
            return
        
        await delete_room(room_id)
        
        if room['player2']:
            await safe_send_message(room['player2'], "❌ Создатель комнаты отменил игру.")
        
        await callback.message.answer("❌ Комната отменена.", reply_markup=main_menu_keyboard())
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Ошибка в cancel_room: {e}")
        await callback.answer("❌ Ошибка отмены комнаты")

@dp.callback_query(F.data.startswith("leave_"))
async def leave_room(callback: types.CallbackQuery):
    """Выход из комнаты"""
    try:
        room_id = int(callback.data.split("_")[1])
        room = await get_room(room_id)
        
        if not room:
            await callback.answer("❌ Комната не найдена.")
            return
        
        user_id = callback.from_user.id
        
        if user_id == room['player1']:
            await delete_room(room_id)
            if room['player2']:
                await safe_send_message(room['player2'], "❌ Создатель покинул комнату. Игра отменена.")
            await callback.message.answer("❌ Вы покинули комнату.", reply_markup=main_menu_keyboard())
            
        elif user_id == room['player2']:
            await update_room_status(room_id, "waiting")
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute("UPDATE rooms SET player2 = NULL WHERE room_id = ?", (room_id,))
                await db.commit()
            
            await safe_send_message(room['player1'], "❌ Второй игрок покинул комнату. Ожидаем нового игрока.")
            
            await callback.message.answer("❌ Вы покинули комнату.", reply_markup=main_menu_keyboard())
        else:
            await callback.answer("❌ Вы не в этой комнате.")
            
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Ошибка в leave_room: {e}")
        await callback.answer("❌ Ошибка выхода из комнаты")

@dp.callback_query(F.data == "top_menu")
async def show_top_menu(callback: types.CallbackQuery):
    """Показать меню топов"""
    await callback.message.answer(
        "🏆 *Топы игроков*\n\n"
        "Выберите категорию:",
        parse_mode="Markdown",
        reply_markup=top_menu_keyboard()
    )
    await callback.answer()

@dp.callback_query(F.data == "top_deposits")
async def show_top_deposits_menu(callback: types.CallbackQuery):
    """Показать меню топа пополнений"""
    await callback.message.answer(
        "💰 *Топ пополнений*\n\n"
        "Выберите период:",
        parse_mode="Markdown",
        reply_markup=top_period_keyboard("top_deposits")
    )
    await callback.answer()

@dp.callback_query(F.data == "top_games")
async def show_top_games_menu(callback: types.CallbackQuery):
    """Показать меню топа игр"""
    await callback.message.answer(
        "🎮 *Топ по играм*\n\n"
        "Выберите период:",
        parse_mode="Markdown",
        reply_markup=top_period_keyboard("top_games")
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("top_deposits_"))
async def show_top_deposits(callback: types.CallbackQuery):
    """Показать топ пополнений"""
    try:
        period = callback.data.split("_")[2]
        period_names = {
            "day": "день",
            "week": "неделю",
            "month": "месяц"
        }
        period_name = period_names.get(period, "день")
        
        top_list = await get_top_deposits(period)
        
        if not top_list:
            await callback.message.answer(
                f"📊 *Топ пополнений за {period_name}*\n\n"
                f"📭 Нет данных о пополнениях за этот период.",
                parse_mode="Markdown",
                reply_markup=top_period_keyboard("top_deposits")
            )
            await callback.answer()
            return
        
        message_lines = [f"💰 *Топ пополнений за {period_name}*\n"]
        
        for i, player in enumerate(top_list, 1):
            medal = ""
            if i == 1:
                medal = "🥇"
            elif i == 2:
                medal = "🥈"
            elif i == 3:
                medal = "🥉"
            else:
                medal = f"{i}."
            
            message_lines.append(
                f"{medal} {player['username']}\n"
                f"   └─ Пополнено: **{player['total_deposit']}** G"
            )
        
        message = "\n\n".join(message_lines)
        
        await callback.message.answer(
            message,
            parse_mode="Markdown",
            reply_markup=top_period_keyboard("top_deposits")
        )
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Ошибка в show_top_deposits: {e}")
        await callback.answer("❌ Ошибка загрузки топа")

@dp.callback_query(F.data.startswith("top_games_"))
async def show_top_games(callback: types.CallbackQuery):
    """Показать топ игр"""
    try:
        period = callback.data.split("_")[2]
        period_names = {
            "day": "день",
            "week": "неделю",
            "month": "месяц"
        }
        period_name = period_names.get(period, "день")
        
        top_data = await get_top_games_volume(period)
        top_games = top_data["by_games_count"]
        top_bets = top_data["by_bet_amount"]
        
        if top_games:
            message_lines = [f"🎮 *Топ по играм за {period_name}*\n\n"]
            
            message_lines.append("📈 *По количеству игр:*")
            for i, player in enumerate(top_games[:5], 1):
                medal = ""
                if i == 1:
                    medal = "🥇"
                elif i == 2:
                    medal = "🥈"
                elif i == 3:
                    medal = "🥉"
                else:
                    medal = f"{i}."
                
                message_lines.append(
                    f"{medal} {player['username']}\n"
                    f"   └─ Игр: **{player['games_count']}**"
                )
            
            message_lines.append("\n🎯 *По сумме ставок:*")
            for i, player in enumerate(top_bets[:5], 1):
                medal = ""
                if i == 1:
                    medal = "🥇"
                elif i == 2:
                    medal = "🥈"
                elif i == 3:
                    medal = "🥉"
                else:
                    medal = f"{i}."
                
                message_lines.append(
                    f"{medal} {player['username']}\n"
                    f"   └─ Ставок: **{player['total_bet']}** G"
                )
            
            message = "\n".join(message_lines)
        else:
            message = f"🎮 *Топ по играм за {period_name}*\n\n📭 Нет данных об играх за этот период."
        
        await callback.message.answer(
            message,
            parse_mode="Markdown",
            reply_markup=top_period_keyboard("top_games")
        )
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Ошибка в show_top_games: {e}")
        await callback.answer("❌ Ошибка загрузки топа")

@dp.callback_query(F.data == "referrals")
async def show_referrals(callback: types.CallbackQuery):
    """Показать реферальную систему"""
    user = await get_or_create_user(callback.from_user.id)
    
    if not user['has_30k_achievement']:
        await callback.message.answer(
            "🔒 Реферальная система откроется при достижении 30,000 G.\n"
            f"Сейчас: {user['balance']} G."
        )
        await callback.answer()
        return
    
    ref_link = f"https://t.me/{(await bot.get_me()).username}?start=ref_{user['referral_code']}"
    
    await callback.message.answer(
        f"👥 *Реферальная система*\n\n"
        f"• Твоя ссылка:\n`{ref_link}`\n\n"
        f"За каждого друга получишь 10% от его депозитов.",
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(F.data == "deposit_menu")
async def show_deposit_menu(callback: types.CallbackQuery):
    """Показать меню пополнения"""
    await callback.message.answer(
        "💰 *Выберите способ пополнения:*",
        parse_mode="Markdown",
        reply_markup=deposit_menu_keyboard()
    )
    await callback.answer()

@dp.callback_query(F.data == "deposit_gold")
async def start_gold_deposit(callback: types.CallbackQuery):
    """Начало пополнения голдой"""
    await callback.message.answer(
        "🎮 *Пополнение голдой (скинами Steam)*\n\n"
        "Выберите сумму, на которую хотите пополнить баланс:",
        parse_mode="Markdown",
        reply_markup=gold_deposit_amount_keyboard()
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("gold_amount_"))
async def process_gold_amount(callback: types.CallbackQuery, state: FSMContext):
    """Обработка выбора суммы пополнения голдой"""
    amount_str = callback.data.split("_")[2]
    
    if amount_str == "custom":
        await callback.message.answer(
            "💎 *Пополнение голдой*\n\n"
            "Введите сумму пополнения (целое число):"
        )
        await state.set_state(GoldDepositStates.waiting_for_amount)
        await callback.answer()
        return
    
    try:
        amount = int(amount_str)
        await state.update_data(amount=amount, skin_info=None)
        await callback.message.answer(
            f"💎 *Сумма пополнения: {amount} G*\n\n"
            f"Опишите скин (название, цена, состояние):\n"
            f"Пример: ★ M9 Bayonet | Doppler (Factory New), ~5000 рублей"
        )
        await state.set_state(GoldDepositStates.waiting_for_skin_info)
        await callback.answer()
    except ValueError:
        await callback.answer("❌ Ошибка: неверная сумма")
        await callback.message.answer("❌ Ошибка. Попробуйте снова.")

@dp.message(GoldDepositStates.waiting_for_amount)
async def process_custom_gold_amount(message: types.Message, state: FSMContext):
    """Обработка пользовательской суммы пополнения"""
    try:
        amount = int(message.text)
        if amount <= 0:
            await message.answer("❌ Сумма должна быть положительной. Введите снова:")
            return
        if amount > 100000:
            await message.answer("❌ Сумма слишком большая. Максимум 100,000 G. Введите снова:")
            return
        
        await state.update_data(amount=amount, skin_info=None)
        await message.answer(
            f"💎 *Сумма пополнения: {amount} G*\n\n"
            f"Опишите скин (название, цена, состояние):\n"
            f"Пример: ★ M9 Bayonet | Doppler (Factory New), ~5000 рублей"
        )
        await state.set_state(GoldDepositStates.waiting_for_skin_info)
        
    except ValueError:
        await message.answer("❌ Введите целое число:")

@dp.message(GoldDepositStates.waiting_for_skin_info)
async def process_skin_info(message: types.Message, state: FSMContext):
    """Обработка описания скина"""
    skin_info = message.text
    state_data = await state.get_data()
    amount = state_data.get('amount')
    
    if not amount:
        await message.answer("❌ Ошибка: сумма не найдена. Начните заново.")
        await state.clear()
        return
    
    if len(skin_info) > 500:
        await message.answer("❌ Описание слишком длинное. Максимум 500 символов.")
        return
    
    await state.update_data(skin_info=skin_info)
    
    await message.answer(
        f"✅ *Информация о скине сохранена!*\n\n"
        f"📋 *Детали заявки:*\n"
        f"• Сумма: **{amount} G**\n"
        f"• Скин: {skin_info}\n\n"
        f"📸 *Теперь отправьте скриншот скина:*"
    )

@dp.message(F.photo, GoldDepositStates.waiting_for_skin_info)
async def process_skin_screenshot(message: types.Message, state: FSMContext):
    """Обработка скриншота скина"""
    try:
        photo = message.photo[-1]
        file_id = photo.file_id
        
        state_data = await state.get_data()
        amount = state_data.get('amount')
        skin_info = state_data.get('skin_info')
        
        if not amount or not skin_info:
            await message.answer("❌ Ошибка: данные не найдена. Начните заново.")
            await state.clear()
            return
        
                await message.answer(
            f"✅ *Заявка на пополнение отправлена!*\n\n"
            f"💰 Сумма: **{amount} G**\n\n"
            f"⏳ *Ожидайте ответа администрации.*\n"
            f"Администратор свяжется с вами в ближайшее время.",
            reply_markup=main_menu_keyboard()
        )
        
    except Exception as e:
        logger.error(f"Ошибка обработки скриншота: {e}")
        await message.answer("❌ Ошибка обработки скриншота. Попробуйте снова.")
    finally:
        await state.clear()

@dp.callback_query(F.data == "deposit_card")
async def deposit_card(callback: types.CallbackQuery, state: FSMContext):
    """Начало пополнения картой"""
    await callback.message.answer(
        "🌐 *Пополнение картой*\n\n"
        "Реквизиты: 2200702080077451\n\n"
        "После перевода отправьте скриншот в этот чат.\n\n"
        f"⏳ *Ожидайте ответа администрации.*",
        parse_mode="Markdown"
    )
    await state.set_state(CardDepositStates.waiting_for_screenshot)
    await callback.answer()

@dp.message(CardDepositStates.waiting_for_screenshot)
async def process_card_screenshot(message: types.Message, state: FSMContext):
    """Обработка скриншота перевода картой"""
    if not message.photo:
        await message.answer("❌ Пожалуйста, отправьте скриншот (фото).")
        return
    
    await message.answer(
        f"✅ *Скриншот отправлен!*\n\n"
        f"⏳ *Администратор рассмотрит вашу заявку в ближайшее время.*",
        reply_markup=main_menu_keyboard()
    )
    await state.clear()

@dp.callback_query(F.data == "deposit_stars")
async def deposit_stars(callback: types.CallbackQuery, state: FSMContext):
    """Начало пополнения звездами"""
    await callback.message.answer(
        "⭐️ *Пополнение звездами*\n\n"
        "Отправляйте звезды на аккаунт @Lepetovskiy\n\n"
        "После отправки звезд отправьте скриншот в этот чат.\n\n"
        f"⏳ *Ожидайте ответа администрации.*",
        parse_mode="Markdown"
    )
    await state.set_state(StarsDepositStates.waiting_for_screenshot)
    await callback.answer()

@dp.message(StarsDepositStates.waiting_for_screenshot)
async def process_stars_screenshot(message: types.Message, state: FSMContext):
    """Обработка скриншота звезд"""
    if not message.photo:
        await message.answer("❌ Пожалуйста, отправьте скриншот (фото).")
        return
    
    await message.answer(
        f"✅ *Скриншот отправлен!*\n\n"
        f"⏳ *Администратор рассмотрит вашу заявку в ближайшее время.*",
        reply_markup=main_menu_keyboard()
    )
    await state.clear()

@dp.callback_query(F.data == "deposit_sbp")
async def deposit_sbp(callback: types.CallbackQuery):
    """Пополнение по СБП"""
    await callback.message.answer(
        "📱 *Пополнение по СБП*\n\n"
        "Для пополнения по СБП свяжитесь с администратором @Lepetovskiy",
        parse_mode="Markdown",
        reply_markup=sbp_keyboard()
    )
    await callback.answer()

@dp.callback_query(F.data == "withdraw_menu")
async def show_withdraw_menu(callback: types.CallbackQuery):
    """Показать меню вывода"""
    await callback.message.answer(
        "💸 *Выберите способ вывода:*",
        parse_mode="Markdown",
        reply_markup=withdraw_menu_keyboard()
    )
    await callback.answer()

@dp.callback_query(F.data == "withdraw_gold")
async def start_withdraw(callback: types.CallbackQuery):
    """Начало вывода голдой"""
    user = await get_or_create_user(callback.from_user.id)
    
    if user['balance'] <= 0:
        await callback.message.answer(
            "❌ *Недостаточно средств для вывода.*\n"
            f"Ваш баланс: **{user['balance']} G**",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard()
        )
        await callback.answer()
        return
    
    await callback.message.answer(
        "🎮 *Вывод голдой (скинами Steam)*\n\n"
        "Выберите сумму для вывода:",
        parse_mode="Markdown",
        reply_markup=withdraw_amount_keyboard()
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("withdraw_amount_"))
async def process_withdraw_amount(callback: types.CallbackQuery, state: FSMContext):
    """Обработка выбора суммы вывода"""
    amount_str = callback.data.split("_")[2]
    
    if amount_str == "custom":
        await callback.message.answer(
            "💎 *Вывод средств*\n\n"
            "Введите сумму для вывода (целое число):"
        )
        await state.set_state(WithdrawStates.waiting_for_amount)
        await callback.answer()
        return
    
    try:
        amount = int(amount_str)
        user = await get_or_create_user(callback.from_user.id)
        
        if amount <= 0:
            await callback.answer("❌ Сумма должна быть положительной")
            return
        
        if amount > user['balance']:
            await callback.message.answer(
                f"❌ *Недостаточно средств!*\n\n"
                f"Запрошено: **{amount} G**\n"
                f"Доступно: **{user['balance']} G**",
                parse_mode="Markdown"
            )
            await callback.answer()
            return
        
        await state.update_data(amount=amount)
        
        await callback.message.answer(
            f"💎 *Сумма вывода: {amount} G*\n\n"
            f"Укажите скин, который вы хотите получить:\n"
            f"Пример: ★ M9 Bayonet | Doppler (Factory New), ~5000 рублей"
        )
        await state.set_state(WithdrawStates.waiting_for_skin_info)
        await callback.answer()
        
    except ValueError:
        await callback.answer("❌ Ошибка: неверная сумма")

@dp.message(WithdrawStates.waiting_for_amount)
async def process_custom_withdraw_amount(message: types.Message, state: FSMContext):
    """Обработка пользовательской суммы вывода"""
    try:
        amount = int(message.text)
        user = await get_or_create_user(message.from_user.id)
        
        if amount <= 0:
            await message.answer("❌ Сумма должна быть положительной. Введите снова:")
            return
        
        if amount > user['balance']:
            await message.answer(
                f"❌ *Недостаточно средств!*\n\n"
                f"Запрошено: **{amount} G**\n"
                f"Доступно: **{user['balance']} G**\n\n"
                f"Введите меньшую сумму:",
                parse_mode="Markdown"
            )
            return
        
        await state.update_data(amount=amount)
        
        await message.answer(
            f"💎 *Сумма вывода: {amount} G*\n\n"
            f"Укажите скин, который вы хотите получить:\n"
            f"Пример: ★ M9 Bayonet | Doppler (Factory New), ~5000 рублей"
        )
        await state.set_state(WithdrawStates.waiting_for_skin_info)
        
    except ValueError:
        await message.answer("❌ Введите целое число:")

@dp.message(WithdrawStates.waiting_for_skin_info)
async def process_withdraw_skin_info(message: types.Message, state: FSMContext):
    """Обработка информации о скине для вывода"""
    skin_info = message.text
    state_data = await state.get_data()
    amount = state_data.get('amount')
    user_id = message.from_user.id
    
    if not amount:
        await message.answer("❌ Ошибка: сумма не найдена. Начните заново.")
        await state.clear()
        return
    
    user = await get_or_create_user(user_id)
    
    if amount > user['balance']:
        await message.answer(
            f"❌ *Недостаточно средств!*\n\n"
            f"Запрошено: **{amount} G**\n"
            f"Доступно: **{user['balance']} G**",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard()
        )
        await state.clear()
        return
    
    if len(skin_info) > 500:
        await message.answer("❌ Описание слишком длинное. Максимум 500 символов.")
        return
    
        request_id = await create_withdraw_request(user_id, amount, skin_info)
    
        new_balance = await update_user_balance(
        user_id, 
        -amount, 
        f"Заявка на вывод         "withdraw_pending"
    )
    
        await message.answer(
        f"✅ *Заявка         f"💰 Сумма вывода: **{amount} G**\n"
        f"🔪 Запрашиваемый скин: {skin_info}\n"
        f"💳 Новый баланс: **{new_balance} G**\n\n"
        f"⏳ *Ожидайте ответа администрации.*\n"
        f"Администратор свяжется с вами в ближайшее время.",
        reply_markup=main_menu_keyboard()
    )
    
    await state.clear()

@dp.callback_query(F.data == "my_balance")
async def show_balance(callback: types.CallbackQuery):
    """Показать баланс"""
    user = await get_or_create_user(callback.from_user.id)
    await callback.message.answer(
        f"💰 *Твоя статистика*\n\n"
        f"• Баланс: **{user['balance']}** G\n"
        f"• Всего игр: **{user['total_games']}**\n"
        f"• Общая сумма ставок: **{user['total_bet_amount']}** G\n"
        f"• Кейсов открыто: **{user['cases_opened']}**\n"
        f"• Выиграно в кейсах: **{user['total_case_winnings']}** G",
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(F.data == "help")
async def show_help(callback: types.CallbackQuery):
    """Показать помощь"""
    help_text = (
        "ℹ️ *Помощь*\n\n"
        "Это игровой симулятор с виртуальной валютой.\n\n"
        "🎲 *Кости (PvP)*:\n"
        "1. Создай комнату с указанием ставки\n"
        "2. Отправь другу ссылку на комнату\n"
        "3. Друг переходит по ссылке\n"
        "4. Оба нажимают 'Я готов начать!'\n"
        "5. Игра начинается автоматически\n\n"
        "🎰 *Слоты 777*:\n"
        "1. Выбери ставку (2500/3500/5500/10000 G)\n"
        "2. Крути барабаны\n"
        "3. Джекпот (7️⃣7️⃣7️⃣) = x150\n"
        "4. 3 одинаковых символа подряд = x25\n\n"
        "🎁 *Кейсы*:\n"
        "1. Выбери кейс (базовый/премиум/мега)\n"
        "2. Оплати стоимость кейса\n"
        "3. Получи случайную награду в голде\n\n"
        "💰 *Пополнение баланса:*\n"
        "• Картой: отправь скриншот перевода\n"
        "• Звездами: отправь скриншот\n"
        "• Голдой (скины): выбери сумму, опиши скин, отправь скрин\n"
        "• СБП: свяжись с админом\n\n"
        "💸 *Вывод средств:*\n"
        "• Голдой: выбери сумму, укажи желаемый скин\n\n"
        "🏆 *Топы*:\n"
        "• Топ пополнений (день/неделя/месяц)\n"
        "• Топ по играм (день/неделя/месяц)\n\n"
        "👥 *Рефералы*:\n"
        "Открывается при балансе ≥30,000 G\n"
        "Получай 10% от депозитов друзей\n\n"
        "Администратор: @Lepetovskiy"
    )
    await callback.message.answer(help_text, parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data == "main_menu")
async def go_to_main_menu(callback: types.CallbackQuery):
    """Вернуться в главное меню"""
    await callback.message.answer("Главное меню:", reply_markup=main_menu_keyboard())
    await callback.answer()

async def main():
    """Основная функция запуска бота"""
    try:
        await init_db()
        logger.info("🤖 Бот запускается...")
        
        bot_info = await bot.get_me()
        logger.info(f"Бот авторизован как: @{bot_info.username}")
        logger.info("✅ Бот готов к работе!")
        
        await dp.start_polling(bot, skip_updates=True)
        
    except Exception as e:
        logger.error(f"❌ Критическая ошибка запуска: {e}")
        import traceback
        logger.error(traceback.format_exc())
    finally:
        await bot.session.close()
        logger.info("Бот остановлен")

if __name__ == "__main__":
    asyncio.run(main())