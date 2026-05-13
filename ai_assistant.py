from openai import OpenAI

class MobileAssistant:
    def __init__(self, db):
        self.db = db
        self.client = None
        # Đã setup sẵn model Llama 3 siêu thông minh và MIỄN PHÍ 100% của OpenRouter
        self.model_name = "openrouter/free"

    def set_key(self, api_key):
        try:
            # Khởi tạo kết nối đến máy chủ OpenRouter
            self.client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=api_key,
            )
            # Gửi thử 1 câu chào ngầm để test Key
            self.generate("Test")
            return True
        except Exception as e:
            print(f"Lỗi Key OpenRouter: {e}")
            return False

    def generate(self, prompt):
        if not self.client:
            return "Vui lòng nhập API Key trước!"
        
        try:
            # Gửi câu hỏi lên OpenRouter
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"❌ Lỗi AI: {str(e)}"