
import logging
import os
import sqlite3
from contextlib import closing
from datetime import datetime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardRemove, Update
from telegram.constants import ParseMode
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    PicklePersistence,
    filters,
)

logging.basicConfig(format="%(asctime)s %(name)s %(levelname)s %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "0"))
PHONE_NUMBER = os.getenv("PHONE_NUMBER", "0657772237")
THANK_YOU_ANIMATION = os.getenv("THANK_YOU_ANIMATION", "").strip()
DB_PATH = os.getenv("DB_PATH", "thundermind_library.db")

(
    CHOOSE_LANGUAGE,
    CHOOSE_SERVICE,
    EXPOSE_MEMBER_INPUT,
    EXPOSE_MEMBER_ACTION,
    EXPOSE_TITLE,
    EXPOSE_PROFESSOR,
    EXPOSE_SPECIALTY,
    EXPOSE_TYPE,
    EXPOSE_OTHER_TYPE,
    MEMOIRE_TITLE,
    MEMOIRE_MEMBER_INPUT,
    MEMOIRE_MEMBER_ACTION,
    MEMOIRE_PHONE,
    MEMOIRE_SPECIALTY,
    OTHER_TITLE,
    OTHER_DESCRIPTION,
    OTHER_SPECIALTY,
    DEADLINE_CHOICE,
    DEADLINE_DATE,
    DEADLINE_TIME,
) = range(20)

SERVICE_EXPOSE = "expose"
SERVICE_MEMOIRE = "memoire"
SERVICE_OTHER = "other"
LANGUAGES = {"en", "fr", "ar"}

TEXTS = {
    "en": {
        "welcome": "Welcome to *ThunderMind Library*.",
        "service_prompt": "Choose what you want:",
        "service_expose": "Exposé",
        "service_memoire": "Mémoire",
        "service_other": "Other services",
        "cancelled": "Operation cancelled. Send /start to begin again.",
        "ask_first_member": "Enter the 1st member of the group.",
        "ask_next_member": "Enter another member name.",
        "member_options": "Choose an option:",
        "add_another_member": "Add another member",
        "next": "Next",
        "ask_expose_title": "Enter the project title.",
        "ask_expose_professor": "Enter the professor name.",
        "ask_specialty": "Enter your spécialité.",
        "ask_expose_type": "Choose the required type(s).",
        "type_pdf": "PDF",
        "type_ppt": "PPT",
        "type_pdf_ppt": "PDF + PPT",
        "type_other": "Other type",
        "ask_expose_other_type": "Write the other type you want.",
        "ask_memoire_title": "Enter the mémoire title.",
        "ask_memoire_phone": "Enter the phone number.",
        "ask_other_title": "Enter the title.",
        "ask_other_description": "Enter the description.",
        "ask_deadline_choice": "Choose deadline option:",
        "deadline_date_btn": "Date",
        "deadline_time_btn": "Time",
        "deadline_no": "No deadline",
        "ask_deadline_date": "Enter the deadline date in this format: YYYY-MM-DD",
        "ask_deadline_time": "Enter the time in this format: HH:MM",
        "invalid_date": "Invalid date. Use this format: YYYY-MM-DD",
        "invalid_time": "Invalid time. Use this format: HH:MM",
        "thank_you": "Thank you for choosing ThunderMind. We are excited to meet your expectations.",
        "call_msg": "If you are in a hurry, you can call the following number:",
        "submitted": "Your request has been sent successfully.",
        "admin_reply_hint": "Reply to this request message to answer the user.",
        "admin_reply_sent": "Your reply was sent to the user.",
        "user_reply_prefix": "Reply from ThunderMind Library:",
        "request_id": "Request ID",
        "deadline_none": "No deadline",
        "summary_title": "Request summary",
        "new_project": "New project",
        "thats_all": "That's all",
        "done_message": "Okay. If you need anything else later, send /start.",
        "lang_saved": "Your language has been saved.",
    },
    "fr": {
        "welcome": "Bienvenue chez *ThunderMind Library*.",
        "service_prompt": "Choisissez ce que vous voulez :",
        "service_expose": "Exposé",
        "service_memoire": "Mémoire",
        "service_other": "Autres services",
        "cancelled": "Opération annulée. Envoyez /start pour recommencer.",
        "ask_first_member": "Entrez le 1er membre du groupe.",
        "ask_next_member": "Entrez un autre nom de membre.",
        "member_options": "Choisissez une option :",
        "add_another_member": "Ajouter un autre membre",
        "next": "Suivant",
        "ask_expose_title": "Entrez le titre du projet.",
        "ask_expose_professor": "Entrez le nom du professeur.",
        "ask_specialty": "Entrez votre spécialité.",
        "ask_expose_type": "Choisissez le(s) type(s) demandé(s).",
        "type_pdf": "PDF",
        "type_ppt": "PPT",
        "type_pdf_ppt": "PDF + PPT",
        "type_other": "Autre type",
        "ask_expose_other_type": "Écrivez le type souhaité.",
        "ask_memoire_title": "Entrez le titre du mémoire.",
        "ask_memoire_phone": "Entrez le numéro de téléphone.",
        "ask_other_title": "Entrez le titre.",
        "ask_other_description": "Entrez la description.",
        "ask_deadline_choice": "Choisissez l'option de deadline :",
        "deadline_date_btn": "Date",
        "deadline_time_btn": "Heure",
        "deadline_no": "Pas de deadline",
        "ask_deadline_date": "Entrez la date limite au format : YYYY-MM-DD",
        "ask_deadline_time": "Entrez l'heure au format : HH:MM",
        "invalid_date": "Date invalide. Utilisez le format : YYYY-MM-DD",
        "invalid_time": "Heure invalide. Utilisez le format : HH:MM",
        "thank_you": "Merci d’avoir choisi ThunderMind. Nous sommes ravis de répondre à vos attentes.",
        "call_msg": "Si vous êtes pressé, vous pouvez appeler le numéro suivant :",
        "submitted": "Votre demande a été envoyée avec succès.",
        "admin_reply_hint": "Répondez à ce message de demande pour répondre à l'utilisateur.",
        "admin_reply_sent": "Votre réponse a été envoyée à l'utilisateur.",
        "user_reply_prefix": "Réponse de ThunderMind Library :",
        "request_id": "ID de demande",
        "deadline_none": "Pas de deadline",
        "summary_title": "Résumé de la demande",
        "new_project": "Nouveau projet",
        "thats_all": "C'est tout",
        "done_message": "D'accord. Si vous avez besoin d'autre chose plus tard, envoyez /start.",
        "lang_saved": "Votre langue a été enregistrée.",
    },
    "ar": {
        "welcome": "أهلاً بك في *ThunderMind Library*.",
        "service_prompt": "اختر ما تريده:",
        "service_expose": "Exposé",
        "service_memoire": "Mémoire",
        "service_other": "خدمات أخرى",
        "cancelled": "تم إلغاء العملية. أرسل /start للبدء من جديد.",
        "ask_first_member": "أدخل العضو الأول في المجموعة.",
        "ask_next_member": "أدخل اسم عضو آخر.",
        "member_options": "اختر أحد الخيارات:",
        "add_another_member": "إضافة عضو آخر",
        "next": "التالي",
        "ask_expose_title": "أدخل عنوان المشروع.",
        "ask_expose_professor": "أدخل اسم الأستاذ.",
        "ask_specialty": "أدخل التخصص.",
        "ask_expose_type": "اختر النوع المطلوب.",
        "type_pdf": "PDF",
        "type_ppt": "PPT",
        "type_pdf_ppt": "PDF + PPT",
        "type_other": "نوع آخر",
        "ask_expose_other_type": "اكتب النوع الآخر الذي تريده.",
        "ask_memoire_title": "أدخل عنوان المذكرة.",
        "ask_memoire_phone": "أدخل رقم الهاتف.",
        "ask_other_title": "أدخل العنوان.",
        "ask_other_description": "أدخل الوصف.",
        "ask_deadline_choice": "اختر خيار الموعد النهائي:",
        "deadline_date_btn": "تاريخ",
        "deadline_time_btn": "وقت",
        "deadline_no": "لا يوجد موعد نهائي",
        "ask_deadline_date": "أدخل التاريخ بهذا الشكل: YYYY-MM-DD",
        "ask_deadline_time": "أدخل الوقت بهذا الشكل: HH:MM",
        "invalid_date": "تاريخ غير صالح. استخدم الشكل: YYYY-MM-DD",
        "invalid_time": "وقت غير صالح. استخدم الشكل: HH:MM",
        "thank_you": "شكراً لاختيارك ThunderMind. نحن متحمسون لتلبية توقعاتك.",
        "call_msg": "إذا كنت مستعجلاً يمكنك الاتصال بالرقم التالي:",
        "submitted": "تم إرسال طلبك بنجاح.",
        "admin_reply_hint": "قم بالرد على رسالة الطلب هذه لإرسال رد إلى المستخدم.",
        "admin_reply_sent": "تم إرسال ردك إلى المستخدم.",
        "user_reply_prefix": "رد من ThunderMind Library:",
        "request_id": "رقم الطلب",
        "deadline_none": "لا يوجد موعد نهائي",
        "summary_title": "ملخص الطلب",
        "new_project": "مشروع جديد",
        "thats_all": "هذا كل شيء",
        "done_message": "حسنًا. إذا احتجت أي شيء لاحقًا أرسل /start.",
        "lang_saved": "تم حفظ لغتك.",
    },
}

def init_db():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, language TEXT)")
        cur.execute("""CREATE TABLE IF NOT EXISTS requests (
            request_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            service TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at TEXT NOT NULL,
            admin_message_id INTEGER
        )""")
        conn.commit()

def get_user_language(user_id: int):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute("SELECT language FROM users WHERE user_id = ?", (user_id,))
        row = cur.fetchone()
        return row[0] if row else None

def save_user_language(user_id: int, language: str):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute("""INSERT INTO users(user_id, language) VALUES(?, ?)
            ON CONFLICT(user_id) DO UPDATE SET language = excluded.language""", (user_id, language))
        conn.commit()

def create_request_record(user_id: int, service: str, payload: str) -> int:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute("INSERT INTO requests(user_id, service, payload, created_at) VALUES (?, ?, ?, ?)",
                    (user_id, service, payload, datetime.utcnow().isoformat()))
        rid = cur.lastrowid
        conn.commit()
        return int(rid)

def link_admin_message(request_id: int, admin_message_id: int):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute("UPDATE requests SET admin_message_id = ? WHERE request_id = ?", (admin_message_id, request_id))
        conn.commit()

def get_user_id_by_admin_message(admin_message_id: int):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM requests WHERE admin_message_id = ?", (admin_message_id,))
        row = cur.fetchone()
        return int(row[0]) if row else None

def t(lang: str, key: str) -> str:
    return TEXTS[lang if lang in LANGUAGES else "en"][key]

def get_lang(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    lang = context.user_data.get("lang")
    if lang in LANGUAGES:
        return lang
    stored = get_user_language(update.effective_user.id)
    if stored in LANGUAGES:
        context.user_data["lang"] = stored
        return stored
    return "en"

def clear_form_data(context: ContextTypes.DEFAULT_TYPE):
    for key in ["service", "members", "title", "professor", "types", "phone", "description", "specialty", "deadline_date", "deadline_time"]:
        context.user_data.pop(key, None)

def ensure_members_list(context: ContextTypes.DEFAULT_TYPE):
    context.user_data.setdefault("members", [])

def language_keyboard():
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("English", callback_data="lang:en"),
        InlineKeyboardButton("Français", callback_data="lang:fr"),
        InlineKeyboardButton("العربية", callback_data="lang:ar"),
    ]])

def service_buttons(lang: str):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(lang, "service_expose"), callback_data="service:expose")],
        [InlineKeyboardButton(t(lang, "service_memoire"), callback_data="service:memoire")],
        [InlineKeyboardButton(t(lang, "service_other"), callback_data="service:other")],
    ])

def member_action_buttons(lang: str, prefix: str):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(t(lang, "add_another_member"), callback_data=f"{prefix}:add"),
        InlineKeyboardButton(t(lang, "next"), callback_data=f"{prefix}:next"),
    ]])

def type_buttons(lang: str):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(lang, "type_pdf"), callback_data="type:pdf")],
        [InlineKeyboardButton(t(lang, "type_ppt"), callback_data="type:ppt")],
        [InlineKeyboardButton(t(lang, "type_pdf_ppt"), callback_data="type:pdf_ppt")],
        [InlineKeyboardButton(t(lang, "type_other"), callback_data="type:other")],
    ])

def deadline_buttons(lang: str):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(lang, "deadline_date_btn"), callback_data="deadline:date")],
        [InlineKeyboardButton(t(lang, "deadline_time_btn"), callback_data="deadline:time")],
        [InlineKeyboardButton(t(lang, "deadline_no"), callback_data="deadline:none")],
    ])

def final_buttons(lang: str):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(t(lang, "new_project"), callback_data="final:new"),
        InlineKeyboardButton(t(lang, "thats_all"), callback_data="final:done"),
    ]])

def service_label(lang: str, service: str) -> str:
    return {
        SERVICE_EXPOSE: t(lang, "service_expose"),
        SERVICE_MEMOIRE: t(lang, "service_memoire"),
        SERVICE_OTHER: t(lang, "service_other"),
    }[service]

def format_members(members):
    return ", ".join(members) if members else "-"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    clear_form_data(context)
    stored = get_user_language(update.effective_user.id)
    if stored in LANGUAGES:
        context.user_data["lang"] = stored
        await update.message.reply_text(f"{t(stored, 'welcome')}\n\n{t(stored, 'service_prompt')}",
                                        parse_mode=ParseMode.MARKDOWN, reply_markup=ReplyKeyboardRemove())
        await update.message.reply_text(t(stored, "service_prompt"), reply_markup=service_buttons(stored))
        return CHOOSE_SERVICE
    await update.message.reply_text("Choose language / Choisissez votre langue / اختر لغتك:",
                                    reply_markup=language_keyboard())
    return CHOOSE_LANGUAGE

async def choose_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    lang = query.data.split(":", 1)[1]
    context.user_data["lang"] = lang
    save_user_language(update.effective_user.id, lang)
    await query.message.reply_text(f"{t(lang, 'lang_saved')}\n\n{t(lang, 'welcome')}", parse_mode=ParseMode.MARKDOWN)
    await query.message.reply_text(t(lang, "service_prompt"), reply_markup=service_buttons(lang))
    return CHOOSE_SERVICE

async def choose_service(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    lang = get_lang(update, context)
    clear_form_data(context)
    service = query.data.split(":", 1)[1]
    context.user_data["service"] = service
    if service == SERVICE_EXPOSE:
        context.user_data["members"] = []
        await query.message.reply_text(t(lang, "ask_first_member"))
        return EXPOSE_MEMBER_INPUT
    if service == SERVICE_MEMOIRE:
        await query.message.reply_text(t(lang, "ask_memoire_title"))
        return MEMOIRE_TITLE
    await query.message.reply_text(t(lang, "ask_other_title"))
    return OTHER_TITLE

async def expose_member_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    ensure_members_list(context)
    name = update.message.text.strip()
    if name:
        context.user_data["members"].append(name)
    await update.message.reply_text(t(lang, "member_options"), reply_markup=member_action_buttons(lang, "expose_member"))
    return EXPOSE_MEMBER_ACTION

async def expose_member_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    lang = get_lang(update, context)
    action = query.data.split(":", 1)[1]
    if action == "add":
        await query.message.reply_text(t(lang, "ask_next_member"))
        return EXPOSE_MEMBER_INPUT
    await query.message.reply_text(t(lang, "ask_expose_title"))
    return EXPOSE_TITLE

async def expose_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["title"] = update.message.text.strip()
    await update.message.reply_text(t(get_lang(update, context), "ask_expose_professor"))
    return EXPOSE_PROFESSOR

async def expose_professor(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["professor"] = update.message.text.strip()
    await update.message.reply_text(t(get_lang(update, context), "ask_specialty"))
    return EXPOSE_SPECIALTY

async def expose_specialty(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    context.user_data["specialty"] = update.message.text.strip()
    await update.message.reply_text(t(lang, "ask_expose_type"), reply_markup=type_buttons(lang))
    return EXPOSE_TYPE

async def expose_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    lang = get_lang(update, context)
    val = query.data.split(":", 1)[1]
    if val == "pdf":
        context.user_data["types"] = "PDF"
    elif val == "ppt":
        context.user_data["types"] = "PPT"
    elif val == "pdf_ppt":
        context.user_data["types"] = "PDF + PPT"
    else:
        await query.message.reply_text(t(lang, "ask_expose_other_type"))
        return EXPOSE_OTHER_TYPE
    await query.message.reply_text(t(lang, "ask_deadline_choice"), reply_markup=deadline_buttons(lang))
    return DEADLINE_CHOICE

async def expose_other_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    context.user_data["types"] = f"Other: {update.message.text.strip()}"
    await update.message.reply_text(t(lang, "ask_deadline_choice"), reply_markup=deadline_buttons(lang))
    return DEADLINE_CHOICE

async def memoire_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    context.user_data["title"] = update.message.text.strip()
    context.user_data["members"] = []
    await update.message.reply_text(t(lang, "ask_first_member"))
    return MEMOIRE_MEMBER_INPUT

async def memoire_member_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    ensure_members_list(context)
    name = update.message.text.strip()
    if name:
        context.user_data["members"].append(name)
    await update.message.reply_text(t(lang, "member_options"), reply_markup=member_action_buttons(lang, "memoire_member"))
    return MEMOIRE_MEMBER_ACTION

async def memoire_member_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    lang = get_lang(update, context)
    action = query.data.split(":", 1)[1]
    if action == "add":
        await query.message.reply_text(t(lang, "ask_next_member"))
        return MEMOIRE_MEMBER_INPUT
    await query.message.reply_text(t(lang, "ask_memoire_phone"))
    return MEMOIRE_PHONE

async def memoire_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    context.user_data["phone"] = update.message.text.strip()
    await update.message.reply_text(t(lang, "ask_specialty"))
    return MEMOIRE_SPECIALTY

async def memoire_specialty(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    context.user_data["specialty"] = update.message.text.strip()
    await update.message.reply_text(t(lang, "ask_deadline_choice"), reply_markup=deadline_buttons(lang))
    return DEADLINE_CHOICE

async def other_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    context.user_data["title"] = update.message.text.strip()
    await update.message.reply_text(t(lang, "ask_other_description"))
    return OTHER_DESCRIPTION

async def other_description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    context.user_data["description"] = update.message.text.strip()
    await update.message.reply_text(t(lang, "ask_specialty"))
    return OTHER_SPECIALTY

async def other_specialty(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    context.user_data["specialty"] = update.message.text.strip()
    await update.message.reply_text(t(lang, "ask_deadline_choice"), reply_markup=deadline_buttons(lang))
    return DEADLINE_CHOICE

def valid_date(value: str) -> bool:
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False

def valid_time(value: str) -> bool:
    try:
        datetime.strptime(value, "%H:%M")
        return True
    except ValueError:
        return False

async def deadline_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    lang = get_lang(update, context)
    action = query.data.split(":", 1)[1]
    if action == "none":
        context.user_data["deadline_date"] = None
        context.user_data["deadline_time"] = None
        return await finalize_request(update, context)
    if action == "date":
        context.user_data["deadline_time"] = None
        await query.message.reply_text(t(lang, "ask_deadline_date"))
        return DEADLINE_DATE
    context.user_data["deadline_date"] = None
    await query.message.reply_text(t(lang, "ask_deadline_time"))
    return DEADLINE_TIME

async def deadline_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    value = update.message.text.strip()
    if not valid_date(value):
        await update.message.reply_text(t(lang, "invalid_date"))
        return DEADLINE_DATE
    context.user_data["deadline_date"] = value
    return await finalize_request(update, context)

async def deadline_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    value = update.message.text.strip()
    if not valid_time(value):
        await update.message.reply_text(t(lang, "invalid_time"))
        return DEADLINE_TIME
    context.user_data["deadline_time"] = value
    return await finalize_request(update, context)

def compose_user_summary(lang: str, service: str, data: dict) -> str:
    if data.get("deadline_date") and data.get("deadline_time"):
        deadline = f"{data['deadline_date']} {data['deadline_time']}"
    elif data.get("deadline_date"):
        deadline = data["deadline_date"]
    elif data.get("deadline_time"):
        deadline = data["deadline_time"]
    else:
        deadline = t(lang, "deadline_none")
    lines = [f"*{t(lang, 'summary_title')}*", f"*Service:* {service_label(lang, service)}"]
    if service == SERVICE_EXPOSE:
        lines += [
            f"*Members:* {format_members(data.get('members'))}",
            f"*Project title:* {data.get('title', '-')}",
            f"*Professor:* {data.get('professor', '-')}",
            f"*Specialty:* {data.get('specialty', '-')}",
            f"*Type:* {data.get('types', '-')}",
        ]
    elif service == SERVICE_MEMOIRE:
        lines += [
            f"*Title:* {data.get('title', '-')}",
            f"*Members:* {format_members(data.get('members'))}",
            f"*Phone:* {data.get('phone', '-')}",
            f"*Specialty:* {data.get('specialty', '-')}",
        ]
    else:
        lines += [
            f"*Title:* {data.get('title', '-')}",
            f"*Description:* {data.get('description', '-')}",
            f"*Specialty:* {data.get('specialty', '-')}",
        ]
    lines.append(f"*Deadline:* {deadline}")
    return "\n".join(lines)

def compose_admin_message(lang: str, request_id: int, user_id: int, username: str, service: str, data: dict) -> str:
    if data.get("deadline_date") and data.get("deadline_time"):
        deadline = f"{data['deadline_date']} {data['deadline_time']}"
    elif data.get("deadline_date"):
        deadline = data["deadline_date"]
    elif data.get("deadline_time"):
        deadline = data["deadline_time"]
    else:
        deadline = t(lang, "deadline_none")
    lines = [
        "📥 *ThunderMind Library — New Request*",
        f"*{t(lang, 'request_id')}:* `{request_id}`",
        f"*User ID:* `{user_id}`",
        f"*Username:* @{username}" if username else "*Username:* -",
        f"*Language:* {lang}",
        f"*Service:* {service_label(lang, service)}",
    ]
    if service == SERVICE_EXPOSE:
        lines += [
            f"*Members:* {format_members(data.get('members'))}",
            f"*Project title:* {data.get('title', '-')}",
            f"*Professor:* {data.get('professor', '-')}",
            f"*Specialty:* {data.get('specialty', '-')}",
            f"*Type:* {data.get('types', '-')}",
        ]
    elif service == SERVICE_MEMOIRE:
        lines += [
            f"*Title:* {data.get('title', '-')}",
            f"*Members:* {format_members(data.get('members'))}",
            f"*Phone:* {data.get('phone', '-')}",
            f"*Specialty:* {data.get('specialty', '-')}",
        ]
    else:
        lines += [
            f"*Title:* {data.get('title', '-')}",
            f"*Description:* {data.get('description', '-')}",
            f"*Specialty:* {data.get('specialty', '-')}",
        ]
    lines += [f"*Deadline:* {deadline}", "", "↩️ " + t(lang, "admin_reply_hint")]
    return "\n".join(lines)

async def finalize_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    service = context.user_data["service"]
    user_id = update.effective_user.id
    username = update.effective_user.username
    payload = {
        "members": context.user_data.get("members"),
        "title": context.user_data.get("title"),
        "professor": context.user_data.get("professor"),
        "types": context.user_data.get("types"),
        "phone": context.user_data.get("phone"),
        "description": context.user_data.get("description"),
        "specialty": context.user_data.get("specialty"),
        "deadline_date": context.user_data.get("deadline_date"),
        "deadline_time": context.user_data.get("deadline_time"),
    }
    request_id = create_request_record(user_id, service, repr(payload))
    sent = await context.bot.send_message(chat_id=ADMIN_CHAT_ID,
                                          text=compose_admin_message(lang, request_id, user_id, username, service, payload),
                                          parse_mode=ParseMode.MARKDOWN)
    link_admin_message(request_id, sent.message_id)

    target = update.callback_query.message if update.callback_query else update.message
    await target.reply_text(compose_user_summary(lang, service, payload), parse_mode=ParseMode.MARKDOWN)
    if THANK_YOU_ANIMATION:
        try:
            await context.bot.send_animation(chat_id=update.effective_chat.id, animation=THANK_YOU_ANIMATION)
        except Exception as exc:
            logger.warning("Animation failed: %s", exc)
    await target.reply_text(t(lang, "submitted"))
    await target.reply_text(t(lang, "thank_you"))
    await target.reply_text(f"{t(lang, 'call_msg')}\n{PHONE_NUMBER}", reply_markup=final_buttons(lang))
    clear_form_data(context)
    return CHOOSE_SERVICE

async def final_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    lang = get_lang(update, context)
    if query.data.endswith("new"):
        await query.message.reply_text(t(lang, "service_prompt"), reply_markup=service_buttons(lang))
        return CHOOSE_SERVICE
    await query.message.reply_text(t(lang, "done_message"), reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    clear_form_data(context)
    await update.message.reply_text(t(lang, "cancelled"), reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END

async def handle_admin_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != ADMIN_CHAT_ID or not update.message or not update.message.reply_to_message:
        return
    target_user_id = get_user_id_by_admin_message(update.message.reply_to_message.message_id)
    if not target_user_id:
        await update.message.reply_text("Couldn't find the user linked to that request.")
        return
    text = update.message.text or update.message.caption
    if not text:
        await update.message.reply_text("Send a text reply to forward it.")
        return
    lang = get_user_language(target_user_id) or "en"
    await context.bot.send_message(chat_id=target_user_id, text=f"{t(lang, 'user_reply_prefix')}\n\n{text}")
    await update.message.reply_text(t(lang, "admin_reply_sent"))

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = get_lang(update, context)
    await update.message.reply_text(f"/start - {t(lang, 'welcome')}\n/cancel - Cancel current request\n/language - Change language")

async def language_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Choose language / Choisissez votre langue / اختر لغتك:",
                                    reply_markup=language_keyboard())
    return CHOOSE_LANGUAGE

def main():
    if not BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is missing")
    if not ADMIN_CHAT_ID:
        raise RuntimeError("ADMIN_CHAT_ID is missing")
    init_db()
    persistence = PicklePersistence(filepath="bot_state.pkl")
    app = ApplicationBuilder().token(BOT_TOKEN).persistence(persistence).build()
    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            CHOOSE_LANGUAGE: [CallbackQueryHandler(choose_language, pattern=r"^lang:(en|fr|ar)$")],
            CHOOSE_SERVICE: [CallbackQueryHandler(choose_service, pattern=r"^service:(expose|memoire|other)$")],
            EXPOSE_MEMBER_INPUT: [MessageHandler(filters.TEXT & ~filters.COMMAND, expose_member_input)],
            EXPOSE_MEMBER_ACTION: [CallbackQueryHandler(expose_member_action, pattern=r"^expose_member:(add|next)$")],
            EXPOSE_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, expose_title)],
            EXPOSE_PROFESSOR: [MessageHandler(filters.TEXT & ~filters.COMMAND, expose_professor)],
            EXPOSE_SPECIALTY: [MessageHandler(filters.TEXT & ~filters.COMMAND, expose_specialty)],
            EXPOSE_TYPE: [CallbackQueryHandler(expose_type, pattern=r"^type:(pdf|ppt|pdf_ppt|other)$")],
            EXPOSE_OTHER_TYPE: [MessageHandler(filters.TEXT & ~filters.COMMAND, expose_other_type)],
            MEMOIRE_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, memoire_title)],
            MEMOIRE_MEMBER_INPUT: [MessageHandler(filters.TEXT & ~filters.COMMAND, memoire_member_input)],
            MEMOIRE_MEMBER_ACTION: [CallbackQueryHandler(memoire_member_action, pattern=r"^memoire_member:(add|next)$")],
            MEMOIRE_PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, memoire_phone)],
            MEMOIRE_SPECIALTY: [MessageHandler(filters.TEXT & ~filters.COMMAND, memoire_specialty)],
            OTHER_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, other_title)],
            OTHER_DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, other_description)],
            OTHER_SPECIALTY: [MessageHandler(filters.TEXT & ~filters.COMMAND, other_specialty)],
            DEADLINE_CHOICE: [CallbackQueryHandler(deadline_choice, pattern=r"^deadline:(date|time|none)$")],
            DEADLINE_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, deadline_date)],
            DEADLINE_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, deadline_time)],
        },
        fallbacks=[CommandHandler("cancel", cancel), CommandHandler("language", language_command)],
        allow_reentry=True,
        name="thundermind_conversation",
        persistent=True,
    )
    app.add_handler(conv)
    app.add_handler(CallbackQueryHandler(final_choice, pattern=r"^final:(new|done)$"))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("language", language_command))
    app.add_handler(MessageHandler(filters.Chat(ADMIN_CHAT_ID) & filters.REPLY & filters.TEXT & ~filters.COMMAND, handle_admin_reply))
    logger.info("Bot is running")
    app.run_polling()

if __name__ == "__main__":
    main()
