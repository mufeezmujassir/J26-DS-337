"""Progressive Preference Elicitation (PPE) module.
"""

from .config import PPEConfigError, load_config
from .gap_analysis import (
    GapAnalysisResult,
    GapItem,
    QuestionSelection,
    analyze_gaps,
    select_next_question,
)
from .llm_client import (
    FakeLLMClient,
    GeminiLLMClient,
    LLMClient,
    LLMClientError,
    LLMConfigurationError,
    LLMSDKUnavailable,
)
from .llm_extractor import (
    LLM_OUTPUT_FIELDS,
    LLM_OUTPUT_SCHEMA,
    LLMExtractionResult,
    LLMOutput,
    MergeResult,
    build_prompt,
    extract_all,
    extract_llm_fields,
    find_evidence,
    merge_extraction,
    parse_llm_output,
)
from .models import (
    ChatMessage,
    ExtractedField,
    FieldConflict,
    FieldState,
    PPEBuildResult,
    Question,
    QuestionAnswer,
    SessionState,
)
from .rule_extractor import RuleExtractionResult, extract_rules

__all__ = [
    "PPEConfigError",
    "load_config",
    "GapAnalysisResult",
    "GapItem",
    "QuestionSelection",
    "analyze_gaps",
    "select_next_question",
    "ChatMessage",
    "ExtractedField",
    "FieldConflict",
    "FieldState",
    "PPEBuildResult",
    "Question",
    "QuestionAnswer",
    "SessionState",
    "RuleExtractionResult",
    "extract_rules",
    "LLMClient",
    "FakeLLMClient",
    "GeminiLLMClient",
    "LLMClientError",
    "LLMConfigurationError",
    "LLMSDKUnavailable",
    "LLM_OUTPUT_FIELDS",
    "LLM_OUTPUT_SCHEMA",
    "LLMOutput",
    "LLMExtractionResult",
    "MergeResult",
    "build_prompt",
    "parse_llm_output",
    "find_evidence",
    "extract_llm_fields",
    "merge_extraction",
    "extract_all",
]
