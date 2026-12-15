from typing import Optional, Union

from IPython.display import HTML, Markdown, display

from .icons import AGENT_ICON_SVG_B64, LLM_ICON_SVG_B64
from .utils import format_content, load_text_file


def display_markdown(text: Union[str, list]):
    """Uses IPython to display markdown output.  `text` can be a string or list"""
    if type(text) is str:
        display(Markdown(text))
    else:
        for t in text:
            display(Markdown(t))


def display_solution(file_name: str, **kwargs):
    """Uses IPython to display markdown content with formatting transformation."""
    content = load_text_file(file_name)

    if file_name.endswith(".py"):
        content = f"```python\n{content}\n```"
    if file_name.endswith(".diff"):
        content = f"```diff\n{content}\n```"

    display(Markdown(format_content(content, kwargs)))


def _extract_text(response) -> str:
    """Pull the text out of a Strands AgentResult, Bedrock Converse response, message dict, or str."""
    try:
        if isinstance(response, str):
            return response
        if hasattr(response, "message"):
            message = response.message
        elif isinstance(response, dict) and "output" in response:
            message = response["output"]["message"]
        elif isinstance(response, dict):
            message = response
        else:
            return str(response)
        texts = [block["text"] for block in message["content"] if "text" in block]
        return "\n\n".join(texts) if texts else str(response)
    except (KeyError, IndexError, TypeError):
        return str(response)


_FONT_STACK = "'Amazon Ember Display', 'Noto Sans Display', 'Helvetica Neue', Arial, sans-serif"


def _markdown_to_html(text: str) -> Optional[str]:
    """Render markdown to HTML with whichever library the kernel has; None if neither is installed."""
    try:
        import markdown

        return markdown.markdown(text, extensions=["fenced_code", "tables"])
    except ImportError:
        pass
    try:
        import mistune

        return mistune.html(text)
    except ImportError:
        return None


def _metric_pill(label: str, value: str, success: Optional[bool] = None) -> str:
    if success is None:
        bg, color = "#F0EBF1", "#43004D"
    elif success:
        bg, color = "#e7f6ec", "#1a7f37"
    else:
        bg, color = "#fdecea", "#b42318"
    return (
        f'<span style="background:{bg}; color:{color}; padding:4px 12px; border-radius:999px; '
        f"font-size:12px; font-weight:600; white-space:nowrap; border:1px solid #D9CCDB;\">"
        f'{label}&nbsp;<strong style="font-weight:700;">{value}</strong></span>'
    )


def _metrics_html(input_tokens=None, output_tokens=None, latency_ms=None, cycle_count=None, tool_metrics=None) -> str:
    """Build a compact row of metric pills: tokens, latency, cycles, and per-tool call counts."""
    pills = []
    if input_tokens is not None:
        pills.append(_metric_pill("⬇ in", f"{input_tokens:,}"))
    if output_tokens is not None:
        pills.append(_metric_pill("⬆ out", f"{output_tokens:,}"))
    if latency_ms is not None:
        pills.append(_metric_pill("⏱", f"{latency_ms / 1000:.2f}s"))
    if cycle_count is not None:
        pills.append(_metric_pill("🔄", f"{cycle_count}"))
    for tool_name, tool_metric in (tool_metrics or {}).items():
        call_count = getattr(tool_metric, "call_count", 0)
        success_count = getattr(tool_metric, "success_count", 0)
        error_count = getattr(tool_metric, "error_count", 0)
        total_time = getattr(tool_metric, "total_time", 0)
        pills.append(
            _metric_pill(
                f"🔧 {tool_name}",
                f"{success_count}/{call_count} · {total_time:.2f}s",
                success=error_count == 0,
            )
        )
    if not pills:
        return ""
    return f"""
        <div style="display: flex; align-items: center; flex-wrap: wrap; gap: 8px;
            margin: 12px 0 2px 0; padding: 8px 14px;
            border: 1px solid #D9CCDB; border-radius: 999px; background: #faf8fb;">
            <span style="flex:0 0 auto; width:22px; height:22px; border-radius:50%; background:#FFBB45; color:#1F0024; display:inline-flex; align-items:center; justify-content:center; font-size:12px; font-weight:700;">📊</span>
            <span style="font-size: 11px; font-weight: 700; color: #693371;
                text-transform: uppercase; letter-spacing: 0.5px;">Metrics</span>
            {"".join(pills)}
        </div>
        """


def _display_response_card(text_content: str, title: str, icon_b64: str, icon_alt: str, metrics_html: str = ""):
    """Display an MLU-styled card: icon + title header, the response body, and an optional metrics row."""
    header = f"""
        <div style="background: #43004D; padding: 10px 18px; display: flex; align-items: center; gap: 12px;">
            <img src="data:image/svg+xml;base64,{icon_b64}" alt="{icon_alt}" width="30" height="30"
                style="flex:0 0 auto; width:30px; height:30px; border-radius:50%; display:block; margin:0;"/>
            <span style="color: #ffffff; font-size: 15px; font-weight: 700; letter-spacing: 0.2px;">{title}</span>
        </div>"""
    card_open = (
        f'<div style="font-family: {_FONT_STACK}; margin: 20px 0; border-radius: 12px; '
        f'border: 1px solid #693371; overflow: hidden;">'
    )
    body_html = _markdown_to_html(text_content)

    if body_html is not None:
        # tex2jax_ignore / mathjax_ignore stop Jupyter from rendering dollar amounts as LaTeX
        display(
            HTML(
                f"""{card_open}{header}
        <div class="tex2jax_ignore mathjax_ignore" style="background: #ffffff; padding: 14px 18px 16px 18px; color: #1F0024;">
            {body_html}
            {metrics_html}
        </div>
    </div>"""
            )
        )
    else:
        # No markdown library in the kernel: header card, then let Jupyter render the markdown
        display(HTML(f"{card_open}{header}</div>"))
        # Escape '$' so Jupyter doesn't render dollar amounts as LaTeX
        display(Markdown(text_content.replace("$", r"$\$$")))
        if metrics_html:
            display(HTML(metrics_html))


def display_agent_response(response, title="Agent Response", show_metrics=False):
    """
    Display an agent's response in a visually appealing format.

    Args:
        response: The AgentResult object containing the message and metrics
        title: Optional title for the response box (default: "Agent Response")
        show_metrics: Whether to display execution metrics and tool usage (default: False)

    Returns:
        None (displays the formatted response)
    """
    metrics_html = ""
    if show_metrics and hasattr(response, "metrics"):
        metrics = response.metrics
        usage = getattr(metrics, "accumulated_usage", None) or {}
        accumulated = getattr(metrics, "accumulated_metrics", None) or {}
        metrics_html = _metrics_html(
            input_tokens=usage.get("inputTokens", 0) if usage else None,
            output_tokens=usage.get("outputTokens", 0) if usage else None,
            latency_ms=accumulated.get("latencyMs", 0),
            cycle_count=getattr(metrics, "cycle_count", 0),
            tool_metrics=getattr(metrics, "tool_metrics", None),
        )

    _display_response_card(_extract_text(response), title, AGENT_ICON_SVG_B64, "Agent", metrics_html)


def display_llm_response(response, title="LLM Response", show_metrics=False):
    """
    Display a plain LLM response (e.g. from bedrock-runtime `converse`) in the same style as
    `display_agent_response`, with an LLM icon so the two are easy to compare.

    Args:
        response: A Bedrock Converse response dict, a message dict, or a string
        title: Optional title for the response box (default: "LLM Response")
        show_metrics: Whether to display token usage and latency (default: False)

    Returns:
        None (displays the formatted response)
    """
    metrics_html = ""
    if show_metrics and isinstance(response, dict) and ("usage" in response or "metrics" in response):
        usage = response.get("usage", {})
        metrics_html = _metrics_html(
            input_tokens=usage.get("inputTokens", 0) if usage else None,
            output_tokens=usage.get("outputTokens", 0) if usage else None,
            latency_ms=response.get("metrics", {}).get("latencyMs"),
        )

    _display_response_card(_extract_text(response), title, LLM_ICON_SVG_B64, "LLM", metrics_html)
