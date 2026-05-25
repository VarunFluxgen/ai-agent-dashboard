# Copied from ai_agent backend - model factory for Fireworks AI LLM configuration
import logging
import os
import threading
from typing import Dict, List, Optional, Union

from langchain_fireworks import ChatFireworks
from langchain_core.outputs import ChatResult
from langchain_core.messages import AIMessage

# These providers are optional — only imported when actually used
try:
    from langchain_openai import ChatOpenAI
except ImportError:
    ChatOpenAI = None  # type: ignore

try:
    from langchain_anthropic import ChatAnthropic
except ImportError:
    ChatAnthropic = None  # type: ignore

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
except ImportError:
    ChatGoogleGenerativeAI = None  # type: ignore

from fireworks.client.chat_completion import ChatCompletion
from fireworks.client.api_client import FireworksClient

logger = logging.getLogger(__name__)

# SDK patch: Fireworks UsageInfo has extra='ignore', drops prompt_tokens_details.cached_tokens
_fireworks_raw_response = threading.local()
_original_create_non_streaming = ChatCompletion._create_non_streaming.__func__


@classmethod
def _patched_create_non_streaming(cls, model, request_timeout=600, client=None, extra_headers=None, **kwargs):
    client = client or FireworksClient(request_timeout=request_timeout)
    data = {'model': model, 'stream': False, **kwargs}
    response = client.post_request_non_streaming(
        f'{client.base_url}/{cls.endpoint}',
        data=data,
        extra_headers=extra_headers,
    )
    _fireworks_raw_response.data = response
    return cls.response_class(**response)


ChatCompletion._create_non_streaming = _patched_create_non_streaming
logger.info("Fireworks SDK patched for cached token tracking")


class TracedChatFireworks(ChatFireworks):

    def __init__(self, *args, agent_type: str = "default", ls_metadata: dict = None, **kwargs):
        super().__init__(*args, **kwargs)
        # Bypass Pydantic's frozen model
        object.__setattr__(self, "_agent_type", agent_type)
        object.__setattr__(self, "_ls_metadata", ls_metadata or {})

    @property
    def _identifying_params(self) -> dict:
        params = super()._identifying_params
        try:
            ls_metadata = object.__getattribute__(self, "_ls_metadata")
            params.update(ls_metadata)
        except AttributeError:
            pass
        return params

    def _create_chat_result(self, response: dict) -> ChatResult:
        result = super()._create_chat_result(response)

        cached_tokens = 0
        try:
            raw = getattr(_fireworks_raw_response, 'data', None)
            if raw:
                cached_tokens = raw.get('usage', {}).get('prompt_tokens_details', {}).get('cached_tokens', 0)
        except Exception as e:
            logger.debug(f"Could not extract cached tokens: {e}")

        if cached_tokens > 0:
            for gen in result.generations:
                if isinstance(gen.message, AIMessage) and gen.message.usage_metadata:
                    if 'input_token_details' not in gen.message.usage_metadata:
                        gen.message.usage_metadata['input_token_details'] = {}
                    gen.message.usage_metadata['input_token_details']['cache_read'] = cached_tokens

                    input_tokens = gen.message.usage_metadata.get('input_tokens', 0)
                    cache_rate = round(cached_tokens / input_tokens * 100, 1) if input_tokens > 0 else 0
                    logger.debug(f"Fireworks cached tokens: {cached_tokens}/{input_tokens} ({cache_rate}% cache hit)")

        if result.llm_output and "token_usage" in result.llm_output:
            result.llm_output["token_usage"]["cached_tokens"] = cached_tokens

        return result


if ChatOpenAI is not None:
    class TracedChatOpenAI(ChatOpenAI):
        def __init__(self, *args, agent_type: str = "default", **kwargs):
            super().__init__(*args, **kwargs)
            self._agent_type = agent_type
else:
    TracedChatOpenAI = None  # type: ignore

if ChatAnthropic is not None:
    class TracedChatAnthropic(ChatAnthropic):
        def __init__(self, *args, agent_type: str = "default", **kwargs):
            super().__init__(*args, **kwargs)
            self._agent_type = agent_type
else:
    TracedChatAnthropic = None  # type: ignore

if ChatGoogleGenerativeAI is not None:
    class TracedChatGoogleGenerativeAI(ChatGoogleGenerativeAI):
        def __init__(self, *args, agent_type: str = "default", **kwargs):
            super().__init__(*args, **kwargs)
            self._agent_type = agent_type
else:
    TracedChatGoogleGenerativeAI = None  # type: ignore


class ModelFactory:

    DEFAULT_MODEL = "accounts/fireworks/models/glm-4p7"

    MODELS = {
        "best": "accounts/fireworks/models/glm-4p7",
        "fast": "accounts/fireworks/models/glm-4p7",  # Fixed: glm-4p6 doesn't exist
        "fallback": "accounts/fireworks/models/llama-v3p3-70b-instruct"
    }

    AVAILABLE_MODELS: Dict[str, Dict] = {
        "gemini-3-pro": {
            "id": "gemini-3-pro-preview",
            "name": "Gemini 3 Pro",
            "description": "Google's most powerful agentic model",
            "provider": "google",
            "default": False,
            "max_tokens_override": 16000,
            "pricing": {"input": 2.00, "output": 12.00, "note": "≤200k context"},
        },
        "claude-sonnet-4.5": {
            "id": "claude-sonnet-4-5",
            "name": "Sonnet 4.5",
            "description": "Anthropic's best coding model - 200K context",
            "provider": "anthropic",
            "default": False,
            "max_tokens_override": 16000,
            "pricing": {"input": 3.00, "output": 15.00, "note": "≤200k context"},
        },
        "gpt-5.2": {
            "id": "gpt-5.2-2025-12-11",
            "name": "GPT-5.2",
            "description": "Latest OpenAI flagship model",
            "provider": "openai",
            "default": False,
            "pricing": {"input": 1.75, "output": 14.00},
        },
        "glm-4p7": {
            "id": "accounts/fireworks/models/glm-4p7",
            "name": "GLM 4p7",
            "description": "Latest GLM model - fast and capable (Default)",
            "provider": "fireworks",
            "default": True,
            "pricing": {"input": 0.55, "output": 2.19},
        },
        "glm-4p6": {
            "id": "accounts/fireworks/models/glm-4p7",  # Fixed: glm-4p6 doesn't exist, using glm-4p7
            "name": "GLM 4p6",
            "description": "Fast Fireworks model (using glm-4p7)",
            "provider": "fireworks",
            "default": False,
            "pricing": {"input": 0.55, "output": 2.19},
        },
        "qwen3-480b": {
            "id": "accounts/fireworks/models/qwen3-coder-480b-a35b-instruct",
            "name": "Qwen3 480B",
            "description": "Most capable Fireworks model",
            "provider": "fireworks",
            "default": False,
            "pricing": {"input": 0.45, "output": 1.80},
        },
        "llama-v3p3-70b-instruct": {
            "id": "accounts/fireworks/models/llama-v3p3-70b-instruct",
            "name": "Llama 3.3 70B",
            "description": "Reliable Fireworks fallback model",
            "provider": "fireworks",
            "default": False,
            "pricing": {"input": 0.45, "output": 1.80},
        },
        "gpt-5-mini": {
            "id": "gpt-5-mini-2025-08-07",
            "name": "GPT-5 Mini",
            "description": "Fast & efficient OpenAI model",
            "provider": "openai",
            "default": False,
            "fixed_temperature": 1,
            "pricing": {"input": 0.25, "output": 2.00},
        },
    }

    AGENT_CONFIGS = {
        "dashboard_agent": {"model": "best", "temperature": 0.3, "max_tokens": 4000},
        "water_flow_agent": {"model": "best", "temperature": 0.2, "max_tokens": 4000},
        "water_quality_agent": {"model": "best", "temperature": 0.2, "max_tokens": 4000},
        "energy_agent": {"model": "best", "temperature": 0.2, "max_tokens": 4000},
        "alerts_agent": {"model": "best", "temperature": 0.2, "max_tokens": 4000},
        "water_balance_agent": {"model": "best", "temperature": 0.3, "max_tokens": 4000},
        "groundwater_agent": {"model": "best", "temperature": 0.2, "max_tokens": 4000},
        "stock_agent": {"model": "best", "temperature": 0.2, "max_tokens": 4000},
        "chat": {"model": "best", "temperature": 0.5, "max_tokens": 4000},
    }

    @classmethod
    def _create_fireworks_llm(cls, model_id: str, temperature: float, max_tokens: int,
                              agent_type: str = "default", **kwargs) -> TracedChatFireworks:
        model_name = model_id.split("/")[-1] if "/" in model_id else model_id

        # Fireworks API requires streaming=True for max_tokens > 4096
        # Force streaming if max_tokens > 4096, otherwise use safe limit
        if max_tokens > 4096:
            use_streaming = True
            logger.info(f"Enabling streaming for Fireworks (max_tokens={max_tokens} > 4096)")
        else:
            use_streaming = False

        config = {
            "api_key": os.getenv('FIREWORKS_API_KEY'),
            "model": model_id,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "agent_type": agent_type,
            "streaming": use_streaming,  # Critical: enables stream=true in API calls
            "ls_metadata": {"ls_provider": "fireworks", "ls_model_name": model_name},
        }
        config.update({k: v for k, v in kwargs.items() if k != "cache"})
        logger.info(f"Creating Fireworks LLM: {model_id} (streaming={use_streaming}, max_tokens={max_tokens})")
        return TracedChatFireworks(**config)

    @classmethod
    def _create_openai_llm(cls, model_id: str, temperature: float, max_tokens: int,
                           agent_type: str = "default", **kwargs):
        if TracedChatOpenAI is None:
            raise ImportError("langchain_openai is not installed. Run: pip install langchain-openai")
        config = {
            "api_key": os.getenv('OPENAI_API_KEY'),
            "model": model_id,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "agent_type": agent_type,
        }
        config.update({k: v for k, v in kwargs.items() if k != "cache"})
        logger.info(f"Creating OpenAI LLM: {model_id}")
        return TracedChatOpenAI(**config)

    @classmethod
    def _create_anthropic_llm(cls, model_id: str, temperature: float, max_tokens: int,
                              agent_type: str = "default", **kwargs) -> TracedChatAnthropic:
        if TracedChatAnthropic is None:
            raise ImportError("langchain_anthropic is not installed. Run: pip install langchain-anthropic")
        base_url = os.getenv('AZURE_ANTHROPIC_BASE_URL')
        api_key = os.getenv('AZURE_ANTHROPIC_API_KEY')

        # LangChain appends /v1/messages automatically
        if base_url and base_url.endswith('/v1/messages'):
            base_url = base_url[:-len('/v1/messages')]

        config = {
            "api_key": api_key,
            "base_url": base_url,
            "model": model_id,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "agent_type": agent_type,
            "default_headers": {
                "api-key": api_key,
                "anthropic-version": "2023-06-01",
                "anthropic-beta": "prompt-caching-2024-07-31",
            },
        }
        config.update({k: v for k, v in kwargs.items() if k != "cache"})
        logger.info(f"Creating Anthropic LLM: {model_id}")
        return TracedChatAnthropic(**config)

    @classmethod
    def _create_google_llm(cls, model_id: str, temperature: float, max_tokens: int,
                           agent_type: str = "default", **kwargs) -> TracedChatGoogleGenerativeAI:
        if TracedChatGoogleGenerativeAI is None:
            raise ImportError("langchain_google_genai is not installed. Run: pip install langchain-google-genai")
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise ValueError("GOOGLE_API_KEY environment variable is not set")

        config = {
            "google_api_key": api_key,
            "model": model_id,
            "temperature": temperature,
            "max_output_tokens": max_tokens,
            "agent_type": agent_type,
            "transport": "rest",  # Avoid gRPC ADC credential issues
        }
        config.update({k: v for k, v in kwargs.items() if k != "cache"})
        logger.info(f"Creating Google LLM: {model_id}")
        return TracedChatGoogleGenerativeAI(**config)

    @classmethod
    def create_llm(cls, agent_type: str = "chat", model: Optional[str] = None,
                   temperature: Optional[float] = None, max_tokens: Optional[int] = None,
                   **kwargs) -> Union[TracedChatFireworks, TracedChatOpenAI]:
        config = cls.AGENT_CONFIGS.get(agent_type, cls.AGENT_CONFIGS["chat"])

        if model:
            resolved_model = cls.MODELS.get(model, model)
        else:
            config_model = config.get("model", "best")
            resolved_model = cls.MODELS.get(config_model, cls.DEFAULT_MODEL)

        final_temperature = temperature if temperature is not None else config["temperature"]
        final_max_tokens = max_tokens if max_tokens is not None else config["max_tokens"]

        return cls._create_fireworks_llm(
            model_id=resolved_model,
            temperature=final_temperature,
            max_tokens=final_max_tokens,
            agent_type=agent_type,
            **kwargs
        )

    @classmethod
    def create_llm_by_key(cls, model_key: str, agent_type: str = "chat",
                          temperature: Optional[float] = None, max_tokens: Optional[int] = None,
                          **kwargs) -> Union[TracedChatFireworks, TracedChatOpenAI, TracedChatAnthropic, TracedChatGoogleGenerativeAI]:
        if model_key not in cls.AVAILABLE_MODELS:
            logger.warning(f"Unknown model key: {model_key}, falling back to default")
            return cls.create_llm(agent_type=agent_type, **kwargs)

        model_config = cls.AVAILABLE_MODELS[model_key]
        model_id = model_config["id"]
        provider = model_config.get("provider", "fireworks")
        agent_config = cls.AGENT_CONFIGS.get(agent_type, cls.AGENT_CONFIGS["chat"])

        if "fixed_temperature" in model_config:
            final_temperature = model_config["fixed_temperature"]
        else:
            final_temperature = temperature if temperature is not None else agent_config["temperature"]

        if "max_tokens_override" in model_config:
            final_max_tokens = model_config["max_tokens_override"]
        else:
            final_max_tokens = max_tokens if max_tokens is not None else agent_config["max_tokens"]

        if provider == "openai":
            return cls._create_openai_llm(model_id, final_temperature, final_max_tokens, agent_type, **kwargs)
        elif provider == "anthropic":
            return cls._create_anthropic_llm(model_id, final_temperature, final_max_tokens, agent_type, **kwargs)
        elif provider == "google":
            return cls._create_google_llm(model_id, final_temperature, final_max_tokens, agent_type, **kwargs)
        else:
            return cls._create_fireworks_llm(model_id, final_temperature, final_max_tokens, agent_type, **kwargs)

    @classmethod
    def get_available_models(cls) -> List[Dict]:
        return [{"key": key, **value} for key, value in cls.AVAILABLE_MODELS.items()]

    @classmethod
    def get_model_id(cls, model_key: Optional[str]) -> Optional[str]:
        if model_key and model_key in cls.AVAILABLE_MODELS:
            return cls.AVAILABLE_MODELS[model_key]["id"]
        return None

    @classmethod
    def get_model_provider(cls, model_key: Optional[str]) -> str:
        if model_key and model_key in cls.AVAILABLE_MODELS:
            return cls.AVAILABLE_MODELS[model_key].get("provider", "fireworks")
        return "fireworks"


def create_fireworks_llm(agent_type: str = "chat", **kwargs) -> TracedChatFireworks:
    return ModelFactory.create_llm(agent_type, **kwargs)
