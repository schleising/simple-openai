from pathlib import Path
from typing import Final


BASE_URL: Final = "https://api.openai.com"
RESPONSES_URL: Final = "/v1/responses"
IMAGE_URL: Final = "/v1/images/generations"

FULL_RESPONSES_URL: Final = BASE_URL + RESPONSES_URL
FULL_IMAGE_URL: Final = BASE_URL + IMAGE_URL

MAX_CHAT_HISTORY: Final = 21
CHAT_HISTORY_FILE: Final = Path("chat_history.json")
DEFAULT_CHAT_ID: Final = "default"
DEFAULT_MODEL: Final = "gpt-6.2-sol"
MAX_OUTPUT_TOKENS: Final = 4096

FUNCTION_CALL_TYPE: Final = "function_call"
FUNCTION_CALL_OUTPUT_TYPE: Final = "function_call_output"
MESSAGE_TYPE: Final = "message"
REASONING_TYPE: Final = "reasoning"
REASONING_EFFORT_LOW: Final = "low"
TEXT_VERBOSITY_HIGH: Final = "high"

# gpt-6.2-sol Standard short-context rates (USD per million tokens).
# Published with GPT-6.2 Sol. Cached input is 0.05× input. A 30-minute
# cache write is 1.25× input; a 12-hour write is 2.5× input. Requests
# above 272K input tokens use long-context rates; the estimate assumes
# short context and Standard processing.
SOL_INPUT_USD_PER_MILLION: Final = 2.00
SOL_CACHED_INPUT_USD_PER_MILLION: Final = 0.10
SOL_CACHE_WRITE_USD_PER_MILLION: Final = 2.50
SOL_CACHE_WRITE_12H_USD_PER_MILLION: Final = 5.00
SOL_OUTPUT_USD_PER_MILLION: Final = 10.00
PROMPT_CACHE_MODE_EXPLICIT: Final = "explicit"
PROMPT_CACHE_TTL_30M: Final = "30m"
