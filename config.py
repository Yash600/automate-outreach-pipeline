import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    OCEAN_API_KEY: str = os.getenv("OCEAN_API_KEY", "")
    PROSPEO_API_KEY: str = os.getenv("PROSPEO_API_KEY", "")
    BREVO_API_KEY: str = os.getenv("BREVO_API_KEY", "")
    BREVO_SENDER_EMAIL: str = os.getenv("BREVO_SENDER_EMAIL", "")
    BREVO_SENDER_NAME: str = os.getenv("BREVO_SENDER_NAME", "")

    def validate(self, mock: bool = False):
        if mock:
            return  # No keys needed in mock mode
        missing = []
        if not self.OCEAN_API_KEY:
            missing.append("OCEAN_API_KEY")
        if not self.PROSPEO_API_KEY:
            missing.append("PROSPEO_API_KEY")
        if not self.BREVO_API_KEY:
            missing.append("BREVO_API_KEY")
        if not self.BREVO_SENDER_EMAIL:
            missing.append("BREVO_SENDER_EMAIL")
        if missing:
            raise EnvironmentError(
                f"Missing required environment variables: {', '.join(missing)}\n"
                f"Copy .env.example to .env and fill in your API keys."
            )
