import logging
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
import json
import datetime
import random
from typing import Dict, List
import asyncio

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Store Bot Token securely - use environment variable
TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
if not TOKEN:
    raise ValueError("Please set TELEGRAM_BOT_TOKEN environment variable")

# Database Simulation (consider using SQLite or PostgreSQL for production)
users_db = {}
reminders_db = {}
poll_votes = {}


class TelegramBot:
    def __init__(self):
        self.application = Application.builder().token(TOKEN).build()
        self.setup_handlers()

    def setup_handlers(self):
        # Basic commands
        self.application.add_handler(CommandHandler('start', self.start))
        self.application.add_handler(CommandHandler('help', self.help))
        
        # User Management
        self.application.add_handler(CommandHandler('register', self.register))
        self.application.add_handler(CommandHandler('profile', self.profile))
        
        # Utility Functions
        self.application.add_handler(CommandHandler('weather', self.weather))
        self.application.add_handler(CommandHandler('reminder', self.set_reminder))
        self.application.add_handler(CommandHandler('translate', self.translate))
        
        # Fun commands
        self.application.add_handler(CommandHandler('poll', self.create_poll))
        self.application.add_handler(CommandHandler('joke', self.tell_joke))
        self.application.add_handler(CommandHandler('stats', self.show_stats))
        
        # Callback handlers for interactive elements
        self.application.add_handler(CallbackQueryHandler(self.handle_callback))
        
        # Message Handlers
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        # Error Handler
        self.application.add_error_handler(self.error_handler)

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Welcome Message when /start is issued"""
        user_name = update.effective_user.first_name or "there"
        welcome_text = (
            f'Hi {user_name}! Welcome to VersaBot! 🤖\n\n'
            'Here are some commands to get started:\n'
            '📝 /register - Create your profile\n'
            '❓ /help - Show all available commands\n'
            '🌤️ /weather - Get weather updates\n'
            '⏰ /reminder - Set a reminder\n'
            '📊 /poll - Create a poll\n'
            '😄 /joke - Get a random joke\n'
        )
        await update.message.reply_text(welcome_text)

    async def help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Send a detailed help message"""
        help_text = (
            '📋 **Available Commands:**\n\n'
            '**Basic Commands:**\n'
            '• /start - Start the bot\n'
            '• /help - Show this help message\n'
            '• /register - Create a profile\n'
            '• /stats - View bot statistics\n\n'
            
            '**Utility Commands:**\n'
            '• /weather <city> - Get weather for a city\n'
            '• /reminder <minutes> <message> - Set a reminder\n'
            '• /translate <text> - Translate text\n\n'
            
            '**Fun Commands:**\n'
            '• /poll - Create a poll\n'
            '• /joke - Get a random joke\n\n'
            
            '**Profile Commands:**\n'
            '• /profile - View your profile\n'
        )
        await update.message.reply_text(help_text, parse_mode='Markdown')

    async def register(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Register a new user"""
        user_id = update.effective_user.id
        if user_id not in users_db:
            users_db[user_id] = {
                'username': update.effective_user.username or "Unknown",
                'first_name': update.effective_user.first_name or "User",
                'date_joined': datetime.datetime.now().isoformat(),
                'preferences': {},
                'commands_used': 0,
                'reminders_set': 0
            }
            await update.message.reply_text(
                '✅ Registration successful! Welcome to VersaBot!\n'
                'Use /profile to view your profile.'
            )
        else:
            await update.message.reply_text("You're already registered! 😊")

    async def profile(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show User's profile"""
        user_id = update.effective_user.id
        if user_id in users_db:
            user_data = users_db[user_id]
            join_date = datetime.datetime.fromisoformat(user_data['date_joined']).strftime('%Y-%m-%d')
            profile_text = (
                f"👤 **Your Profile:**\n\n"
                f"**Name:** {user_data['first_name']}\n"
                f"**Username:** @{user_data['username']}\n"
                f"**Joined:** {join_date}\n"
                f"**Commands Used:** {user_data.get('commands_used', 0)}\n"
                f"**Reminders Set:** {user_data.get('reminders_set', 0)}\n"
            )
            await update.message.reply_text(profile_text, parse_mode='Markdown')
        else:
            await update.message.reply_text('Please register first using /register')

    async def weather(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Get Weather Information (Mock Implementation)"""
        if not context.args:
            await update.message.reply_text("Please specify a city: /weather <city>")
            return
        
        city = " ".join(context.args).title()
        
        # Mock weather data - in production, use a real API like OpenWeatherMap
        mock_weather = {
            'temperature': random.randint(15, 35),
            'condition': random.choice(['☀️ Sunny', '⛅ Cloudy', '🌧️ Rainy', '❄️ Snowy']),
            'humidity': random.randint(40, 90),
            'wind_speed': random.randint(5, 25)
        }
        
        weather_text = (
            f"🌤️ **Weather in {city}:**\n\n"
            f"🌡️ **Temperature:** {mock_weather['temperature']}°C\n"
            f"**Condition:** {mock_weather['condition']}\n"
            f"💧 **Humidity:** {mock_weather['humidity']}%\n"
            f"💨 **Wind Speed:** {mock_weather['wind_speed']} km/h"
        )
        await update.message.reply_text(weather_text, parse_mode='Markdown')
        self._increment_user_stats(update.effective_user.id)

    async def set_reminder(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Set reminder"""
        if len(context.args) < 2:
            await update.message.reply_text(
                'Please use the format: /reminder <minutes> <message>\n'
                'Example: /reminder 30 Buy groceries'
            )
            return
        
        try:
            minutes = int(context.args[0])
            if minutes <= 0:
                await update.message.reply_text("Please provide a positive number of minutes.")
                return
            
            message = " ".join(context.args[1:])
            user_id = update.effective_user.id
            
            if user_id not in reminders_db:
                reminders_db[user_id] = []

            reminder_time = datetime.datetime.now() + datetime.timedelta(minutes=minutes)
            reminders_db[user_id].append({
                "time": reminder_time.isoformat(),
                "message": message
            })

            await update.message.reply_text(
                f"⏰ Reminder set! I'll remind you about:\n"
                f"'{message}' in {minutes} minutes."
            )
            
            # Schedule the reminder
            context.job_queue.run_once(
                self.send_reminder,
                minutes * 60,
                data={"user_id": user_id, "message": message},
                chat_id=update.effective_chat.id
            )
            
            self._increment_user_reminder_stats(user_id)
            self._increment_user_stats(user_id)

        except ValueError:
            await update.message.reply_text("Please provide a valid number of minutes.")

    async def send_reminder(self, context: ContextTypes.DEFAULT_TYPE):
        """Send the reminder message."""
        job = context.job
        await context.bot.send_message(
            job.chat_id,
            f"🔔 **Reminder Alert!**\n\n"
            f"📝 {job.data['message']}",
            parse_mode='Markdown'
        )

    async def translate(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Translate text (mock implementation)."""
        if not context.args:
            await update.message.reply_text("Please provide text to translate: /translate <text>")
            return

        text = " ".join(context.args)
        # In production, integrate with Google Translate API or similar
        translations = {
            "hello": "hola (Spanish), bonjour (French), hallo (German)",
            "goodbye": "adiós (Spanish), au revoir (French), auf wiedersehen (German)",
            "thank you": "gracias (Spanish), merci (French), danke (German)"
        }
        
        translation = translations.get(text.lower(), f"Translation for '{text}' not available in mock mode")
        await update.message.reply_text(f"🔤 **Translation:**\n{translation}")
        self._increment_user_stats(update.effective_user.id)

    async def create_poll(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Create a simple poll."""
        poll_id = f"poll_{update.effective_chat.id}_{datetime.datetime.now().timestamp()}"
        poll_votes[poll_id] = {"option_1": 0, "option_2": 0, "option_3": 0, "voters": set()}
        
        keyboard = [
            [
                InlineKeyboardButton("🔴 Option 1", callback_data=f"{poll_id}_1"),
                InlineKeyboardButton("🔵 Option 2", callback_data=f"{poll_id}_2"),
            ],
            [InlineKeyboardButton("🟢 Option 3", callback_data=f"{poll_id}_3")],
            [InlineKeyboardButton("📊 Results", callback_data=f"{poll_id}_results")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "📊 **Quick Poll:**\nWhat's your favorite color category?", 
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        self._increment_user_stats(update.effective_user.id)

    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle callback queries from inline keyboards."""
        query = update.callback_query
        await query.answer()
        
        callback_data = query.data
        user_id = update.effective_user.id
        
        if "_results" in callback_data:
            poll_id = callback_data.replace("_results", "")
            if poll_id in poll_votes:
                votes = poll_votes[poll_id]
                total_votes = sum([votes["option_1"], votes["option_2"], votes["option_3"]])
                results_text = (
                    f"📊 **Poll Results:**\n\n"
                    f"🔴 Option 1: {votes['option_1']} votes\n"
                    f"🔵 Option 2: {votes['option_2']} votes\n"
                    f"🟢 Option 3: {votes['option_3']} votes\n\n"
                    f"Total votes: {total_votes}"
                )
                await query.edit_message_text(results_text, parse_mode='Markdown')
        elif "_" in callback_data:
            poll_id, option = callback_data.rsplit("_", 1)
            if poll_id in poll_votes and user_id not in poll_votes[poll_id]["voters"]:
                poll_votes[poll_id][f"option_{option}"] += 1
                poll_votes[poll_id]["voters"].add(user_id)
                await query.edit_message_text(
                    f"✅ Thanks for voting! You selected Option {option}.\n"
                    f"Click the poll button again to see results."
                )

    async def tell_joke(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Tell a random joke."""
        jokes = [
            "Why don't programmers like nature? It has too many bugs! 🐛",
            "Why did the developer go broke? Because he used up all his cache! 💸",
            "What do you call a bear with no teeth? A gummy bear! 🐻",
            "Why do Python programmers prefer snakes? Because they don't like Java! ☕",
            "How do you comfort a JavaScript bug? You console it! 🖥️",
            "Why did the robot go on a diet? It had a byte problem! 🤖"
        ]
        await update.message.reply_text(f"😄 {random.choice(jokes)}")
        self._increment_user_stats(update.effective_user.id)

    async def show_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show bot usage statistics."""
        total_users = len(users_db)
        total_reminders = sum(len(reminders) for reminders in reminders_db.values())
        total_commands = sum(user.get('commands_used', 0) for user in users_db.values())
        
        stats_text = (
            f"📈 **Bot Statistics:**\n\n"
            f"👥 **Total Users:** {total_users}\n"
            f"⏰ **Total Reminders Set:** {total_reminders}\n"
            f"🎯 **Total Commands Used:** {total_commands}\n"
            f"📊 **Active Polls:** {len(poll_votes)}"
        )
        await update.message.reply_text(stats_text, parse_mode='Markdown')

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle regular text messages."""
        text = update.message.text.lower()

        # Simple keyword responses
        responses = {
            "hello": "👋 Hi there! How can I help you today?",
            "hi": "👋 Hello! Type /help to see what I can do!",
            "thanks": "You're welcome! 😊",
            "thank you": "Happy to help! 😊",
            "bye": "Goodbye! 👋 Come back anytime!",
            "good morning": "🌅 Good morning! Have a great day!",
            "good night": "🌙 Good night! Sleep well!",
            "how are you": "I'm doing great! Thanks for asking! 🤖",
        }

        for keyword, response in responses.items():
            if keyword in text:
                await update.message.reply_text(response)
                return

        # Default response
        await update.message.reply_text(
            "🤔 I'm not sure how to respond to that.\n"
            "Try /help to see what I can do for you!"
        )

    def _increment_user_stats(self, user_id: int):
        """Helper method to increment user command usage stats."""
        if user_id in users_db:
            users_db[user_id]['commands_used'] = users_db[user_id].get('commands_used', 0) + 1

    def _increment_user_reminder_stats(self, user_id: int):
        """Helper method to increment user reminder stats."""
        if user_id in users_db:
            users_db[user_id]['reminders_set'] = users_db[user_id].get('reminders_set', 0) + 1

    async def error_handler(self, update: object, context: ContextTypes.DEFAULT_TYPE):
        """Handle errors."""
        logger.error(f"Error occurred: {context.error}")
        if update and hasattr(update, 'message') and update.message:
            await update.message.reply_text(
                "😅 Sorry, an error occurred. Please try again later."
            )

    def run(self):
        """Run the bot."""
        logger.info("Starting VersaBot...")
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    bot = TelegramBot()
    bot.run()