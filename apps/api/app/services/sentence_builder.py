class SentenceBuilder:
    def __init__(self):
        self.mapping = {
            "HELLO": "Hello.",
            "HELP": "I need help.",
            "WATER": "I want water.",
            "FOOD": "I am hungry.",
            "THANKS": "Thank you.",
            "STOP": "Stop.",
            "YES": "Yes.",
            "NO": "No.",
            "PLEASE": "Please.",
            "SORRY": "I am sorry.",
            "LOVE": "I love you.",
            "GOOD": "Good.",
            "BAD": "Bad.",
            "UNDERSTAND": "I understand.",
            "KNOW": "I know.",
            "LEARN": "I want to learn.",
            "TEACH": "I want to teach.",
            "LISTEN": "Listen to me.",
            "SPEAK": "I want to speak.",
            "READ": "I want to read.",
            "WRITE": "I want to write.",
            "WORK": "I am working.",
            "PLAY": "Let's play.",
            "EAT": "I want to eat.",
            "DRINK": "I want to drink.",
        }
        self.combinations = {
            ("HELP", "WATER"): "I need help and water.",
            ("HELLO", "THANKS"): "Hello, thank you.",
            ("PLEASE", "HELP"): "Please help me.",
            ("YES", "THANKS"): "Yes, thank you.",
            ("NO", "THANKS"): "No, thank you.",
        }
        self.recent_signs = []
        self.max_recent = 2

    def build(self, sign: str) -> str:
        if sign in ["UNKNOWN", "ERROR"]:
            return ""
        
        self.recent_signs.append(sign)
        if len(self.recent_signs) > self.max_recent:
            self.recent_signs.pop(0)
        
        if len(self.recent_signs) >= 2:
            combo = tuple(self.recent_signs[-2:])
            if combo in self.combinations:
                return self.combinations[combo]
        
        return self.mapping.get(sign, f"{sign}.")
