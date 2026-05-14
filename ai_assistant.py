from openai import OpenAI
import urllib.request
import urllib.error


class MobileAssistant:
    def __init__(self, db):
        self.db = db
        self.client = None
        self.api_key = None

        # Model cũ trước khi tối ưu
        self.model_name = "openrouter/free"

        self.chat_history = []
        self.last_analysis_cache = ""

    def create_client(self, api_key):
        return OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
            default_headers={
                "HTTP-Referer": "http://localhost/mobileviet",
                "X-OpenRouter-Title": "MobileViet Store Manager",
            },
        )

    def test_key(self, api_key):
        try:
            api_key = api_key.strip()

            if not api_key:
                return False, "Vui lòng nhập API Key!"

            if not api_key.startswith("sk-or-"):
                return False, "API Key OpenRouter thường bắt đầu bằng sk-or-. Vui lòng kiểm tra lại!"

            url = "https://openrouter.ai/api/v1/auth/key"

            request = urllib.request.Request(
                url,
                method="GET",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
            )

            with urllib.request.urlopen(request, timeout=15) as response:
                status_code = response.getcode()
                body = response.read().decode("utf-8", errors="ignore")

                if status_code == 200:
                    return True, "API Key OpenRouter hợp lệ!"

                return False, f"Không kiểm tra được API Key. Mã lỗi: {status_code}\n{body}"

        except urllib.error.HTTPError as e:
            try:
                body = e.read().decode("utf-8", errors="ignore")
            except Exception:
                body = ""

            if e.code == 401:
                return False, "API Key sai hoặc đã bị thu hồi. Lỗi 401."

            if e.code == 403:
                return False, "API Key không có quyền sử dụng. Lỗi 403."

            if e.code == 429:
                return False, "Bạn đã vượt giới hạn request hoặc quota. Lỗi 429."

            return False, f"Lỗi HTTP {e.code} khi kiểm tra API Key.\n{body}"

        except urllib.error.URLError as e:
            return False, f"Không thể kết nối OpenRouter. Kiểm tra mạng Internet.\nChi tiết: {e}"

        except Exception as e:
            return False, f"Không thể kiểm tra API Key.\nChi tiết: {e}"

    def set_key(self, api_key):
        ok, message = self.test_key(api_key)

        if ok:
            self.api_key = api_key.strip()
            self.client = self.create_client(self.api_key)
            return True

        print(f"Lỗi Key OpenRouter: {message}")
        return False

    def generate(self, prompt):
        if not self.client:
            return "Vui lòng nhập API Key trước!"

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
            )

            content = response.choices[0].message.content

            if content:
                return content.strip()

            return "❌ AI không trả về nội dung. Vui lòng thử lại hoặc đổi model OpenRouter."

        except Exception as e:
            error_text = str(e)

            if "429" in error_text or "rate-limited" in error_text:
                return (
                    "⚠️ OpenRouter AI đang bị giới hạn tạm thời.\n\n"
                    "Bạn chờ khoảng 30 giây rồi bấm Phân tích lại."
                )

            if "No endpoints found" in error_text:
                return (
                    "⚠️ Model OpenRouter hiện không khả dụng.\n\n"
                    "Bạn thử lại sau hoặc đổi model khác trong ai_assistant.py."
                )

            return f"❌ Lỗi AI: {e}"