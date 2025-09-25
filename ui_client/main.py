# ui_client/main.py — Hybrid Gateway + JaiApp features (logic only)

import os, re, threading, requests, logging, time, json
from datetime import datetime
from kivy.app import App
from kivy.lang import Builder
from functools import partial
from kivy.properties import StringProperty, NumericProperty
from kivy.core.text import LabelBase
from kivy.uix.boxlayout import BoxLayout
from kivy.clock import Clock

# Android TTS (optional)
IS_ANDROID = False
try:
    from jnius import autoclass  # type: ignore
    PythonActivity = autoclass('org.kivy.android.PythonActivity')
    TextToSpeech = autoclass('android.speech.tts.TextToSpeech')
    Locale = autoclass('java.util.Locale')
    IS_ANDROID = True
except ImportError:
    logging.warning("Not running on Android. TTS disabled.")

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

LabelBase.register(
    name='FontAwesomeSolid',
    fn_regular='fonts/Font Awesome 7 Free-Solid-900.otf'
)

def _load_dotenv(path: str = ".env"):
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

_load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
kv_path = os.path.join(os.path.dirname(__file__), "ui.kv")

# Single base URL for all calls
GATEWAY_URL = os.getenv("GATEWAY_URL", "http://127.0.0.1:8010")
CHAT_STREAM_ENDPOINT = f"{GATEWAY_URL}/chat/stream"  # use streaming SSE endpoint
COMPARE_ENDPOINT = f"{GATEWAY_URL}/compare_prices"

# Builder.load_file("ui.kv")
Builder.load_file(kv_path)

class MessageBubble(BoxLayout):
    text = StringProperty("")
    sender = StringProperty("user")
    max_width = NumericProperty(0)

class ChatUI(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.tts = None
        self._thinking_event = None
        self._thinking_dots = 0
        self.conversation_history = []
        if IS_ANDROID:
            Clock.schedule_once(self.init_tts)
        self.intents = [
            (re.compile(r"\bcompare prices for\b", re.I), self.handle_price_comparison_request),
        ]

    def init_tts(self, *_):
        try:
            activity = PythonActivity.mActivity
            self.tts = TextToSpeech(activity, None)
            self.tts.setLanguage(Locale.US)
        except Exception as e:
            logging.error(f"TTS init failed: {e}")
            self.tts = None

    def show_thinking(self, message="Thinking"):
        self._thinking_dots = 0
        self.ids.thinking_label.text = message
        if not self._thinking_event:
            self._thinking_event = Clock.schedule_interval(self._animate_thinking, 0.5)

    def _animate_thinking(self, dt):
        self._thinking_dots = (self._thinking_dots + 1) % 4
        self.ids.thinking_label.text = f"Thinking{'.' * self._thinking_dots}"

    def hide_thinking(self):
        if self._thinking_event:
            self._thinking_event.cancel()
            self._thinking_event = None
        self.ids.thinking_label.text = ""

    def send_message(self, *_):
        user_text = self.ids.user_input.text.strip()
        if not user_text:
            return
        self.ids.user_input.text = ""
        self.conversation_history.append({"role": "user", "content": user_text})
        self.add_message(user_text, sender="user")

        for pattern, handler in self.intents:
            if pattern.search(user_text):
                threading.Thread(target=handler, args=(user_text,), daemon=True).start()
                return

        self.show_thinking()
        bot_bubble = self.add_message("", sender="bot")
        threading.Thread(target=self._send_chat, args=(user_text, bot_bubble), daemon=True).start()

    def _send_chat(self, message: str, bot_bubble):
        """
        Stream tokens from Gateway /chat/stream (SSE) and update UI live.
        """
        payload = {"message": message}
        headers = {
            "Accept": "text/event-stream",
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }

        full_reply = []
        got_first_token = False

        try:
            with requests.post(CHAT_STREAM_ENDPOINT, json=payload, headers=headers, stream=True, timeout=60) as r:
                r.raise_for_status()
                for raw_line in r.iter_lines(decode_unicode=True):
                    if not raw_line:
                        continue  # keep-alive or blank line
                    if not raw_line.startswith("data:"):
                        continue
                    data = raw_line[len("data:"):].strip()
                    if data == "[DONE]":
                        break
                    try:
                        obj = json.loads(data)
                    except json.JSONDecodeError:
                        continue

                    # Handle possible error-shaped events
                    if "error" in obj and obj["error"]:
                        err_msg = f"LLM error: {obj['error']}"
                        Clock.schedule_once(lambda _dt, msg=err_msg: self.update_bubble_text(bot_bubble, msg))
                        continue

                    token = obj.get("token", "")
                    if token:
                        full_reply.append(token)
                        # Hide thinking on first token
                        if not got_first_token:
                            got_first_token = True
                            Clock.schedule_once(lambda _dt: self.hide_thinking())
                        # Append token to bubble text
                        Clock.schedule_once(lambda _dt, t=token: self.update_bubble_text(bot_bubble, t))

        except requests.exceptions.RequestException as e:
            err = f"Network error: {e}"
            Clock.schedule_once(lambda _dt: self.hide_thinking())
            Clock.schedule_once(lambda _dt, msg=err: self.update_bubble_text(bot_bubble, msg))
            self.conversation_history.append({"role": "assistant", "content": err})
            Clock.schedule_once(lambda _dt, msg=err: self.speak(msg))
            return

        # Finalize: commit full reply to history and speak
        final_text = "".join(full_reply).strip()
        if not got_first_token:
            # No tokens received; hide thinking anyway
            Clock.schedule_once(lambda _dt: self.hide_thinking())
        if final_text:
            self.conversation_history.append({"role": "assistant", "content": final_text})
            Clock.schedule_once(lambda _dt, msg=final_text: self.speak(msg))


    def handle_price_comparison_request(self, user_message: str):
        self.show_thinking("Fetching prices…")
        bot_bubble = self.add_message("", sender="bot")
        match = re.search(
            r"compare prices for (.+?) from (\d{4}-\d{2}-\d{2}) to (\d{4}-\d{2}-\d{2})(?: for (\d+) guests?)?",
            user_message, re.IGNORECASE
        )
        if not match:
            msg = "Try: compare prices for [city] from YYYY-MM-DD to YYYY-MM-DD for [guests]"
            Clock.schedule_once(lambda *_: self.hide_thinking())
            Clock.schedule_once(lambda *_: self.update_bubble_text(bot_bubble, msg))
            return
        location, checkin, checkout, guests_str = match.groups()
        guests = int(guests_str) if guests_str else 1
        payload = {
            "location": location.strip(),
            "checkin": checkin,
            "checkout": checkout,
            "guests": guests
        }
        try:
            r = requests.post(COMPARE_ENDPOINT, json=payload, timeout=180)
            r.raise_for_status()
            result = r.json()
            Clock.schedule_once(lambda *_: self.hide_thinking())
            if result.get("success"):
                hotels = result.get("results", [])
                if isinstance(hotels, str):
                    text = f"Here are some options:\n{hotels}"
                else:
                    lines = []
                    for h in hotels[:12]:
                        name, price, src = h.get("name", ""), h.get("price", ""), h.get("source", "")
                        lines.append(f"- {name} — {price} ({src})")
                    text = "Hotel price comparisons:\n" + ("\n".join(lines) if lines else "No results found.")
            else:
                text = f"Failed to get prices: {result.get('error','Unknown error')}"
            Clock.schedule_once(lambda *_: self.update_bubble_text(bot_bubble, text))
            self.conversation_history.append({"role": "assistant", "content": text})
            Clock.schedule_once(lambda *_: self.speak(text))
        except requests.exceptions.RequestException as e:
            err = f"Network error during price comparison: {e}"
            Clock.schedule_once(lambda *_: self.hide_thinking())
            Clock.schedule_once(lambda *_: self.update_bubble_text(bot_bubble, err))
            self.conversation_history.append({"role": "assistant", "content": err})
            Clock.schedule_once(lambda *_: self.speak(err))

    def add_message(self, text: str, sender: str = "user"):
        bubble = MessageBubble(text=text, sender=sender)
        Clock.schedule_once(lambda *_: setattr(bubble, 'max_width', self.width * 0.75), 0)
        self.ids.chat_layout.add_widget(bubble)
        Clock.schedule_once(lambda *_: setattr(self.ids.scroll_view, 'scroll_y', 0), 0)
        return bubble

    def update_bubble_text(self, bubble, new_text: str, *_):
        bubble.text += new_text
        self.ids.scroll_view.scroll_y = 0

    def speak(self, text: str):
        if self.tts and IS_ANDROID and text:
            self.tts.speak(text.replace("*", ""), TextToSpeech.QUEUE_FLUSH, None, None)

    def get_dynamic_intro(self) -> str:
        hour = datetime.now().hour
        if 5 <= hour < 12: greeting = "Good morning!"
        elif 12 <= hour < 16: greeting = "Good afternoon!"
        elif 16 <= hour < 21: greeting = "Good evening!"
        else: greeting = "Hello, night owl!"
        return f"{greeting} I'm your travel companion. Ask me about a place, a route, or a plan."

    def clear_conversation(self):
        self.conversation_history = []
        self.ids.chat_layout.clear_widgets()
        intro = self.get_dynamic_intro()
        bot_bubble = self.add_message("", sender="bot")
        threading.Thread(target=self._stream_intro_text, args=(bot_bubble, intro), daemon=True).start()

    def _stream_intro_text(self, bot_bubble, message: str):
        full = ""
        words = message.split()

        for i, word in enumerate(words):
            token = word + " "
            full += token
            Clock.schedule_once(
                partial(self.update_bubble_text, bot_bubble, token),
                i * 0.08  # 80ms delay per word
            )

        Clock.schedule_once(lambda *_: self.conversation_history.append({
            "role": "assistant",
            "content": full
        }), len(words) * 0.08 + 0.1)

        Clock.schedule_once(lambda *_: self.speak(full), len(words) * 0.08 + 0.2)


class Jai(App):
    title = "Travel Companion (Gateway Hybrid)"

    def build(self):
        chat_ui = ChatUI()
        Clock.schedule_once(lambda *_: chat_ui.clear_conversation(), 0.5)
        return chat_ui


if __name__ == "__main__":
    Jai().run()
