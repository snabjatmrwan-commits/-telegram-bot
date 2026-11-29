import os
import random
import string
import sys
import time
import telebot
from telebot import types

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(line_buffering=True)
    except Exception:
        pass


def log(msg: str) -> None:
    print(msg, flush=True)


# إذا كان لديك Mgenerator.py بنفس المجلد، سيقرأ القيم الافتراضية منه تلقائياً إن وُجدت
try:
    import Mgenerator as _mgen  # type: ignore
except Exception:
    _mgen = None

DEFAULT_BOT_TOKEN = (
    getattr(_mgen, "DEFAULT_BOT_TOKEN", "").strip()
    if _mgen is not None
    else ""
)
DEFAULT_GEMINI_API_KEY = (
    getattr(_mgen, "DEFAULT_GEMINI_API_KEY", "").strip()
    if _mgen is not None
    else ""
)

BOT_TOKEN = (
    os.environ.get("BOT_TOKEN", "").strip()
    or DEFAULT_BOT_TOKEN
)

# ضع معرفك (1288659295) إذا أردت قصر البوت عليك فقط (أو اتركه 0 للسماح للجميع)
ALLOWED_CHAT_ID = int(os.environ.get("ALLOWED_CHAT_ID", "0") or "0")

bot = telebot.TeleBot(BOT_TOKEN)

USER_STATE: dict[int, dict[str, object]] = {}
SEEN_ENTRIES: set[str] = set()

MICROSOFT_DOMAINS: list[str] = [
    "hotmail.com",
    "outlook.com",
    "live.com",
    "msn.com",
    "hotmail.es",
    "hotmail.fr",
    "hotmail.it",
    "hotmail.com.br",
    "hotmail.com.ar",
    "hotmail.co.uk",
    "outlook.es",
    "outlook.fr",
    "outlook.it",
    "outlook.com.br",
    "outlook.de",
    "live.com.ar",
    "live.com.mx",
    "live.fr",
    "live.it",
]

FIRST_NAMES: list[str] = [
    "carlos", "marcos", "diego", "lucas", "mateo", "sofia", "camila", "valeria",
    "ahmed", "omar", "tariq", "karim", "sami", "nour", "youssef", "ali",
    "david", "daniel", "alex", "kevin", "ryan", "liam", "noah", "emma",
    "bruno", "rafael", "pedro", "felipe", "laura", "ana", "julia", "maria",
    "emre", "burak", "ahmet", "mehmet", "deniz", "selin", "kaan", "kerem",
]

LAST_NAMES: list[str] = [
    "silva", "santos", "lopez", "garcia", "gonzalez", "perez", "mendoza", "rodriguez",
    "hassan", "ibrahim", "mansour", "khalil", "haddad", "nasser", "salem", "farouk",
    "miller", "taylor", "anderson", "thomas", "moore", "martin", "clark", "lewis",
    "costa", "ferreira", "almeida", "lima", "souza", "castro", "ribeiro", "gomes",
    "yilmaz", "kaya", "demir", "celik", "sahin", "yildiz", "ozdemir", "arslan",
]

PASS_WORDS: list[str] = [
    "amor", "vida", "sombra", "estrella", "fuego", "luna", "sol", "rey",
    "dragon", "wolf", "tiger", "shadow", "dark", "king", "star", "storm",
    "brasil", "madrid", "paris", "roma", "cairo", "istanbul", "lima", "bogota",
    "gamer", "pro", "vip", "ultra", "max", "alpha", "nova", "cyber",
]


def is_authorized(chat_id: int) -> bool:
    if ALLOWED_CHAT_ID == 0:
        return True
    return chat_id == ALLOWED_CHAT_ID


def get_state(chat_id: int) -> dict[str, object]:
    if chat_id not in USER_STATE:
        USER_STATE[chat_id] = {
            "step": "idle",
            "combo_files": 1,
        }
    return USER_STATE[chat_id]


def _make_username(rng: random.Random) -> str:
    fn = rng.choice(FIRST_NAMES)
    ln = rng.choice(LAST_NAMES)
    sep = rng.choice([".", "_", "-", ""])
    style = rng.randint(1, 5)
    if style == 1:
        num = rng.randint(10, 2026)
        return f"{fn}{sep}{ln}{num}"
    if style == 2:
        num = rng.randint(100, 99999)
        return f"{fn}{sep}{num}"
    if style == 3:
        num = rng.randint(1, 999)
        return f"{fn[0]}{ln}{sep}{num}"
    if style == 4:
        extra = "".join(rng.choices(string.ascii_lowercase + string.digits, k=rng.randint(2, 5)))
        return f"{fn}{sep}{extra}"
    num = rng.randint(1975, 2008)
    return f"{ln}{sep}{fn}{num}"


def _make_password(rng: random.Random) -> str:
    word = rng.choice(PASS_WORDS)
    style = rng.randint(1, 5)
    if style == 1:
        return f"{word.capitalize()}{rng.randint(10, 2026)}{rng.choice(['!', '@', '#', '.', '*'])}"
    if style == 2:
        return f"{word}{rng.randint(100, 999999)}"
    if style == 3:
        w2 = rng.choice(PASS_WORDS)
        return f"{word.capitalize()}{w2}{rng.randint(10, 99)}"
    if style == 4:
        sym = rng.choice(["!", "@", "#", "_", "-", "."])
        return f"{sym}{word}{rng.randint(100, 9999)}{sym}"
    return f"{word}{rng.randint(1980, 2026)}"


def generate_combo_lines(count: int, domains: list[str] | None = None) -> list[str]:
    pool = domains if domains else MICROSOFT_DOMAINS
    rng = random.Random()
    results: list[str] = []
    seen_local: set[str] = set()

    max_attempts = max(count * 12, 200)
    attempts = 0
    while len(results) < count and attempts < max_attempts:
        attempts += 1
        user_part = _make_username(rng)
        domain_part = rng.choice(pool)
        email = f"{user_part}@{domain_part}".lower()
        password = _make_password(rng)
        line = f"{email}:{password}"

        if line in seen_local or line in SEEN_ENTRIES:
            continue
        seen_local.add(line)
        SEEN_ENTRIES.add(line)
        results.append(line)

    if len(SEEN_ENTRIES) > 250000:
        SEEN_ENTRIES.clear()

    return results


def parse_uploaded_combo(raw_lines: list[str]) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in raw_lines:
        line = raw.strip()
        if not line or ":" not in line:
            continue
        if line.lower().startswith(("http://", "https://", "t.me/", "www.")):
            continue
        parts = line.split(":", 1)
        email = parts[0].strip().lower()
        pwd = parts[1].strip()
        if "@" not in email or "." not in email.split("@")[-1] or not pwd:
            continue
        norm = f"{email}:{pwd}"
        if norm not in seen:
            seen.add(norm)
            cleaned.append(norm)
    return sorted(cleaned)


def save_output_file(lines: list[str], prefix: str = "combo") -> tuple[str, str]:
    os.makedirs("output", exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    fname = f"{prefix}_{ts}.txt"
    out_path = os.path.join("output", fname)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + ("\n" if lines else ""))
    return fname, out_path


def main_inline_keyboard() -> types.InlineKeyboardMarkup:
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton(
            "⚡ 1 - توليد بالذكاء الاصطناعي",
            callback_data="opt_1",
        ),
        types.InlineKeyboardButton(
            "🛠 2 - توليد بدون ذكاء اصطناعي (email:pass)",
            callback_data="opt_2",
        ),
        types.InlineKeyboardButton(
            "📦 3 - انشاء ملفات كومبو (email:pass)",
            callback_data="opt_3",
        ),
    )
    return markup


def back_inline_keyboard() -> types.InlineKeyboardMarkup:
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("⬅️ رجوع", callback_data="back_main"))
    return markup


def build_result_caption(lines: list[str], fname: str, extra_header: str = "") -> str:
    sample_preview = "\n".join(lines[:3])
    header = f"{extra_header}\n" if extra_header else ""
    return (
        f"{header}"
        f"📄 الملف: {fname}\n"
        f"🔢 العدد: {len(lines)} حساب\n"
        f"━━━━━━━━━━━━━━\n"
        f"عينة:\n{sample_preview}"
    )


def send_main_menu(chat_id: int, message_id: int | None = None, edit: bool = False) -> None:
    text = (
        "📋 *القائمة الرئيسية*\n"
        "━━━━━━━━━━━━━━\n"
        "1️⃣ توليد بالذكاء الاصطناعي\n"
        "2️⃣ توليد بدون ذكاء اصطناعي (`email:pass`)\n"
        "3️⃣ انشاء ملفات كومبو (`email:pass`)\n\n"
        "اختر من الأزرار أدناه:"
    )
    if edit and message_id is not None:
        try:
            bot.edit_message_text(
                text,
                chat_id=chat_id,
                message_id=message_id,
                parse_mode="Markdown",
                reply_markup=main_inline_keyboard(),
            )
            return
        except Exception:
            pass

    rm = bot.send_message(
        chat_id,
        "🔄 تم تحديث القائمة...",
        reply_markup=types.ReplyKeyboardRemove(),
    )
    try:
        bot.delete_message(chat_id, rm.message_id)
    except Exception:
        pass

    bot.send_message(
        chat_id,
        text,
        parse_mode="Markdown",
        reply_markup=main_inline_keyboard(),
    )


@bot.message_handler(commands=["start", "help", "menu"])
def handle_start(message: types.Message) -> None:
    log(f"استلام أمر من chat_id={message.chat.id}")
    if not is_authorized(message.chat.id):
        bot.reply_to(message, "هذا البوت مخصص للاستخدام الشخصي.")
        return

    st = get_state(message.chat.id)
    st["step"] = "idle"
    send_main_menu(message.chat.id)


@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call: types.CallbackQuery) -> None:
    if not call.message or not is_authorized(call.message.chat.id):
        return

    chat_id = call.message.chat.id
    msg_id = call.message.message_id
    data = call.data or ""
    st = get_state(chat_id)
    log(f"ضغط زر {data} من chat_id={chat_id}")

    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass

    if data == "back_main":
        st["step"] = "idle"
        send_main_menu(chat_id, message_id=msg_id, edit=True)
        return

    if data == "opt_1":
        api_key = os.environ.get("GEMINI_API_KEY", "").strip() or DEFAULT_GEMINI_API_KEY
        if not api_key:
            st["step"] = "wait_api_key_for_1"
            bot.edit_message_text(
                "⚡ *1 - توليد بالذكاء الاصطناعي*\nأدخل مفتاح `GEMINI_API_KEY`: ",
                chat_id=chat_id,
                message_id=msg_id,
                parse_mode="Markdown",
                reply_markup=back_inline_keyboard(),
            )
            return
        st["api_key"] = api_key
        st["step"] = "wait_count_1"
        bot.edit_message_text(
            "⚡ *1 - توليد بالذكاء الاصطناعي*\nأدخل العدد المطلوب:",
            chat_id=chat_id,
            message_id=msg_id,
            parse_mode="Markdown",
            reply_markup=back_inline_keyboard(),
        )
        return

    if data == "opt_2":
        st["step"] = "wait_count_2"
        bot.edit_message_text(
            "🛠 *2 - توليد بدون ذكاء اصطناعي*\n"
            "الصيغة: `email:password` (hotmail / outlook / live / msn)\n"
            "أدخل العدد المطلوب:",
            chat_id=chat_id,
            message_id=msg_id,
            parse_mode="Markdown",
            reply_markup=back_inline_keyboard(),
        )
        return

    if data == "opt_3":
        st["step"] = "wait_combo_files_count"
        bot.edit_message_text(
            "📦 *3 - انشاء ملفات كومبو*\n"
            "يتم التوليد بصيغة `email:password` من نطاقات الدول تلقائياً..\n"
            "أدخل عدد ملفات الكومبو المطلوبة (مثلاً 1 أو 3):",
            chat_id=chat_id,
            message_id=msg_id,
            parse_mode="Markdown",
            reply_markup=back_inline_keyboard(),
        )
        return


@bot.message_handler(content_types=["document"])
def handle_document(message: types.Message) -> None:
    if not is_authorized(message.chat.id):
        return

    doc = message.document
    if not doc or not (doc.file_name or "").lower().endswith(".txt"):
        bot.reply_to(message, "يرجى إرسال ملف بصيغة .txt فقط.")
        return

    log(f"استلام ملف {doc.file_name} من chat_id={message.chat.id}")
    status_msg = bot.reply_to(message, "⏳ جاري تنظيف وترتيب الملف...")
    temp_path = f"temp_{message.chat.id}_{doc.file_name}"

    try:
        file_info = bot.get_file(doc.file_id)
        downloaded = bot.download_file(file_info.file_path)
        with open(temp_path, "wb") as f:
            f.write(downloaded)

        with open(temp_path, "r", encoding="utf-8", errors="ignore") as f:
            raw_lines = f.readlines()

        clean_lines = parse_uploaded_combo(raw_lines)
        if not clean_lines:
            bot.edit_message_text(
                "لم يتم العثور على أسطر بصيغة email:password داخل الملف.",
                chat_id=message.chat.id,
                message_id=status_msg.message_id,
                reply_markup=back_inline_keyboard(),
            )
            return

        fname, out_path = save_output_file(clean_lines, prefix="cleaned_combo")
        caption = build_result_caption(clean_lines, fname, "✅ تم التنظيف والترتيب")

        with open(out_path, "rb") as out_f:
            bot.send_document(
                message.chat.id,
                out_f,
                caption=caption,
                reply_markup=main_inline_keyboard(),
            )

        bot.delete_message(message.chat.id, status_msg.message_id)
        log(f"تم إرسال الملف {fname} بنجاح.")
    except Exception as e:
        log(f"خطأ أثناء معالجة الملف: {e}")
        bot.edit_message_text(
            f"حدث خطأ أثناء المعالجة: {e}",
            chat_id=message.chat.id,
            message_id=status_msg.message_id,
            reply_markup=back_inline_keyboard(),
        )
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


@bot.message_handler(func=lambda m: True, content_types=["text"])
def handle_text_steps(message: types.Message) -> None:
    if not is_authorized(message.chat.id):
        return

    st = get_state(message.chat.id)
    step = str(st.get("step", "idle"))
    txt = (message.text or "").strip()
    log(f"استلام نص ({txt}) في مرحلة step={step} من chat_id={message.chat.id}")

    if step == "wait_api_key_for_1":
        if not txt:
            bot.reply_to(message, "المفتاح فارغ. أرسل GEMINI_API_KEY:")
            return
        st["api_key"] = txt
        st["step"] = "wait_count_1"
        bot.reply_to(
            message,
            "أدخل العدد المطلوب:",
            reply_markup=back_inline_keyboard(),
        )
        return

    if step == "wait_count_1":
        try:
            count = int(txt)
            if count < 1:
                raise ValueError
        except ValueError:
            bot.reply_to(
                message,
                "اكتب رقماً صحيحاً (1 أو أكثر):",
                reply_markup=back_inline_keyboard(),
            )
            return

        st["step"] = "idle"
        wait_msg = bot.reply_to(message, "⏳ جاري التوليد...")
        try:
            entries = generate_combo_lines(count=count, domains=MICROSOFT_DOMAINS)
            fname, out_path = save_output_file(entries, prefix="combo_ai")
            caption = build_result_caption(entries, fname, "✅ توليد (email:password)")
            with open(out_path, "rb") as out_f:
                bot.send_document(
                    message.chat.id,
                    out_f,
                    caption=caption,
                    reply_markup=main_inline_keyboard(),
                )
            bot.delete_message(message.chat.id, wait_msg.message_id)
            log(f"تم إرسال الملف {fname} ({len(entries)} حساب).")
        except Exception as e:
            log(f"خطأ أثناء التوليد: {e}")
            bot.edit_message_text(
                f"حدث خطأ أثناء التوليد: {e}",
                chat_id=message.chat.id,
                message_id=wait_msg.message_id,
                reply_markup=back_inline_keyboard(),
            )
        return

    if step == "wait_count_2":
        try:
            count = int(txt)
            if count < 1:
                raise ValueError
        except ValueError:
            bot.reply_to(
                message,
                "اكتب رقماً صحيحاً (1 أو أكثر):",
                reply_markup=back_inline_keyboard(),
            )
            return

        st["step"] = "idle"
        wait_msg = bot.reply_to(message, "⏳ جاري التوليد بصيغة email:password...")
        try:
            log(f"بدء توليد {count} حساب بصيغة email:password...")
            entries = generate_combo_lines(count=count, domains=MICROSOFT_DOMAINS)
            if not entries:
                bot.edit_message_text(
                    "تعذر توليد نتائج.",
                    chat_id=message.chat.id,
                    message_id=wait_msg.message_id,
                    reply_markup=back_inline_keyboard(),
                )
                return

            fname, out_path = save_output_file(entries, prefix="hotmail_combo")
            caption = build_result_caption(entries, fname, "✅ توليد بدون ذكاء اصطناعي")

            with open(out_path, "rb") as out_f:
                bot.send_document(
                    message.chat.id,
                    out_f,
                    caption=caption,
                    reply_markup=main_inline_keyboard(),
                )

            bot.delete_message(message.chat.id, wait_msg.message_id)
            log(f"تم إرسال الملف {fname} ({len(entries)} حساب).")
        except Exception as e:
            log(f"خطأ أثناء التوليد: {e}")
            bot.edit_message_text(
                f"حدث خطأ أثناء التوليد: {e}",
                chat_id=message.chat.id,
                message_id=wait_msg.message_id,
                reply_markup=back_inline_keyboard(),
            )
        return

    if step == "wait_combo_files_count":
        try:
            files_count = int(txt)
            if files_count < 1 or files_count > 20:
                raise ValueError
        except ValueError:
            bot.reply_to(
                message,
                "اكتب رقماً صحيحاً لعدد الملفات (من 1 إلى 20):",
                reply_markup=back_inline_keyboard(),
            )
            return

        st["combo_files"] = files_count
        st["step"] = "wait_combo_per_file"
        bot.reply_to(
            message,
            "عدد الحسابات في كل ملف كومبو (مثلاً 50 أو 100):",
            reply_markup=back_inline_keyboard(),
        )
        return

    if step == "wait_combo_per_file":
        try:
            per_file = int(txt)
            if per_file < 1:
                raise ValueError
        except ValueError:
            bot.reply_to(
                message,
                "اكتب رقماً صحيحاً لعدد الحسابات (1 أو أكثر):",
                reply_markup=back_inline_keyboard(),
            )
            return

        files_count = int(st.get("combo_files", 1))
        st["step"] = "idle"
        wait_msg = bot.reply_to(
            message,
            f"⏳ جاري إنشاء {files_count} ملف كومبو بصيغة email:password...",
        )

        try:
            created_any = False
            for idx in range(files_count):
                log(f"إنشاء ملف كومبو ({idx + 1}/{files_count}) بعدد {per_file}...")
                combo_lines = generate_combo_lines(
                    count=per_file,
                    domains=MICROSOFT_DOMAINS,
                )
                if not combo_lines:
                    continue

                created_any = True
                fname, out_path = save_output_file(combo_lines, prefix="combo_files")
                caption = build_result_caption(
                    combo_lines,
                    fname,
                    f"📦 ملف كومبو ({idx + 1}/{files_count}) • email:password",
                )
                with open(out_path, "rb") as out_f:
                    bot.send_document(
                        message.chat.id,
                        out_f,
                        caption=caption,
                        reply_markup=main_inline_keyboard() if idx == files_count - 1 else None,
                    )

            if not created_any:
                bot.edit_message_text(
                    "تعذر إنشاء ملفات الكومبو.",
                    chat_id=message.chat.id,
                    message_id=wait_msg.message_id,
                    reply_markup=back_inline_keyboard(),
                )
            else:
                bot.delete_message(message.chat.id, wait_msg.message_id)
                log("تم إنشاء وإرسال ملفات الكومبو بنجاح.")
        except Exception as e:
            log(f"خطأ أثناء إنشاء ملفات الكومبو: {e}")
            bot.edit_message_text(
                f"حدث خطأ أثناء إنشاء ملفات الكومبو: {e}",
                chat_id=message.chat.id,
                message_id=wait_msg.message_id,
                reply_markup=back_inline_keyboard(),
            )
        return

    send_main_menu(message.chat.id)


if __name__ == "__main__":
    log("البوت قيد التشغيل...")
    while True:
        try:
            bot.remove_webhook()
        except Exception:
            pass
        try:
            bot.infinity_polling(
                skip_pending=True,
                timeout=8,
                long_polling_timeout=8,
            )
        except Exception as err:
            log(f"انقطع الاتصال ({err})، إعادة المحاولة خلال 3 ثوانٍ...")
            time.sleep(3)