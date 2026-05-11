import asyncio
import logging

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from sonoff_manager import SonoffManager
from config import USERNAME, PASSWORD, COUNTRY_CODE, TELEGRAM_BOT_TOKEN

logging.basicConfig(level=logging.WARNING)
_LOGGER = logging.getLogger(__name__)

manager = SonoffManager()


async def _ensure_login():
    if not manager.registry:
        await manager.login(
            username=USERNAME,
            password=PASSWORD,
            country_code=COUNTRY_CODE,
        )


def _device_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    for dev in manager.devices:
        state = SonoffManager.get_switch_state(dev)
        label = f"{'🟢' if dev.get('online') else '🔴'} {dev['name']} [{state}]"
        buttons.append([InlineKeyboardButton(label, callback_data=f"info_{dev['deviceid']}")])
    return InlineKeyboardMarkup(buttons)


def _control_keyboard(device_id: str) -> InlineKeyboardMarkup:
    kb = [
        [
            InlineKeyboardButton("🟢 BẬT", callback_data=f"on_{device_id}"),
            InlineKeyboardButton("🔴 TẮT", callback_data=f"off_{device_id}"),
        ],
        [InlineKeyboardButton("🔙 Danh sách", callback_data="list")],
    ]
    return InlineKeyboardMarkup(kb)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 *Sonoff eWeLink Controller*\n\n"
        "Dùng các lệnh sau:\n"
        "/devices - Danh sách thiết bị\n"
        "/on `<id>` - Bật thiết bị\n"
        "/off `<id>` - Tắt thiết bị",
        parse_mode="Markdown",
    )


async def list_devices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _ensure_login()
    switches = await manager.discover_switches()

    if not switches:
        await update.message.reply_text("Không tìm thấy thiết bị nào.")
        return

    await update.message.reply_text(
        "Danh sách thiết bị:", reply_markup=_device_keyboard()
    )


async def turn_on(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _do_toggle(update, context, "on")


async def turn_off(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _do_toggle(update, context, "off")


async def _do_toggle(update: Update, context: ContextTypes.DEFAULT_TYPE, action: str):
    await _ensure_login()
    if not context.args:
        await update.message.reply_text(f"/{action} `<device_id>`")
        return

    device_id = context.args[0]
    await manager.discover_switches()
    device = manager._find_device(device_id)
    if not device:
        await update.message.reply_text(f"Không tìm thấy thiết bị: {device_id}")
        return

    if action == "on":
        result = await manager.turn_on(device_id)
    else:
        result = await manager.turn_off(device_id)

    emoji = "✅" if result == "online" else "❌"
    await update.message.reply_text(
        f"{emoji} {device['name']}: {'BẬT' if action == 'on' else 'TẮT'} → {result}"
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "list":
        await _ensure_login()
        switches = await manager.discover_switches()
        await query.edit_message_text(
            "Danh sách thiết bị:", reply_markup=_device_keyboard()
        )
        return

    if data.startswith("info_"):
        device_id = data[5:]
        await _ensure_login()
        await manager.discover_switches()
        device = manager._find_device(device_id)
        if not device:
            await query.edit_message_text("Thiết bị không tồn tại.")
            return
        state = SonoffManager.get_switch_state(device)
        online = "🟢 Online" if device.get("online") else "🔴 Offline"
        text = (
            f"*{device['name']}*\n"
            f"ID: `{device['deviceid']}`\n"
            f"Trạng thái: {state}\n"
            f"Online: {online}"
        )
        await query.edit_message_text(
            text, parse_mode="Markdown", reply_markup=_control_keyboard(device_id)
        )
        return

    if data.startswith("on_") or data.startswith("off_"):
        action, device_id = data.split("_", 1)
        await _ensure_login()
        await manager.discover_switches()
        device = manager._find_device(device_id)
        if not device:
            await query.edit_message_text("Thiết bị không tồn tại.")
            return

        if action == "on":
            result = await manager.turn_on(device_id)
        else:
            result = await manager.turn_off(device_id)

        state = SonoffManager.get_switch_state(device)
        emoji = "✅" if result == "online" else "❌"
        text = (
            f"*{device['name']}*\n"
            f"ID: `{device['deviceid']}`\n"
            f"Trạng thái: {state}\n"
            f"{emoji} {'BẬT' if action == 'on' else 'TẮT'} → {result}"
        )
        await query.edit_message_text(
            text, parse_mode="Markdown", reply_markup=_control_keyboard(device_id)
        )
        return


async def post_init(app: Application):
    _LOGGER.info("Telegram bot started.")


def main():
    if not TELEGRAM_BOT_TOKEN:
        print("Lỗi: Chưa có TELEGRAM_BOT_TOKEN trong config.py")
        return

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).post_init(post_init).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("devices", list_devices))
    app.add_handler(CommandHandler("on", turn_on))
    app.add_handler(CommandHandler("off", turn_off))
    app.add_handler(CallbackQueryHandler(button_handler))

    print("Telegram bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
