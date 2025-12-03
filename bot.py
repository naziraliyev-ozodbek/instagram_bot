import os
import logging
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import yt_dlp

# Logging sozlash
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot tokeningizni shu yerga kiriting
BOT_TOKEN = "8590723008:AAHv7UlVgv_H816WLQtOY6KcrNEgVA1tO9w"

# /start komandasi
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome_message = """
👋 Assalomu alaykum!

Men Instagram videolarini yuklab beraman.

📝 Qanday foydalanish kerak:
1️⃣ Instagram video yoki Reels linkini yuboring
2️⃣ Bir oz kuting
3️⃣ Videoni oling!

🔗 Link namunasi:
https://www.instagram.com/reel/xxxxx/
https://www.instagram.com/p/xxxxx/

❓ Yordam kerakmi? /help buyrug'ini yuboring
"""
    await update.message.reply_text(welcome_message)
    logger.info(f"Start buyrug'i ishlatildi: {update.effective_user.username}")

# /help komandasi
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_message = """
📖 Yordam:

✅ Qo'llab-quvvatlanadigan linklar:
• Instagram post videolari
• Instagram Reels

❌ Ishlamaydigan:
• Private akkauntlar
• Faqat rasm postlar
• Stories (24 soat ichida yo'qoladi)

💡 Maslahat: Linkni to'liq nusxalab yuboring

📞 Muammo bo'lsa, botni qayta ishga tushiring: /start
"""
    await update.message.reply_text(help_message)

# Instagram linkini aniqlash
def is_instagram_link(text: str) -> bool:
    instagram_domains = ['instagram.com', 'instagr.am']
    result = any(domain in text.lower() for domain in instagram_domains)
    logger.info(f"Link tekshiruvi: '{text}' - Natija: {result}")
    return result

# Videoni yuklab olish
async def download_instagram_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    user = update.effective_user.username or update.effective_user.first_name
    logger.info(f"Xabar qabul qilindi foydalanuvchidan '{user}': {url}")
    
    # Link tekshiruvi
    if not is_instagram_link(url):
        logger.warning(f"Instagram linki emas: {url}")
        await update.message.reply_text(
            "❌ Bu Instagram linki emas!\n\n"
            "Iltimos, to'g'ri Instagram video linkini yuboring.\n"
            "Masalan: https://www.instagram.com/reel/xxxxx/"
        )
        return
    
    # Yuklanish jarayoni boshlanadi
    status_message = await update.message.reply_text("⏳ Video yuklanmoqda, iltimos kuting...")
    
    # Vaqtincha fayl nomi
    video_filename = f"video_{update.effective_user.id}_{asyncio.get_event_loop().time()}.mp4"
    
    # yt-dlp sozlamalari
    ydl_opts = {
        'format': 'best[ext=mp4]/best',
        'outtmpl': video_filename,
        'quiet': True,
        'no_warnings': True,
        'socket_timeout': 30,
    }
    
    try:
        # Videoni yuklab olish
        logger.info(f"yt-dlp yuklab olishni boshlayapti: {url}")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            logger.info(f"Video muvaffaqiyatli yuklandi: {video_filename}")
        
        # Telegram'ga yuklash
        await status_message.edit_text("📤 Telegram'ga yuklanmoqda...")
        logger.info(f"Telegram'ga yuklash boshlandi: {video_filename}")
        
        if os.path.exists(video_filename):
            file_size = os.path.getsize(video_filename)
            logger.info(f"Fayl hajmi: {file_size / (1024*1024):.2f} MB")
            
            # Telegram limiti - 50MB
            if file_size > 50 * 1024 * 1024:
                await status_message.edit_text(
                    "❌ Video juda katta (50MB dan oshiq)!\n\n"
                    "Telegram 50MB dan katta fayllarni qabul qilmaydi."
                )
                os.remove(video_filename)
                return
            
            with open(video_filename, 'rb') as video:
                await update.message.reply_video(
                    video=video,
                    caption="✅ Video tayyor!\n\n📥 Instagram'dan yuklab olindi",
                    read_timeout=60,
                    write_timeout=60
                )
            
            logger.info(f"Video muvaffaqiyatli yuborildi")
            await status_message.delete()
        else:
            raise FileNotFoundError("Video fayl topilmadi")
        
        # Faylni o'chirish
        if os.path.exists(video_filename):
            os.remove(video_filename)
            logger.info(f"Fayl o'chirildi: {video_filename}")
    
    except yt_dlp.utils.DownloadError as e:
        logger.error(f"yt-dlp xatolik: {str(e)}")
        await status_message.edit_text(
            "❌ Video yuklab olinmadi!\n\n"
            "Mumkin bo'lgan sabablar:\n"
            "• Video private akkauntda\n"
            "• Link noto'g'ri\n"
            "• Video o'chirilgan\n"
            "• Bu post faqat rasm (video emas)\n\n"
            "Iltimos, boshqa link bilan urinib ko'ring."
        )
    
    except Exception as e:
        logger.error(f"Kutilmagan xatolik: {str(e)}", exc_info=True)
        await status_message.edit_text(
            "❌ Xatolik yuz berdi!\n\n"
            f"Xatolik: {str(e)[:100]}\n\n"
            "Iltimos, qayta urinib ko'ring yoki boshqa link yuboring."
        )
    
    finally:
        # Agar fayl qolgan bo'lsa, o'chirish
        if os.path.exists(video_filename):
            try:
                os.remove(video_filename)
                logger.info(f"Fayl tozalandi (finally): {video_filename}")
            except:
                pass

# Xatoliklarni qayta ishlash
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Update {update} xatolikka sabab bo'ldi: {context.error}")

# Botni ishga tushirish
async def main():
    # Application yaratish (yangi usul)
    app = Application.builder().token(BOT_TOKEN).connect_timeout(30).read_timeout(30).build()
    
    # Komandalarni qo'shish
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    
    # Xabarlarni qayta ishlash
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download_instagram_video))
    
    # Xatolik handler
    app.add_error_handler(error_handler)
    
    # Botni ishga tushirish
    logger.info("Bot ishga tushmoqda...")
    print("✅ Bot ishlayapti... To'xtatish uchun Ctrl+C bosing")
    
    # Polling boshlaymiz
    await app.initialize()
    await app.start()
    await app.updater.start_polling(drop_pending_updates=True)
    
    # To'xtatishni kutamiz
    try:
        await asyncio.Event().wait()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot to'xtatilmoqda...")
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Bot to'xtatildi")