from dataclasses import dataclass
import os

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    hosted_agent_token: str
    gemini_model: str
    gemini_timeout_seconds: float
    gemini_max_retries: int
    agent_request_timeout_seconds: float

    @classmethod
    def from_env(
        cls,
        *,
        token_override: str | None = None,
        gemini_key_override: str | None = None,
    ) -> "Settings":
        token = token_override if token_override is not None else os.getenv("HOSTED_AGENT_TOKEN")
        api_key = gemini_key_override if gemini_key_override is not None else os.getenv("GEMINI_API_KEY")
        if not token or not api_key:
            raise RuntimeError("HOSTED_AGENT_TOKEN and GEMINI_API_KEY must be configured before startup.")

        try:
            timeout = float(os.getenv("GEMINI_TIMEOUT_SECONDS", "30"))
            retries = int(os.getenv("GEMINI_MAX_RETRIES", "2"))
            request_timeout = float(os.getenv(
                "AGENT_REQUEST_TIMEOUT_SECONDS",
                str(timeout * (retries + 1) + 5),
            ))
        except ValueError as exc:
            raise RuntimeError("Gemini timeout, retry, and agent deadline settings must be numeric.") from exc

        if timeout <= 0 or request_timeout <= 0 or retries < 0:
            raise RuntimeError("Gemini timeout and agent deadline must be positive; retries cannot be negative.")

        return cls(
            gemini_api_key=api_key,
            hosted_agent_token=token,
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            gemini_timeout_seconds=timeout,
            gemini_max_retries=retries,
            agent_request_timeout_seconds=request_timeout,
        )
