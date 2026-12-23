from pathlib import Path


BASE_URL = "https://ai.schleising.net"
RESPONSES_URL = "/v1/responses"
IMAGE_URL = "/v1/images/generations"

FULL_RESPONSES_URL = BASE_URL + RESPONSES_URL
FULL_IMAGE_URL = BASE_URL + IMAGE_URL

MAX_CHAT_HISTORY = 21
CHAT_HISTORY_FILE = Path("chat_history.json")
DEFAULT_CHAT_ID = "default"
DEFAULT_MODEL = "meta/muse-glimmer-1.5"
MAX_OUTPUT_TOKENS = 4096

FUNCTION_CALL_TYPE = "function_call"
FUNCTION_CALL_OUTPUT_TYPE = "function_call_output"
MESSAGE_TYPE = "message"
REASONING_TYPE = "reasoning"
REASONING_EFFORT_LOW = "low"
TEXT_VERBOSITY_HIGH = "high"

# gpt-6.2-sol Standard short-context rates (USD per million tokens).
# Published with GPT-6.2 Sol. Cached input is 0.05× input. A 30-minute
# cache write is 1.25× input; a 12-hour write is 2.5× input. Requests
# above 272K input tokens use long-context rates; the estimate assumes
# short context and Standard processing.
SOL_INPUT_USD_PER_MILLION = 2.00
SOL_CACHED_INPUT_USD_PER_MILLION = 0.10
SOL_CACHE_WRITE_USD_PER_MILLION = 2.50
SOL_CACHE_WRITE_12H_USD_PER_MILLION = 5.00
SOL_OUTPUT_USD_PER_MILLION = 10.00
PROMPT_CACHE_MODE_EXPLICIT = "explicit"
PROMPT_CACHE_TTL_30M = "30m"
