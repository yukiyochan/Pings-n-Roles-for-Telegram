import asyncio
import html
import json
import os
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ChatType, ParseMode
from aiogram.filters import Command
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    BotCommand
)
from aiogram.client.default import DefaultBotProperties

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("Не найден BOT_TOKEN. Добавьте его в файл .env")

DB_PATH = Path(__file__).with_name("roles.db")
TZ = ZoneInfo("Asia/Almaty")
router = Router()

PERMISSIONS = {
    "mention": "Mention role members",
    "manage_roles": "Manage roles",
    "manage_reminders": "Manage reminders",
    "view_stats": "View statistics",
    "moderate": "Moderation tools",
}

TEXT = {
    "en": {
        "private": "Use this command in a group.",
        "admin": "Only group administrators can do that.",
        "unknown": "Unknown command or invalid arguments. Use /help.",
        "created": "Role <b>{}</b> created ({}).",
        "exists": "A role with that name already exists.",
        "notfound": "I couldn't find that role.",
        "deleted": "Role <b>{}</b> deleted.",
        "roles": "<b>Group roles</b>\nChoose an open role to join or leave:",
        "noroles": "There are no roles yet.",
        "joined": "You joined {}.",
        "left": "You left {}.",
        "already": "You already have that role.",
        "notyours": "You don't have that role.",
        "reply": "Reply to a user's message with /give Role name.",
        "rank": "You can only assign roles to members below your Telegram rank.",
        "given": "Assigned <b>{}</b> to {}.",
        "language": "Group language set to English.",
        "profile": "<b>Profile: {}</b>\nRoles: {}\nMessages counted: {}\nAchievements: {}",
        "members": "<b>Group members with bot roles</b>\n{}",
        "ping": "No members have this role, or the role doesn't exist.",
        "reminders": "<b>Reminders</b>\n{}",
        "reminder_created": "Reminder #{} created. Next send: {}.",
        "reminder_deleted": "Reminder #{} deleted.",
        "reminder_help": "Usage:\n<code>/newreminder weekly fri 18:00 role:Role name | Message</code>\nYou can also use <code>daily</code> instead of weekly.",
        "panel": "<b>Pings n' Roles control panel</b>\nChoose a section:",
        "logs": "<b>Recent events</b>\n{}",
        "start": "Pings n' Roles is online. Use /help.",
        "newrole_usage": "Usage: /newrole Role name [public|admin]",
        "ping_usage": "Usage: /ping Role name [message]",
        "no_roles_owned": "No roles.",
        "role_unavailable": "Role unavailable.",
        "language_choose": "Choose group language:",
        "language_usage": "Use: /language en, /language ru or /language kk",
        "admins_only": "Admins only",
        "roles_title": "Roles:",
        "reminder_commands": "Use /reminders, /newreminder, /editreminder or /deletereminder.",
        "permissions_panel": "Role permissions are configured with /setperm Role_name permission on|off.\nPermissions: ",
        "setperm_usage": "Usage: /setperm Role_name permission on|off\nPermissions: ",
        "permission_updated": "Permission updated.",
        "delete_reminder_usage": "Usage: /deletereminder ID",
        "reminder_not_found": "Reminder not found.",
        "edit_reminder_usage": "Usage: /editreminder ID | weekly fri 18:00 | Message",
        "reminder_updated": "Reminder updated.",
        "role_kind_public": "public",
        "role_kind_admin": "admin",
        "perm_mention": "Mention role members",
        "perm_manage_roles": "Manage roles",
        "perm_manage_reminders": "Manage reminders",
        "perm_view_stats": "View statistics",
        "perm_moderate": "Moderation tools",
        "members_title": "<b>Members by role</b>",
        "members_no_roles": "There are no roles in this group yet.",
        "members_empty": "— No members yet",
        "myroles": "Your roles: {}",
        "myroles_empty": "You don't have any roles yet.",
        "help": "<b>Pings n' Roles commands</b>\n/start — start\n/help — help\n/newrole Name [public|admin] — create role\n/deleterole Name — delete role\n/roles — list and join open roles\n/myroles — your roles\n/give Role — assign role (reply to a member)\n/ping Role [message] — mention role members\n/members — list known role members\n/profile [reply] — profile\n/language — group language\n/panel — settings panel\n/reminders — list reminders\n/newreminder — create reminder\n/editreminder ID | schedule | message — edit reminder\n/deletereminder ID — delete reminder\n/logs — event log",
    },

    "ru": {
        "private": "Используй эту команду в группе.",
        "admin": "Это могут делать только администраторы группы.",
        "unknown": "Неизвестная команда или неверные аргументы. Используй /help.",
        "created": "Роль <b>{}</b> создана ({}).",
        "exists": "Роль с таким названием уже существует.",
        "notfound": "Такой роли не существует.",
        "deleted": "Роль <b>{}</b> удалена.",
        "roles": "<b>Роли группы</b>\nВыбери открытую роль, чтобы вступить или выйти:",
        "noroles": "Ролей пока нет.",
        "joined": "Ты получил роль {}.",
        "left": "Ты снял роль {}.",
        "already": "У тебя уже есть эта роль.",
        "notyours": "У тебя нет этой роли.",
        "reply": "Ответь на сообщение пользователя командой /give Название роли.",
        "rank": "Можно выдавать роли только участникам с более низким рангом Telegram.",
        "given": "Роль <b>{}</b> выдана пользователю {}.",
        "language": "Язык группы изменён на русский.",
        "profile": "<b>Профиль: {}</b>\nРоли: {}\nУчтённые сообщения: {}\nДостижения: {}",
        "members": "<b>Участники с ролями бота</b>\n{}",
        "ping": "У этой роли нет участников или такой роли не существует.",
        "reminders": "<b>Напоминания</b>\n{}",
        "reminder_created": "Напоминание #{} создано. Следующая отправка: {}.",
        "reminder_deleted": "Напоминание #{} удалено.",
        "reminder_help": "Формат:\n<code>/newreminder weekly fri 18:00 role:Название роли | Текст</code>\nВместо weekly можно указать daily.",
        "panel": "<b>Панель управления Pings n' Roles</b>\nВыбери раздел:",
        "logs": "<b>Последние события</b>\n{}",
        "start": "Pings n' Roles запущен. Используй /help.",
        "newrole_usage": "Использование: /newrole Название роли [public|admin]",
        "ping_usage": "Использование: /ping Название_роли [сообщение]",
        "no_roles_owned": "Ролей нет.",
        "role_unavailable": "Роль недоступна.",
        "language_choose": "Выберите язык группы:",
        "language_usage": "Использование: /language en, /language ru или /language kk",
        "admins_only": "Только администраторы.",
        "roles_title": "Роли:",
        "reminder_commands": "Используй /reminders, /newreminder, /editreminder или /deletereminder.",
        "permissions_panel": "Привилегии ролей настраиваются командой /setperm Название_роли привилегия on|off.\nПривилегии: ",
        "setperm_usage": "Использование: /setperm Название_роли привилегия on|off\nПривилегии: ",
        "permission_updated": "Привилегия обновлена.",
        "delete_reminder_usage": "Использование: /deletereminder ID",
        "reminder_not_found": "Напоминание не найдено.",
        "edit_reminder_usage": "Использование: /editreminder ID | weekly fri 18:00 | Текст",
        "reminder_updated": "Напоминание обновлено.",
        "role_kind_public": "открытая",
        "role_kind_admin": "закрытая",
        "perm_mention": "Упоминание участников роли",
        "perm_manage_roles": "Управление ролями",
        "perm_manage_reminders": "Управление напоминаниями",
        "perm_view_stats": "Просмотр статистики",
        "perm_moderate": "Инструменты модерации",
        "members_title": "<b>Участники по ролям</b>",
        "members_no_roles": "В этой группе пока нет ролей.",
        "members_empty": "— Пока никого нет",
        "myroles": "Ваши роли: {}",
        "myroles_empty": "У вас пока нет ролей.",
        "help": "<b>Команды Pings n' Roles</b>\n/start — запуск\n/help — помощь\n/newrole Название [public|admin] — создать роль\n/deleterole Название — удалить роль\n/roles — список и вступление в открытые роли\n/myroles — твои роли\n/give Название — выдать роль (ответом на сообщение)\n/ping Название [текст] — упомянуть участников роли\n/members — участники с ролями\n/profile [ответ] — профиль\n/language — язык группы\n/panel — панель настроек\n/reminders — список напоминаний\n/newreminder — создать напоминание\n/editreminder ID | расписание | текст — изменить напоминание\n/deletereminder ID — удалить напоминание\n/logs — журнал событий",
    },

    "kk": {
        "private": "Бұл пәрменді топта пайдаланыңыз.",
        "admin": "Мұны тек топ әкімшілері орындай алады.",
        "unknown": "Белгісіз пәрмен немесе қате аргументтер. /help қолданыңыз.",
        "created": "<b>{}</b> рөлі құрылды ({}).",
        "exists": "Мұндай атаумен рөл бар.",
        "notfound": "Мұндай рөл табылмады.",
        "deleted": "<b>{}</b> рөлі жойылды.",
        "roles": "<b>Топ рөлдері</b>\nАшық рөлге қосылу немесе одан шығу үшін таңдаңыз:",
        "noroles": "Әзірге рөлдер жоқ.",
        "joined": "Сіз {} рөлін алдыңыз.",
        "left": "Сіз {} рөлінен шықтыңыз.",
        "already": "Сізде бұл рөл бар.",
        "notyours": "Сізде бұл рөл жоқ.",
        "reply": "Пайдаланушының хабарламасына жауап беріп, /give Рөл атауы деп жазыңыз.",
        "rank": "Рөлді тек Telegram дәрежесі төмен мүшелерге бере аласыз.",
        "given": "{} пайдаланушысына <b>{}</b> рөлі берілді.",
        "language": "Топ тілі қазақ тіліне өзгертілді.",
        "profile": "<b>Профиль: {}</b>\nРөлдер: {}\nЕсептелген хабарламалар: {}\nЖетістіктер: {}",
        "members": "<b>Бот рөлдері бар мүшелер</b>\n{}",
        "ping": "Бұл рөлде қатысушылар жоқ немесе рөл табылмады.",
        "reminders": "<b>Еске салғыштар</b>\n{}",
        "reminder_created": "#{} еске салғышы құрылды. Келесі жіберілуі: {}.",
        "reminder_deleted": "#{} еске салғышы жойылды.",
        "reminder_help": "Пішімі:\n<code>/newreminder weekly fri 18:00 role:Рөл атауы | Хабарлама</code>\nweekly орнына daily қолдануға болады.",
        "panel": "<b>Pings n' Roles басқару панелі</b>\nБөлімді таңдаңыз:",
        "logs": "<b>Соңғы оқиғалар</b>\n{}",
        "start": "Pings n' Roles іске қосылды. /help пәрменін қолданыңыз.",
        "newrole_usage": "Қолданылуы: /newrole Рөл атауы [public|admin]",
        "ping_usage": "Қолданылуы: /ping Рөл_атауы [хабарлама]",
        "no_roles_owned": "Рөлдер жоқ.",
        "role_unavailable": "Рөл қолжетімсіз.",
        "language_choose": "Топ тілін таңдаңыз:",
        "language_usage": "Қолданылуы: /language en, /language ru немесе /language kk",
        "admins_only": "Тек әкімшілерге рұқсат.",
        "roles_title": "Рөлдер:",
        "reminder_commands": "/reminders, /newreminder, /editreminder немесе /deletereminder пәрмендерін қолданыңыз.",
        "permissions_panel": "Рөл құқықтары /setperm Рөл_атауы құқық on|off пәрменімен реттеледі.\nҚұқықтар: ",
        "setperm_usage": "Қолданылуы: /setperm Рөл_атауы құқық on|off\nҚұқықтар: ",
        "permission_updated": "Құқық жаңартылды.",
        "delete_reminder_usage": "Қолданылуы: /deletereminder ID",
        "reminder_not_found": "Еске салғыш табылмады.",
        "edit_reminder_usage": "Қолданылуы: /editreminder ID | weekly fri 18:00 | Хабарлама",
        "reminder_updated": "Еске салғыш жаңартылды.",
        "role_kind_public": "ашық",
        "role_kind_admin": "жабық",
        "perm_mention": "Рөл мүшелерін белгілеу",
        "perm_manage_roles": "Рөлдерді басқару",
        "perm_manage_reminders": "Еске салғыштарды басқару",
        "perm_view_stats": "Статистиканы көру",
        "perm_moderate": "Модерация құралдары",
        "members_title": "<b>Рөлдер бойынша қатысушылар</b>",
        "members_no_roles": "Бұл топта әзірге рөлдер жоқ.",
        "members_empty": "— Әзірге ешкім жоқ",
        "myroles": "Сіздің рөлдеріңіз: {}",
        "myroles_empty": "Сізде әзірге рөлдер жоқ.",
        "help": "<b>Pings n' Roles пәрмендері</b>\n/start — іске қосу\n/help — көмек\n/newrole Атауы [public|admin] — рөл құру\n/deleterole Атауы — рөлді жою\n/roles — ашық рөлдер тізімі\n/myroles — менің рөлдерім\n/give Атауы — рөл беру (хабарламаға жауап)\n/ping Атауы [мәтін] — рөл мүшелерін белгілеу\n/members — рөлдері бар мүшелер\n/profile — профиль\n/language — топ тілі\n/panel — басқару панелі\n/reminders — еске салғыштар\n/newreminder — еске салғыш құру\n/editreminder — еске салғышты өзгерту\n/deletereminder ID — жою\n/logs — оқиғалар журналы",
    },
}


def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS groupsettings(chat_id INTEGER PRIMARY KEY, language TEXT NOT NULL DEFAULT 'en');
        CREATE TABLE IF NOT EXISTS roles(
            id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER NOT NULL,
            name TEXT NOT NULL COLLATE NOCASE, kind TEXT NOT NULL DEFAULT 'public',
            permissions TEXT NOT NULL DEFAULT '{}', created_by INTEGER,
            UNIQUE(chat_id, name));
        CREATE TABLE IF NOT EXISTS members(
            chat_id INTEGER NOT NULL, user_id INTEGER NOT NULL, role_id INTEGER NOT NULL,
            PRIMARY KEY(chat_id,user_id,role_id));
        CREATE TABLE IF NOT EXISTS stats(
            chat_id INTEGER NOT NULL, user_id INTEGER NOT NULL, messages INTEGER NOT NULL DEFAULT 0,
            joined_at TEXT NOT NULL, PRIMARY KEY(chat_id,user_id));
        CREATE TABLE IF NOT EXISTS achievements(
            chat_id INTEGER NOT NULL, user_id INTEGER NOT NULL, code TEXT NOT NULL,
            PRIMARY KEY(chat_id,user_id,code));
        CREATE TABLE IF NOT EXISTS reminders(
            id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER NOT NULL,
            schedule TEXT NOT NULL, role_id INTEGER, message TEXT NOT NULL,
            next_run TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1,
            created_by INTEGER);
        CREATE TABLE IF NOT EXISTS logs(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL, actor_id INTEGER,
            event TEXT NOT NULL, created_at TEXT NOT NULL);
        """)

        role_columns = {
            row["name"]
            for row in c.execute("PRAGMA table_info(roles)").fetchall()
        }

        if "kind" not in role_columns:
            c.execute("ALTER TABLE roles ADD COLUMN kind TEXT NOT NULL DEFAULT 'public'")
        if "permissions" not in role_columns:
            c.execute("ALTER TABLE roles ADD COLUMN permissions TEXT NOT NULL DEFAULT '{}'")
        if "created_by" not in role_columns:
            c.execute("ALTER TABLE roles ADD COLUMN created_by INTEGER")


def get_language(chat_id):
    with db() as c:
        row = c.execute(
            "SELECT language FROM groupsettings WHERE chat_id=?",
            (chat_id,)
        ).fetchone()

    return row["language"] if row else "en"


def tr(chat_id, key):
    lang = get_language(chat_id)
    return TEXT.get(lang, TEXT["en"]).get(
        key, TEXT["en"].get(key, key)
    )


async def ensure_group(message: Message):
    if message.chat.type == ChatType.PRIVATE:
        await message.answer(tr(message.chat.id, "private"))
        return False

    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO groupsettings(chat_id) VALUES(?)",
            (message.chat.id,)
        )

    return True


async def is_admin(bot: Bot, chat_id: int, user_id: int):
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        return member.status in ("administrator", "creator")
    except Exception:
        return False
def log_event(chat_id, actor_id, event):
    with db() as c:
        c.execute(
            "INSERT INTO logs(chat_id,actor_id,event,created_at) VALUES(?,?,?,?)",
            (chat_id, actor_id, event, datetime.now(TZ).isoformat())
        )


async def has_permission(bot: Bot, chat_id: int, user_id: int, permission: str):
    if await is_admin(bot, chat_id, user_id):
        return True

    with db() as c:
        rows = c.execute(
            """SELECT r.permissions
               FROM members m
               JOIN roles r ON r.id=m.role_id
               WHERE m.chat_id=? AND m.user_id=?""",
            (chat_id, user_id)
        ).fetchall()

    return any(
        json.loads(row["permissions"] or "{}").get(permission, False)
        for row in rows
    )


def find_role(chat_id, name):
    with db() as c:
        role = c.execute(
            "SELECT * FROM roles WHERE chat_id=? AND name=?",
            (chat_id, name.strip())
        ).fetchone()

    return role


def user_role_names(chat_id, user_id):
    with db() as c:
        rows = c.execute(
            """SELECT r.name
               FROM members m
               JOIN roles r ON r.id=m.role_id
               WHERE m.chat_id=? AND m.user_id=?
               ORDER BY r.name""",
            (chat_id, user_id)
        ).fetchall()

    return [row["name"] for row in rows]


def schedule_next(spec, after=None):
    now = after or datetime.now(TZ)
    parts = spec.lower().split()

    if not parts:
        raise ValueError("schedule")

    if parts[0] == "daily" and len(parts) == 2:
        hh, mm = map(int, parts[1].split(":"))
        nxt = now.replace(
            hour=hh, minute=mm, second=0, microsecond=0
        )

        if nxt <= now:
            nxt += timedelta(days=1)

        return nxt

    if parts[0] == "weekly" and len(parts) == 3:
        days = {
            "mon": 0, "tue": 1, "wed": 2,
            "thu": 3, "fri": 4, "sat": 5, "sun": 6
        }

        day = days[parts[1][:3]]
        hh, mm = map(int, parts[2].split(":"))
        delta = (day - now.weekday()) % 7

        nxt = (now + timedelta(days=delta)).replace(
            hour=hh, minute=mm, second=0, microsecond=0
        )

        if nxt <= now:
            nxt += timedelta(days=7)

        return nxt

    raise ValueError("Use daily HH:MM or weekly fri HH:MM")


def next_after_schedule(spec, previous):
    parts = spec.lower().split()

    if parts[0] == "daily":
        return previous + timedelta(days=1)

    if parts[0] == "weekly":
        return previous + timedelta(days=7)

    return schedule_next(spec)


def role_keyboard(chat_id):
    with db() as c:
        roles = c.execute(
            """SELECT id,name FROM roles
               WHERE chat_id=? AND kind='public'
               ORDER BY name""",
            (chat_id,)
        ).fetchall()

    rows = [
        [
            InlineKeyboardButton(
                text=role["name"],
                callback_data=f"role:{role['id']}"
            )
        ]
        for role in roles
    ]

    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None


def panel_keyboard(chat_id):
    labels = {
        "en": ["Roles", "Reminders", "Permissions", "Language", "Logs"],
        "ru": ["Роли", "Напоминания", "Привилегии", "Язык", "Журнал"],
        "kk": ["Рөлдер", "Еске салғыштар", "Құқықтар", "Тіл", "Журнал"],
    }

    names = labels.get(get_language(chat_id), labels["en"])
    keys = ["roles", "reminders", "permissions", "language", "logs"]

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=label,
                    callback_data=f"panel:{key}"
                )
            ]
            for label, key in zip(names, keys)
        ]
    )


@router.message(Command("start"))
async def start(m: Message):
    if m.chat.type != ChatType.PRIVATE:
        with db() as c:
            c.execute(
                "INSERT OR IGNORE INTO groupsettings(chat_id) VALUES(?)",
                (m.chat.id,)
            )

    await m.answer(tr(m.chat.id, "start"))


@router.message(Command("help"))
async def help_cmd(m: Message):
    await m.answer(tr(m.chat.id, "help"))


@router.message(Command("newrole"))
async def new_role(m: Message, bot: Bot):
    if not await ensure_group(m):
        return

    if not await has_permission(
        bot, m.chat.id, m.from_user.id, "manage_roles"
    ):
        await m.answer(tr(m.chat.id, "admin"))
        return

    args = (m.text or "").split(maxsplit=1)

    if len(args) < 2:
        await m.answer(tr(m.chat.id, "newrole_usage"))
        return

    bits = args[1].rsplit(maxsplit=1)

    kind = (
        bits[1].lower()
        if len(bits) == 2 and bits[1].lower() in ("public", "admin")
        else "public"
    )

    name = bits[0] if kind == "admin" or (
        len(bits) == 2 and bits[1].lower() == "public"
    ) else args[1]

    try:
        with db() as c:
            c.execute(
                """INSERT INTO roles(chat_id,name,kind,created_by)
                   VALUES(?,?,?,?)""",
                (m.chat.id, name.strip(), kind, m.from_user.id)
            )
    except sqlite3.IntegrityError:
        await m.answer(tr(m.chat.id, "exists"))
        return

    log_event(
        m.chat.id, m.from_user.id,
        f"Created role {name} ({kind})"
    )

    kind_text = (
        tr(m.chat.id, "role_kind_admin")
        if kind == "admin"
        else tr(m.chat.id, "role_kind_public")
    )

    await m.answer(
        tr(m.chat.id, "created").format(
            html.escape(name), kind_text
        )
    )


@router.message(Command("deleterole"))
async def delete_role(m: Message, bot: Bot):
    if not await ensure_group(m):
        return

    if not await has_permission(
        bot, m.chat.id, m.from_user.id, "manage_roles"
    ):
        await m.answer(tr(m.chat.id, "admin"))
        return

    name = (m.text or "").partition(" ")[2].strip()
    role = find_role(m.chat.id, name)

    if not role:
        await m.answer(tr(m.chat.id, "notfound"))
        return

    with db() as c:
        c.execute(
            "DELETE FROM members WHERE role_id=?",
            (role["id"],)
        )
        c.execute(
            "DELETE FROM roles WHERE id=?",
            (role["id"],)
        )
        c.execute(
            "UPDATE reminders SET role_id=NULL WHERE role_id=?",
            (role["id"],)
        )

    log_event(m.chat.id, m.from_user.id, f"Deleted role {name}")

    await m.answer(
        tr(m.chat.id, "deleted").format(html.escape(name))
    )


@router.message(Command("roles"))
async def roles_cmd(m: Message):
    if not await ensure_group(m):
        return

    kb = role_keyboard(m.chat.id)

    if not kb:
        await m.answer(tr(m.chat.id, "noroles"))
        return

    await m.answer(
        tr(m.chat.id, "roles"),
        reply_markup=kb
    )


@router.callback_query(F.data.startswith("role:"))
async def role_toggle(q: CallbackQuery):
    role_id = int(q.data.split(":")[1])

    with db() as c:
        role = c.execute(
            """SELECT * FROM roles
               WHERE id=? AND chat_id=? AND kind='public'""",
            (role_id, q.message.chat.id)
        ).fetchone()

        if not role:
            await q.answer(
                tr(q.message.chat.id, "role_unavailable"),
                show_alert=True
            )
            return

        exists = c.execute(
            """SELECT 1 FROM members
               WHERE chat_id=? AND user_id=? AND role_id=?""",
            (q.message.chat.id, q.from_user.id, role_id)
        ).fetchone()

        if exists:
            c.execute(
                """DELETE FROM members
                   WHERE chat_id=? AND user_id=? AND role_id=?""",
                (q.message.chat.id, q.from_user.id, role_id)
            )

            msg = tr(q.message.chat.id, "left").format(
                html.escape(role["name"])
            )
        else:
            c.execute(
                "INSERT OR IGNORE INTO members VALUES(?,?,?)",
                (q.message.chat.id, q.from_user.id, role_id)
            )

            msg = tr(q.message.chat.id, "joined").format(
                html.escape(role["name"])
            )

    # В уведомлениях больше нет HTML-тегов <b>.
    await q.answer(msg, show_alert=True)


@router.message(Command("myroles"))
async def my_roles(m: Message):
    names = user_role_names(m.chat.id, m.from_user.id)

    if not names:
        await m.answer(tr(m.chat.id, "myroles_empty"))
        return

    roles = ", ".join(map(html.escape, names))

    await m.answer(
        tr(m.chat.id, "myroles").format(roles)
    )


@router.message(Command("give"))
async def give_role(m: Message, bot: Bot):
    if not await ensure_group(m):
        return

    if not m.reply_to_message or not m.reply_to_message.from_user:
        await m.answer(tr(m.chat.id, "reply"))
        return

    if not await has_permission(
        bot, m.chat.id, m.from_user.id, "manage_roles"
    ):
        await m.answer(tr(m.chat.id, "admin"))
        return

    name = (m.text or "").partition(" ")[2].strip()
    role = find_role(m.chat.id, name)

    if not role:
        await m.answer(tr(m.chat.id, "notfound"))
        return

    sender = await bot.get_chat_member(
        m.chat.id, m.from_user.id
    )

    target_user = m.reply_to_message.from_user

    target = await bot.get_chat_member(
        m.chat.id, target_user.id
    )

    ranks = {
        "creator": 2,
        "administrator": 1,
        "member": 0,
        "restricted": 0,
        "left": -1,
        "kicked": -1
    }

    if (
        ranks.get(target.status, -1) < 0
        or ranks.get(target.status, -1) >= ranks.get(sender.status, -1)
    ):
        await m.answer(tr(m.chat.id, "rank"))
        return

    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO members VALUES(?,?,?)",
            (m.chat.id, target_user.id, role["id"])
        )

    log_event(
        m.chat.id, m.from_user.id,
        f"Gave {name} to {target_user.id}"
    )

    await m.answer(
        tr(m.chat.id, "given").format(
            html.escape(name),
            html.escape(target_user.full_name)
        )
    )


@router.message(Command("ping"))
async def ping_role(m: Message, bot: Bot):
    if not await ensure_group(m):
        return

    if not await has_permission(
        bot, m.chat.id, m.from_user.id, "mention"
    ):
        await m.answer(tr(m.chat.id, "admin"))
        return

    args = (m.text or "").split(maxsplit=1)

    if len(args) < 2:
        await m.answer(tr(m.chat.id, "ping_usage"))
        return

    role_name = args[1].split(maxsplit=1)[0]
    role = find_role(m.chat.id, role_name)

    if not role:
        await m.answer(tr(m.chat.id, "ping"))
        return

    with db() as c:
        users = c.execute(
            """SELECT user_id FROM members
               WHERE chat_id=? AND role_id=?""",
            (m.chat.id, role["id"])
        ).fetchall()

    if not users:
        await m.answer(tr(m.chat.id, "ping"))
        return

    mentions = []

    for user in users[:40]:
        try:
            member = await bot.get_chat_member(
                m.chat.id, user["user_id"]
            )

            if member.status not in ("left", "kicked"):
                mentions.append(
                    f'<a href="tg://user?id={user["user_id"]}">'
                    f'{html.escape(member.user.full_name)}</a>'
                )
        except Exception:
            pass

    if not mentions:
        await m.answer(tr(m.chat.id, "ping"))
        return

    extra = args[1][len(role_name):].strip()

    await m.answer(
        " ".join(mentions)
        + (f"\n\n{html.escape(extra)}" if extra else "")
    )


@router.message(Command("members"))
async def members_cmd(m: Message, bot: Bot):
    if not await ensure_group(m):
        return

    if not await has_permission(
        bot, m.chat.id, m.from_user.id, "view_stats"
    ):
        await m.answer(tr(m.chat.id, "admin"))
        return

    with db() as c:
        roles = c.execute(
            """SELECT id, name FROM roles
               WHERE chat_id=?
               ORDER BY name COLLATE NOCASE""",
            (m.chat.id,)
        ).fetchall()

    if not roles:
        await m.answer(tr(m.chat.id, "members_no_roles"))
        return

    sections = []

    for role in roles:
        with db() as c:
            users = c.execute(
                """SELECT user_id FROM members
                   WHERE chat_id=? AND role_id=?""",
                (m.chat.id, role["id"])
            ).fetchall()

        names = []

        for user in users:
            try:
                member = await bot.get_chat_member(
                    m.chat.id, user["user_id"]
                )

                if member.status not in ("left", "kicked"):
                    names.append(
                        f"• {html.escape(member.user.full_name)}"
                    )
            except Exception:
                continue

        section = (
            f"<b>{html.escape(role['name'])}</b> ({len(names)})\n"
            + (
                "\n".join(names)
                if names
                else tr(m.chat.id, "members_empty")
            )
        )

        sections.append(section)

    output = tr(m.chat.id, "members_title") + "\n\n"

    for section in sections:
        if len(output) + len(section) > 3800:
            await m.answer(output)
            output = ""

        output += section + "\n\n"

    if output.strip():
        await m.answer(output)
@router.message(Command("profile"))
async def profile(m: Message, bot: Bot):
    uid = (
        m.reply_to_message.from_user.id
        if m.reply_to_message and m.reply_to_message.from_user
        else m.from_user.id
    )

    user = (
        m.reply_to_message.from_user
        if m.reply_to_message and m.reply_to_message.from_user
        else m.from_user
    )

    with db() as c:
        s = c.execute(
            "SELECT messages FROM stats WHERE chat_id=? AND user_id=?",
            (m.chat.id, uid)
        ).fetchone()

        achievements_rows = c.execute(
            "SELECT code FROM achievements WHERE chat_id=? AND user_id=?",
            (m.chat.id, uid)
        ).fetchall()

    roles = ", ".join(
        map(html.escape, user_role_names(m.chat.id, uid))
    ) or "—"

    achievements = ", ".join(
        row["code"] for row in achievements_rows
    ) or "—"

    await m.answer(
        tr(m.chat.id, "profile").format(
            html.escape(user.full_name),
            roles,
            s["messages"] if s else 0,
            achievements
        )
    )


@router.message(Command("language"))
async def language(m: Message, bot: Bot):
    if not await ensure_group(m):
        return

    if not await is_admin(bot, m.chat.id, m.from_user.id):
        await m.answer(tr(m.chat.id, "admin"))
        return

    args = (m.text or "").split(maxsplit=1)

    if len(args) == 1:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="🇬🇧 English",
                        callback_data="lang:en"
                    )
                ],
                [
                    InlineKeyboardButton(
                        text="🇷🇺 Русский",
                        callback_data="lang:ru"
                    )
                ],
                [
                    InlineKeyboardButton(
                        text="🇰🇿 Қазақша",
                        callback_data="lang:kk"
                    )
                ]
            ]
        )

        await m.answer(
            tr(m.chat.id, "language_choose"),
            reply_markup=kb
        )
        return

    lang = args[1].lower()

    if lang not in (
        "en", "ru", "kk",
        "kazakh", "russian", "english"
    ):
        await m.answer(tr(m.chat.id, "language_usage"))
        return

    lang = {
        "english": "en",
        "russian": "ru",
        "kazakh": "kk"
    }.get(lang, lang)

    with db() as c:
        c.execute(
            """INSERT INTO groupsettings(chat_id,language)
               VALUES(?,?)
               ON CONFLICT(chat_id)
               DO UPDATE SET language=excluded.language""",
            (m.chat.id, lang)
        )

    await m.answer(tr(m.chat.id, "language"))


@router.callback_query(F.data.startswith("lang:"))
async def set_language(q: CallbackQuery, bot: Bot):
    if not await is_admin(
        bot, q.message.chat.id, q.from_user.id
    ):
        await q.answer(
            tr(q.message.chat.id, "admins_only"),
            show_alert=True
        )
        return

    lang = q.data.split(":")[1]

    with db() as c:
        c.execute(
            """INSERT INTO groupsettings(chat_id,language)
               VALUES(?,?)
               ON CONFLICT(chat_id)
               DO UPDATE SET language=excluded.language""",
            (q.message.chat.id, lang)
        )

    await q.message.edit_text(
        tr(q.message.chat.id, "language")
    )

    await q.answer()


@router.message(Command("panel"))
async def panel(m: Message, bot: Bot):
    if not await ensure_group(m):
        return

    if not await is_admin(bot, m.chat.id, m.from_user.id):
        await m.answer(tr(m.chat.id, "admin"))
        return

    await m.answer(
        tr(m.chat.id, "panel"),
        reply_markup=panel_keyboard(m.chat.id)
    )


@router.callback_query(F.data.startswith("panel:"))
async def panel_action(q: CallbackQuery, bot: Bot):
    if not await is_admin(
        bot, q.message.chat.id, q.from_user.id
    ):
        await q.answer(
            tr(q.message.chat.id, "admins_only"),
            show_alert=True
        )
        return

    section = q.data.split(":")[1]

    if section == "language":
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="🇬🇧 English",
                        callback_data="lang:en"
                    )
                ],
                [
                    InlineKeyboardButton(
                        text="🇷🇺 Русский",
                        callback_data="lang:ru"
                    )
                ],
                [
                    InlineKeyboardButton(
                        text="🇰🇿 Қазақша",
                        callback_data="lang:kk"
                    )
                ]
            ]
        )

        await q.message.edit_text(
            tr(q.message.chat.id, "language_choose"),
            reply_markup=kb
        )

    elif section == "roles":
        with db() as c:
            rows = c.execute(
                "SELECT name,kind FROM roles WHERE chat_id=?",
                (q.message.chat.id,)
            ).fetchall()

        body = "\n".join(
            (
                f"• {html.escape(row['name'])} — "
                f"{tr(q.message.chat.id, 'role_kind_admin') if row['kind'] == 'admin' else tr(q.message.chat.id, 'role_kind_public')}"
            )
            for row in rows
        ) or "—"

        await q.message.edit_text(
            tr(q.message.chat.id, "roles_title") + "\n" + body
        )

    elif section == "reminders":
        await q.message.edit_text(
            tr(q.message.chat.id, "reminder_commands")
        )

    elif section == "permissions":
        await q.message.edit_text(
            tr(q.message.chat.id, "permissions_panel")
            + ", ".join(
                tr(q.message.chat.id, "perm_" + key)
                for key in PERMISSIONS
            )
        )

    elif section == "logs":
        with db() as c:
            rows = c.execute(
                """SELECT event,created_at FROM logs
                   WHERE chat_id=?
                   ORDER BY id DESC LIMIT 10""",
                (q.message.chat.id,)
            ).fetchall()

        await q.message.edit_text(
            "\n".join(
                f"• {html.escape(row['event'])} ({row['created_at'][:16]})"
                for row in rows
            ) or "—"
        )

    await q.answer()


@router.message(Command("setperm"))
async def set_perm(m: Message, bot: Bot):
    if not await ensure_group(m):
        return

    if not await is_admin(bot, m.chat.id, m.from_user.id):
        await m.answer(tr(m.chat.id, "admin"))
        return

    args = (m.text or "").split(maxsplit=3)

    if (
        len(args) != 4
        or args[2] not in PERMISSIONS
        or args[3].lower() not in ("on", "off")
    ):
        await m.answer(
            tr(m.chat.id, "setperm_usage")
            + ", ".join(PERMISSIONS)
        )
        return

    role = find_role(m.chat.id, args[1])

    if not role:
        await m.answer(tr(m.chat.id, "notfound"))
        return

    permissions = json.loads(role["permissions"] or "{}")
    permissions[args[2]] = args[3].lower() == "on"

    with db() as c:
        c.execute(
            "UPDATE roles SET permissions=? WHERE id=?",
            (json.dumps(permissions), role["id"])
        )

    log_event(
        m.chat.id, m.from_user.id,
        f"Changed permission {args[2]} for {role['name']}"
    )

    await m.answer(tr(m.chat.id, "permission_updated"))


@router.message(Command("reminders"))
async def reminders(m: Message, bot: Bot):
    if not await ensure_group(m):
        return

    if not await has_permission(
        bot, m.chat.id, m.from_user.id, "manage_reminders"
    ):
        await m.answer(tr(m.chat.id, "admin"))
        return

    with db() as c:
        rows = c.execute(
            """SELECT id,schedule,message,next_run,active
               FROM reminders
               WHERE chat_id=?
               ORDER BY id""",
            (m.chat.id,)
        ).fetchall()

    body = "\n".join(
        (
            f"#{row['id']} "
            f"[{'ON' if row['active'] else 'OFF'}] "
            f"{row['schedule']} — "
            f"{html.escape(row['message'][:70])} — "
            f"next {row['next_run'][:16]}"
        )
        for row in rows
    ) or "—"

    await m.answer(
        tr(m.chat.id, "reminders").format(body)
    )


@router.message(Command("newreminder"))
async def new_reminder(m: Message, bot: Bot):
    if not await ensure_group(m):
        return

    if not await has_permission(
        bot, m.chat.id, m.from_user.id, "manage_reminders"
    ):
        await m.answer(tr(m.chat.id, "admin"))
        return

    raw = (m.text or "").partition(" ")[2]

    if "|" not in raw:
        await m.answer(tr(m.chat.id, "reminder_help"))
        return

    left, msg = [
        part.strip()
        for part in raw.split("|", 1)
    ]

    role_id = None
    match = re.search(r"\s+role:(.+)$", left, re.I)

    if match:
        role = find_role(
            m.chat.id,
            match.group(1).strip()
        )

        if not role:
            await m.answer(tr(m.chat.id, "notfound"))
            return

        role_id = role["id"]
        left = left[:match.start()].strip()

    try:
        nxt = schedule_next(left)
    except Exception:
        await m.answer(tr(m.chat.id, "reminder_help"))
        return

    with db() as c:
        cur = c.execute(
            """INSERT INTO reminders
               (chat_id,schedule,role_id,message,next_run,created_by)
               VALUES(?,?,?,?,?,?)""",
            (
                m.chat.id,
                left,
                role_id,
                msg,
                nxt.isoformat(),
                m.from_user.id
            )
        )

        reminder_id = cur.lastrowid

    log_event(
        m.chat.id, m.from_user.id,
        f"Created reminder #{reminder_id}"
    )

    await m.answer(
        tr(m.chat.id, "reminder_created").format(
            reminder_id,
            nxt.strftime("%Y-%m-%d %H:%M")
        )
    )


@router.message(Command("deletereminder"))
async def delete_reminder(m: Message, bot: Bot):
    if not await ensure_group(m):
        return

    if not await has_permission(
        bot, m.chat.id, m.from_user.id, "manage_reminders"
    ):
        await m.answer(tr(m.chat.id, "admin"))
        return

    try:
        reminder_id = int(
            (m.text or "").split(maxsplit=1)[1]
        )
    except Exception:
        await m.answer(
            tr(m.chat.id, "delete_reminder_usage")
        )
        return

    with db() as c:
        cur = c.execute(
            "DELETE FROM reminders WHERE id=? AND chat_id=?",
            (reminder_id, m.chat.id)
        )

    if cur.rowcount:
        log_event(
            m.chat.id, m.from_user.id,
            f"Deleted reminder #{reminder_id}"
        )

        await m.answer(
            tr(m.chat.id, "reminder_deleted").format(reminder_id)
        )
    else:
        await m.answer(
            tr(m.chat.id, "reminder_not_found")
        )


@router.message(Command("editreminder"))
async def edit_reminder(m: Message, bot: Bot):
    if not await ensure_group(m):
        return

    if not await has_permission(
        bot, m.chat.id, m.from_user.id, "manage_reminders"
    ):
        await m.answer(tr(m.chat.id, "admin"))
        return

    raw = (m.text or "").partition(" ")[2]

    try:
        reminder_id_text, rest = raw.split("|", 1)
        schedule, msg = rest.split("|", 1)

        reminder_id = int(reminder_id_text.strip())
        schedule = schedule.strip()
        msg = msg.strip()

        nxt = schedule_next(schedule)

    except Exception:
        await m.answer(
            tr(m.chat.id, "edit_reminder_usage")
        )
        return

    with db() as c:
        cur = c.execute(
            """UPDATE reminders
               SET schedule=?,message=?,next_run=?,active=1
               WHERE id=? AND chat_id=?""",
            (
                schedule,
                msg,
                nxt.isoformat(),
                reminder_id,
                m.chat.id
            )
        )

    await m.answer(
        tr(m.chat.id, "reminder_updated")
        if cur.rowcount
        else tr(m.chat.id, "reminder_not_found")
    )


@router.message(Command("logs"))
async def logs_cmd(m: Message, bot: Bot):
    if not await ensure_group(m):
        return

    if not await has_permission(
        bot, m.chat.id, m.from_user.id, "view_stats"
    ):
        await m.answer(tr(m.chat.id, "admin"))
        return

    with db() as c:
        rows = c.execute(
            """SELECT event,created_at FROM logs
               WHERE chat_id=?
               ORDER BY id DESC LIMIT 15""",
            (m.chat.id,)
        ).fetchall()

    body = "\n".join(
        f"• {html.escape(row['event'])} — {row['created_at'][:16]}"
        for row in rows
    ) or "—"

    await m.answer(
        tr(m.chat.id, "logs").format(body)
    )


@router.message(F.chat.type.in_({ChatType.GROUP, ChatType.SUPERGROUP}))
async def count_messages(m: Message):
    if not m.from_user or m.from_user.is_bot:
        return

    with db() as c:
        c.execute(
            """INSERT OR IGNORE INTO stats
               (chat_id,user_id,messages,joined_at)
               VALUES(?,?,0,?)""",
            (
                m.chat.id,
                m.from_user.id,
                datetime.now(TZ).isoformat()
            )
        )

        c.execute(
            """UPDATE stats
               SET messages=messages+1
               WHERE chat_id=? AND user_id=?""",
            (m.chat.id, m.from_user.id)
        )

        row = c.execute(
            """SELECT messages FROM stats
               WHERE chat_id=? AND user_id=?""",
            (m.chat.id, m.from_user.id)
        ).fetchone()

        if row and row["messages"] >= 100:
            c.execute(
                "INSERT OR IGNORE INTO achievements VALUES(?,?,?)",
                (m.chat.id, m.from_user.id, "100 messages")
            )


async def reminder_worker(bot: Bot):
    while True:
        now = datetime.now(TZ)

        with db() as c:
            due = c.execute(
                """SELECT * FROM reminders
                   WHERE active=1 AND next_run<=?""",
                (now.isoformat(),)
            ).fetchall()

        for reminder in due:
            try:
                if reminder["role_id"]:
                    with db() as c:
                        users = c.execute(
                            """SELECT user_id FROM members
                               WHERE chat_id=? AND role_id=?""",
                            (
                                reminder["chat_id"],
                                reminder["role_id"]
                            )
                        ).fetchall()

                    mentions = []

                    for user in users[:40]:
                        try:
                            member = await bot.get_chat_member(
                                reminder["chat_id"],
                                user["user_id"]
                            )

                            if member.status not in ("left", "kicked"):
                                mentions.append(
                                    f'<a href="tg://user?id={user["user_id"]}">'
                                    f'{html.escape(member.user.full_name)}</a>'
                                )
                        except Exception:
                            pass

                    message_text = (
                        " ".join(mentions)
                        + "\n\n"
                        + html.escape(reminder["message"])
                    )
                else:
                    message_text = html.escape(
                        reminder["message"]
                    )

                await bot.send_message(
                    reminder["chat_id"],
                    message_text or html.escape(reminder["message"])
                )

            except Exception:
                pass

            try:
                previous = datetime.fromisoformat(
                    reminder["next_run"]
                )

                nxt = next_after_schedule(
                    reminder["schedule"],
                    previous
                )

                with db() as c:
                    c.execute(
                        "UPDATE reminders SET next_run=? WHERE id=?",
                        (nxt.isoformat(), reminder["id"])
                    )

            except Exception:
                with db() as c:
                    c.execute(
                        "UPDATE reminders SET active=0 WHERE id=?",
                        (reminder["id"],)
                    )

        await asyncio.sleep(20)


async def main():
    init_db()

    bot = Bot(
        TOKEN,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML
        )
    )

    dp = Dispatcher()
    dp.include_router(router)

    await bot.set_my_commands([
        BotCommand(command="start", description="Start bot"),
        BotCommand(command="help", description="Help"),
        BotCommand(command="newrole", description="Create a role"),
        BotCommand(command="deleterole", description="Delete a role"),
        BotCommand(command="roles", description="Browse open roles"),
        BotCommand(command="myroles", description="Show your roles"),
        BotCommand(command="give", description="Assign role by reply"),
        BotCommand(command="ping", description="Mention role members"),
        BotCommand(command="members", description="List role members"),
        BotCommand(command="profile", description="Show profile"),
        BotCommand(command="language", description="Set group language"),
        BotCommand(command="panel", description="Open settings panel"),
        BotCommand(command="reminders", description="List reminders"),
        BotCommand(command="newreminder", description="Create reminder"),
        BotCommand(command="editreminder", description="Edit reminder"),
        BotCommand(command="deletereminder", description="Delete reminder"),
        BotCommand(command="logs", description="View event log"),
    ])

    await bot.set_my_commands([
        BotCommand(command="start", description="Запустить бота"),
        BotCommand(command="help", description="Помощь"),
        BotCommand(command="newrole", description="Создать роль"),
        BotCommand(command="deleterole", description="Удалить роль"),
        BotCommand(command="roles", description="Открытые роли"),
        BotCommand(command="myroles", description="Мои роли"),
        BotCommand(command="give", description="Выдать роль ответом"),
        BotCommand(command="ping", description="Упомянуть участников роли"),
        BotCommand(command="members", description="Участники с ролями"),
        BotCommand(command="profile", description="Показать профиль"),
        BotCommand(command="language", description="Язык группы"),
        BotCommand(command="panel", description="Панель управления"),
        BotCommand(command="reminders", description="Список напоминаний"),
        BotCommand(command="newreminder", description="Создать напоминание"),
        BotCommand(command="editreminder", description="Изменить напоминание"),
        BotCommand(command="deletereminder", description="Удалить напоминание"),
        BotCommand(command="logs", description="Журнал событий"),
    ], language_code="ru")

    await bot.set_my_commands([
        BotCommand(command="start", description="Ботты іске қосу"),
        BotCommand(command="help", description="Көмек"),
        BotCommand(command="newrole", description="Рөл құру"),
        BotCommand(command="deleterole", description="Рөлді жою"),
        BotCommand(command="roles", description="Ашық рөлдер"),
        BotCommand(command="myroles", description="Рөлдерім"),
        BotCommand(command="give", description="Рөл беру"),
        BotCommand(command="ping", description="Рөл мүшелерін белгілеу"),
        BotCommand(command="members", description="Рөлдері бар мүшелер"),
        BotCommand(command="profile", description="Профильді көрсету"),
        BotCommand(command="language", description="Топ тілі"),
        BotCommand(command="panel", description="Басқару панелі"),
        BotCommand(command="reminders", description="Еске салғыштар тізімі"),
        BotCommand(command="newreminder", description="Еске салғыш құру"),
        BotCommand(command="editreminder", description="Еске салғышты өзгерту"),
        BotCommand(command="deletereminder", description="Еске салғышты жою"),
        BotCommand(command="logs", description="Оқиғалар журналы"),
    ], language_code="kk")

    worker = asyncio.create_task(
        reminder_worker(bot)
    )

    try:
        await dp.start_polling(bot)
    finally:
        worker.cancel()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())