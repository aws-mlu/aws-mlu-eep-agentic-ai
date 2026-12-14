"""
OpenTelemetry Trace Viewer for Jupyter Notebooks
Displays Strands agent traces as a nested, collapsible span tree so that
multi-agent execution (orchestrators, agents-as-tools, swarms, graphs) is easy
to follow.

Why a tree?
    Strands emits a genuine parent/child span hierarchy via OpenTelemetry:

        invoke_agent <orchestrator>
        └─ execute_event_loop_cycle
           ├─ chat                         (model invoke / reasoning)
           └─ execute_tool <sub_agent>     (agent-as-tool)
              └─ invoke_agent <sub_agent>  (the nested agent!)
                 └─ execute_event_loop_cycle
                    ├─ chat
                    └─ execute_tool <kb_search>

    The previous viewer rendered every span in one flat accordion in arrival
    order, which hid this structure. This version reconstructs the hierarchy
    from ``context.span_id`` / ``parent_id`` and renders it as an indented tree
    of native HTML ``<details>`` elements, with per-span detail (agent/tool
    name, model, token usage, prompt, response, tool input/result, duration)
    plus a run summary header.

Strands 1.x span attribute keys (see
https://strandsagents.com/docs/user-guide/observability-evaluation/traces/):
    Agent  : gen_ai.agent.name, gen_ai.user.message, gen_ai.choice,
             gen_ai.request.model, gen_ai.usage.*
    Cycle  : event_loop.cycle_id, gen_ai.user.message, gen_ai.assistant.message,
             gen_ai.choice.message, gen_ai.choice.tool.result
    Model  : gen_ai.user.message, gen_ai.assistant.message, gen_ai.choice,
             gen_ai.request.model, gen_ai.usage.*
    Tool   : gen_ai.tool.name, gen_ai.tool.call.id, tool.status, gen_ai.choice
"""
import html as _html
import json
from datetime import datetime, timezone

# Third-party imports are wrapped so the pure tree-building / HTML-generation
# logic can be imported and unit-tested outside a notebook (where strands and
# ipywidgets may be unavailable).
try:  # pragma: no cover - exercised only inside a notebook
    from IPython.display import display  # noqa: F401
    from ipywidgets import Output, VBox, HTML, Box, Layout
    _WIDGETS_AVAILABLE = True
except Exception:  # pragma: no cover
    display = None
    Output = VBox = HTML = Box = Layout = None
    _WIDGETS_AVAILABLE = False


# Legacy-tolerant attribute lookups: (preferred_key, *fallback_keys)
_PROMPT_KEYS = ("gen_ai.user.message", "gen_ai.prompt")
_RESPONSE_KEYS = ("gen_ai.choice", "gen_ai.choice.message", "gen_ai.completion")
_TOOL_RESULT_KEYS = ("gen_ai.choice.tool.result", "gen_ai.choice")
_TOOL_NAME_KEYS = ("gen_ai.tool.name", "tool.name")
_TOOL_INPUT_KEYS = ("gen_ai.tool.call.arguments", "tool.parameters", "tool.input")
_AGENT_NAME_KEYS = ("gen_ai.agent.name",)
_MODEL_KEYS = ("gen_ai.request.model",)


def _first(attrs, keys):
    """Return the first present, non-empty attribute value among ``keys``."""
    for key in keys:
        if key in attrs and attrs[key] not in (None, "", [], {}):
            return attrs[key]
    return None


class TraceViewer:
    """Display Strands OpenTelemetry traces as a nested span tree in Jupyter."""

    # ------------------------------------------------------------------ #
    # Construction / telemetry wiring
    # ------------------------------------------------------------------ #
    def __init__(self, title="Agent Traces", compact=True, max_value_chars=1200):
        """
        Args:
            title: Widget title.
            compact: If True, only the top-level span of each tree starts
                expanded; nested spans start collapsed. If False, every span
                starts expanded.
            max_value_chars: Long attribute values are truncated to this many
                characters in the inline view (the full value is always
                available in the raw-attributes drawer).
        """
        self.title = title
        self.compact = compact
        self.max_value_chars = max_value_chars
        self.traces = []          # arrival-ordered list of span records
        self._container = None     # HTML widget the tree is rendered into
        self._auto_render = False  # re-render on every incoming span

        if _WIDGETS_AVAILABLE:
            # Lazy strands import keeps the module importable without strands.
            from strands.telemetry import StrandsTelemetry
            self.telemetry = StrandsTelemetry()
            self.telemetry.setup_console_exporter(out=self, formatter=self._format_span)

            self.query_output = Output()
            self.response_output = Output()
            self._container = HTML(value=self._empty_html())
            self.widget = VBox([
                HTML(f"<h3>{_html.escape(title)}</h3>"),
                self.query_output,
                self._container,
                self.response_output,
            ])
        else:  # pragma: no cover
            self.telemetry = None
            self.query_output = self.response_output = self.widget = None

    # ------------------------------------------------------------------ #
    # Span ingestion (called by the console exporter formatter)
    # ------------------------------------------------------------------ #
    def _format_span(self, span):
        """Parse an exported span and store it. Returns '' (nothing to stdout)."""
        try:
            data = json.loads(span.to_json())
        except (json.JSONDecodeError, AttributeError, TypeError) as exc:
            print(f"❌ Error parsing span data: {exc}")
            return ""

        ctx = data.get("context") or {}
        record = {
            "name": data.get("name", "Unknown"),
            "data": data,
            "span_id": ctx.get("span_id"),
            "parent_id": data.get("parent_id"),
            "start": data.get("start_time"),
            "end": data.get("end_time"),
        }
        self.traces.append(record)

        if self._auto_render and self._container is not None:
            try:
                self._container.value = self._tree_html()
            except Exception as exc:  # pragma: no cover
                print(f"❌ Error rendering trace tree: {exc}")
        return ""  # never write to the console buffer

    # ------------------------------------------------------------------ #
    # Tree construction (pure logic - unit testable)
    # ------------------------------------------------------------------ #
    def _build_forest(self):
        """
        Reconstruct the span forest from parent_id / span_id relationships.

        Returns a list of root nodes. Each node is a dict:
            {"record": <span record>, "children": [<node>, ...]}
        Children (and roots) are ordered by start time. If spans carry no
        id/parent information, falls back to a flat forest in arrival order.
        """
        by_id = {}
        for rec in self.traces:
            sid = rec.get("span_id")
            if sid:
                by_id[sid] = {"record": rec, "children": []}

        if not by_id:
            # No hierarchy info available - degrade to a flat list.
            return [{"record": rec, "children": []} for rec in self.traces]

        roots = []
        for rec in self.traces:
            sid = rec.get("span_id")
            if not sid:
                # Span without an id: treat as its own root so it is not lost.
                roots.append({"record": rec, "children": []})
                continue
            node = by_id[sid]
            pid = rec.get("parent_id")
            if pid and pid in by_id and pid != sid:
                by_id[pid]["children"].append(node)
            else:
                roots.append(node)

        def sort_key(node):
            # Normalize to a numeric timestamp so spans with missing or
            # mixed-type start values (ISO string vs. epoch ns) sort safely.
            ts = self._parse_ts(node["record"].get("start"))
            return ts.timestamp() if ts else 0.0

        for node in by_id.values():
            node["children"].sort(key=sort_key)
        roots.sort(key=sort_key)
        return roots

    # ------------------------------------------------------------------ #
    # Span interpretation helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _classify(name):
        """Map a span name to a coarse type used for icons/titles."""
        n = (name or "").lower()
        if n.startswith("invoke_agent") or n.startswith("invoke_swarm") or n.startswith("invoke_graph"):
            return "agent"
        if "cycle" in n or "event_loop" in n:
            return "cycle"
        if n.startswith("execute_tool") or n.startswith("tool"):
            return "tool"
        if n == "chat" or "model" in n or "invoke_model" in n or "stream" in n:
            return "model"
        if "error" in n:
            return "error"
        return "other"

    _ICONS = {
        "agent": "🤖",
        "cycle": "🔄",
        "tool": "🔧",
        "model": "💬",
        "error": "❌",
        "other": "▫️",
    }

    def _icon(self, span_type):
        return self._ICONS.get(span_type, "▫️")

    @staticmethod
    def _parse_ts(value):
        """Parse an OTel timestamp (ISO 8601 string, or epoch ns) to datetime."""
        if not value:
            return None
        if isinstance(value, (int, float)):
            try:
                return datetime.fromtimestamp(value / 1e9, tz=timezone.utc)
            except Exception:
                return None
        s = str(value).strip()
        try:
            if s.endswith("Z"):
                s = s[:-1] + "+00:00"
            return datetime.fromisoformat(s)
        except Exception:
            try:
                return datetime.fromtimestamp(int(s) / 1e9, tz=timezone.utc)
            except Exception:
                return None

    def _duration_ms(self, record):
        """Return span duration in milliseconds, or None if unknown."""
        start = self._parse_ts(record.get("start"))
        end = self._parse_ts(record.get("end"))
        if start and end:
            delta = (end - start).total_seconds() * 1000.0
            if delta >= 0:
                return delta
        return None

    @staticmethod
    def _fmt_duration(ms):
        if ms is None:
            return None
        if ms < 1000:
            return f"{ms:.0f} ms"
        return f"{ms / 1000.0:.2f} s"

    def _node_title(self, record):
        """Build a human-readable title for a span node."""
        name = record.get("name", "Unknown")
        span_type = self._classify(name)
        attrs = (record.get("data") or {}).get("attributes", {}) or {}

        if span_type == "agent":
            agent = _first(attrs, _AGENT_NAME_KEYS)
            if agent:
                return f"Agent: {agent}"
            # Fall back to the trailing part of "invoke_agent <name>".
            parts = name.split(" ", 1)
            return f"Agent: {parts[1]}" if len(parts) > 1 else "Agent"
        if span_type == "tool":
            tool = _first(attrs, _TOOL_NAME_KEYS)
            if not tool:
                parts = name.split(" ", 1)
                tool = parts[1] if len(parts) > 1 else "tool"
            return f"Tool: {tool}"
        if span_type == "cycle":
            cycle_id = attrs.get("event_loop.cycle_id")
            if cycle_id:
                return f"Event loop cycle ({str(cycle_id)[:8]})"
            return "Event loop cycle"
        if span_type == "model":
            model = _first(attrs, _MODEL_KEYS)
            return f"Model invoke — {model}" if model else "Model invoke (chat)"
        return name

    def _tokens(self, attrs):
        """Return (input_tokens, output_tokens) as ints or (None, None)."""
        def _int(*keys):
            for key in keys:
                if key in attrs:
                    try:
                        return int(attrs[key])
                    except (TypeError, ValueError):
                        return None
            return None
        return (
            _int("gen_ai.usage.input_tokens", "gen_ai.usage.prompt_tokens"),
            _int("gen_ai.usage.output_tokens", "gen_ai.usage.completion_tokens"),
        )

    def _badges(self, record):
        """Small metadata chips shown on the span summary line."""
        attrs = (record.get("data") or {}).get("attributes", {}) or {}
        badges = []

        dur = self._fmt_duration(self._duration_ms(record))
        if dur:
            badges.append(("dur", f"⏱ {dur}"))

        in_tok, out_tok = self._tokens(attrs)
        if in_tok is not None or out_tok is not None:
            badges.append(("tok", f"🔢 {in_tok or 0}→{out_tok or 0} tok"))

        status = attrs.get("tool.status")
        if status:
            ok = str(status).lower() in ("success", "ok", "succeeded")
            badges.append(("ok" if ok else "err", f"{'✅' if ok else '⚠️'} {status}"))

        return badges

    # ------------------------------------------------------------------ #
    # HTML rendering (pure logic - unit testable)
    # ------------------------------------------------------------------ #
    def _truncate(self, text):
        text = str(text)
        if len(text) > self.max_value_chars:
            return text[: self.max_value_chars] + f" … (+{len(text) - self.max_value_chars} chars)"
        return text

    def _detail_rows(self, record):
        """Return a list of (label, value) detail rows for a span."""
        attrs = (record.get("data") or {}).get("attributes", {}) or {}
        span_type = self._classify(record.get("name", ""))
        rows = []

        operation = attrs.get("gen_ai.operation.name")
        if operation:
            rows.append(("Operation", operation))

        agent = _first(attrs, _AGENT_NAME_KEYS)
        if agent:
            rows.append(("Agent", agent))

        if span_type == "tool":
            tool = _first(attrs, _TOOL_NAME_KEYS)
            if tool:
                rows.append(("Tool", tool))
            call_id = attrs.get("gen_ai.tool.call.id")
            if call_id:
                rows.append(("Call ID", call_id))
            tool_input = _first(attrs, _TOOL_INPUT_KEYS)
            if tool_input is not None:
                rows.append(("Input", tool_input))

        model = _first(attrs, _MODEL_KEYS)
        if model:
            rows.append(("Model", model))

        in_tok, out_tok = self._tokens(attrs)
        if in_tok is not None or out_tok is not None:
            total = attrs.get("gen_ai.usage.total_tokens")
            token_str = f"{in_tok or 0} in / {out_tok or 0} out"
            if total is not None:
                token_str += f" / {total} total"
            cache_r = attrs.get("gen_ai.usage.cache_read_input_tokens")
            cache_w = attrs.get("gen_ai.usage.cache_write_input_tokens")
            if cache_r or cache_w:
                token_str += f" (cache {cache_r or 0}r/{cache_w or 0}w)"
            rows.append(("Tokens", token_str))

        cycle_id = attrs.get("event_loop.cycle_id")
        if cycle_id and span_type == "cycle":
            rows.append(("Cycle ID", cycle_id))

        prompt = _first(attrs, _PROMPT_KEYS)
        if prompt is not None:
            rows.append(("Prompt", prompt))

        if span_type == "tool":
            result = _first(attrs, _TOOL_RESULT_KEYS)
            if result is not None:
                rows.append(("Result", result))
        else:
            response = _first(attrs, _RESPONSE_KEYS)
            if response is not None:
                rows.append(("Response", response))

        for key in ("error.type", "error.message", "exception.type", "exception.message"):
            if key in attrs:
                rows.append((key, attrs[key]))

        return rows

    def _detail_rows_html(self, record):
        rows = self._detail_rows(record)
        parts = []
        for label, value in rows:
            val_html = _html.escape(self._truncate(value))
            parts.append(
                f'<div class="tv-row"><span class="tv-label">{_html.escape(str(label))}</span>'
                f'<span class="tv-val">{val_html}</span></div>'
            )

        # Raw attribute drawer (always collapsed) for power users.
        try:
            raw = json.dumps(record.get("data", {}), indent=2, default=str)
        except Exception:
            raw = str(record.get("data", {}))
        parts.append(
            '<details class="tv-raw"><summary>Raw span attributes</summary>'
            f'<pre>{_html.escape(raw)}</pre></details>'
        )
        return "".join(parts)

    def _render_node(self, node, depth=0):
        record = node["record"]
        span_type = self._classify(record.get("name", ""))
        icon = self._icon(span_type)
        title = _html.escape(self._node_title(record))

        badge_html = "".join(
            f'<span class="tv-badge tv-badge-{cls}">{_html.escape(text)}</span>'
            for cls, text in self._badges(record)
        )

        # Expansion policy: full mode expands everything; compact expands only
        # the outermost span of each tree.
        expanded = (not self.compact) or depth == 0
        open_attr = " open" if expanded else ""

        children_html = "".join(self._render_node(child, depth + 1) for child in node["children"])
        child_count = len(node["children"])
        count_html = (
            f'<span class="tv-count">{child_count} child span'
            f'{"s" if child_count != 1 else ""}</span>' if child_count else ""
        )

        return (
            f'<details class="tv-node tv-{span_type}"{open_attr}>'
            f'<summary><span class="tv-icon">{icon}</span>'
            f'<span class="tv-title">{title}</span>{badge_html}{count_html}</summary>'
            f'<div class="tv-body">{self._detail_rows_html(record)}{children_html}</div>'
            f"</details>"
        )

    def _summary_header(self):
        """Aggregate run stats shown above the tree."""
        n_agents = n_tools = n_cycles = n_models = 0
        in_total = out_total = 0
        for rec in self.traces:
            st = self._classify(rec.get("name", ""))
            if st == "agent":
                n_agents += 1
            elif st == "tool":
                n_tools += 1
            elif st == "cycle":
                n_cycles += 1
            elif st == "model":
                n_models += 1
                attrs = (rec.get("data") or {}).get("attributes", {}) or {}
                in_tok, out_tok = self._tokens(attrs)
                in_total += in_tok or 0
                out_total += out_tok or 0

        chips = [
            f"{len(self.traces)} spans",
            f"🤖 {n_agents} agent invocations",
            f"🔧 {n_tools} tool calls",
            f"🔄 {n_cycles} cycles",
            f"💬 {n_models} model calls",
        ]
        if in_total or out_total:
            chips.append(f"🔢 {in_total} in / {out_total} out tokens")
        chip_html = "".join(f'<span class="tv-chip">{_html.escape(c)}</span>' for c in chips)
        return f'<div class="tv-summary">{chip_html}</div>'

    _STYLE = """
<style>
.tv-wrap { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; font-size: 13px; }
.tv-summary { margin: 0 0 10px 0; }
.tv-chip { display: inline-block; background: #eef2f7; color: #334; border-radius: 12px;
           padding: 2px 10px; margin: 2px 4px 2px 0; font-size: 12px; font-weight: 600; }
.tv-node { border: 1px solid #e3e6ea; border-radius: 6px; margin: 4px 0; background: #fff; }
.tv-node > summary { list-style: none; cursor: pointer; padding: 6px 10px; display: flex;
                     align-items: center; flex-wrap: wrap; gap: 6px; border-radius: 6px; }
.tv-node > summary::-webkit-details-marker { display: none; }
.tv-node > summary:hover { background: #f6f8fa; }
.tv-icon { font-size: 14px; }
.tv-title { font-weight: 600; color: #1a1a1a; }
.tv-count { color: #8a94a0; font-size: 11px; margin-left: 4px; }
.tv-badge { font-size: 11px; border-radius: 4px; padding: 1px 6px; font-weight: 600; }
.tv-badge-dur { background: #eef2ff; color: #3949ab; }
.tv-badge-tok { background: #ecfdf3; color: #027a48; }
.tv-badge-ok  { background: #ecfdf3; color: #027a48; }
.tv-badge-err { background: #fef3f2; color: #b42318; }
.tv-body { padding: 4px 10px 8px 22px; border-left: 2px solid #f0f2f4; margin-left: 10px; }
.tv-row { display: flex; gap: 8px; padding: 2px 0; align-items: baseline; }
.tv-label { flex: 0 0 90px; color: #667085; font-weight: 600; text-transform: uppercase;
            font-size: 10px; letter-spacing: .04em; padding-top: 2px; }
.tv-val { flex: 1; white-space: pre-wrap; word-break: break-word; color: #222; }
.tv-raw { margin-top: 6px; }
.tv-raw > summary { cursor: pointer; color: #8a94a0; font-size: 11px; }
.tv-raw pre { background: #f8f9fa; border-radius: 4px; padding: 8px; overflow-x: auto;
              font-size: 11px; max-height: 320px; }
/* Type accents */
.tv-agent  > summary { background: #f5f3ff; border-left: 3px solid #7c3aed; }
.tv-tool   > summary { background: #fffbeb; border-left: 3px solid #d97706; }
.tv-cycle  > summary { background: #f0f9ff; border-left: 3px solid #0284c7; }
.tv-model  > summary { background: #f8fafc; border-left: 3px solid #64748b; }
.tv-error  > summary { background: #fef2f2; border-left: 3px solid #dc2626; }
</style>
"""

    def _empty_html(self):
        return f'{self._STYLE}<div class="tv-wrap"><em>No spans captured yet.</em></div>'

    def _tree_html(self):
        """Render the full trace forest to an HTML string."""
        if not self.traces:
            return self._empty_html()
        roots = self._build_forest()
        body = "".join(self._render_node(root, depth=0) for root in roots)
        return f'{self._STYLE}<div class="tv-wrap">{self._summary_header()}{body}</div>'

    # ------------------------------------------------------------------ #
    # Graph / Swarm response extraction (unchanged public behavior)
    # ------------------------------------------------------------------ #
    def _is_graph_or_swarm_output(self, response):
        """Check if a response looks like Graph or Swarm output."""
        try:
            result_str = str(response)
            return any(pattern in result_str for pattern in [
                "results={", "GraphState", "final_answer", "invoke_agent", "END",
                ".results[", "nodes=", "edges=", "agent=", "messages=",
                "context_variables=", "SwarmResult", "Swarm", "handoff",
            ])
        except Exception:
            return False

    def _extract_dict_value(self, text, key):
        """Extract a value for ``key`` from a string representation of a dict."""
        try:
            import re
            patterns = [
                rf"'{key}':\s*'([^']*)'",
                rf'"{key}":\s*"([^"]*)"',
                rf"'{key}':\s*([^,}}]+)",
                rf'"{key}":\s*([^,}}]+)',
            ]
            for pattern in patterns:
                match = re.search(pattern, text)
                if match:
                    return match.group(1).strip()
            return None
        except Exception:
            return None

    def _extract_graph_final_node(self, result):
        return ("For Swarm and Graph outputs, please inspect the output of "
                "specific nodes/agents as shown below.")

    def _extract_final_result(self, response, compact_graph=True):
        """Extract clean text from an agent response."""
        try:
            result = response.result if hasattr(response, "result") and response.result else response

            if compact_graph and self._is_graph_or_swarm_output(response):
                return self._extract_graph_final_node(result)

            if isinstance(result, dict):
                if "role" in result and "content" in result:
                    content = result.get("content", [])
                    if isinstance(content, list) and content:
                        if isinstance(content[0], dict) and "text" in content[0]:
                            return content[0]["text"]
                    elif isinstance(content, str):
                        return content
                elif "text" in result:
                    return result["text"]

            text = str(result)
            if text.startswith("{'role': 'assistant', 'content': [{'text': '") and text.endswith("'}]}"):
                try:
                    import ast
                    parsed = ast.literal_eval(text)
                    if isinstance(parsed, dict) and "content" in parsed:
                        content = parsed["content"]
                        if isinstance(content, list) and content:
                            if isinstance(content[0], dict) and "text" in content[0]:
                                return content[0]["text"]
                except Exception:
                    # Best-effort parse only; if literal_eval fails, keep the original string.
                    pass
            return text
        except Exception as exc:
            return f"Error extracting result: {exc}"

    # ------------------------------------------------------------------ #
    # Public run / display API
    # ------------------------------------------------------------------ #
    def run(self, agent, query, mcp_client=None):
        """
        Run an agent with a query and display the trace tree + response.

        Args:
            agent: Strands agent (or multi-agent orchestrator) to run.
            query: User query string.
            mcp_client: Optional MCP client context manager.

        Returns:
            The agent response.
        """
        if not _WIDGETS_AVAILABLE:  # pragma: no cover
            raise RuntimeError("TraceViewer.run requires IPython/ipywidgets (run inside Jupyter).")

        query_output = Output()
        response_output = Output()
        tree_container = HTML(value=self._empty_html())
        trace_box = Box(
            [tree_container],
            layout=Layout(border="1px solid #ddd", padding="10px", margin="10px 0", width="99%"),
        )

        display(VBox([
            HTML("<h4>Agent Execution</h4>"),
            query_output,
            trace_box,
            response_output,
        ]))

        with query_output:
            print(f"👤 User: {query}")

        # Fresh capture for this run; render into this run's container.
        # Save the persistent widget's container and auto-render flag so live
        # rendering via the persistent widget (display()/clear()) keeps working
        # after run().
        self.traces = []
        old_container = self._container
        old_auto_render = self._auto_render
        self._container = tree_container
        self._auto_render = True

        try:
            if mcp_client:
                with mcp_client:
                    response = agent(query)
            else:
                response = agent(query)
        except Exception as exc:
            with response_output:
                print(f"❌ Error running agent: {exc}")
            return None
        finally:
            # Restore the persistent container/flag first — the final render
            # reads only self.traces, so it does not depend on self._container.
            # Guarding the render ensures a rendering error can neither skip the
            # restore nor mask the intended return value.
            self._container = old_container
            self._auto_render = old_auto_render
            try:
                tree_container.value = self._tree_html()
            except Exception as exc:  # pragma: no cover
                print(f"❌ Error rendering trace tree: {exc}")

        with response_output:
            print("🤖 Agent:")
            try:
                final_result = self._extract_final_result(response, compact_graph=True)
                response_text = (
                    str(final_result).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                )
                display(HTML(
                    '<pre style="white-space: pre-wrap; font-family: inherit; background: #f8f9fa; '
                    'padding: 10px; border-radius: 4px; border-left: 3px solid #007bff;">'
                    f"{response_text}</pre>"
                ))
                print("-" * 80)
            except Exception as exc:
                print(f"❌ Error displaying response: {exc}")
                print(f"Raw response: {response}")

        return response

    def debug_traces(self):
        """Print a compact summary of captured spans and their hierarchy."""
        if not getattr(self, "traces", None):
            print("No traces available")
            return
        print(f"Total spans: {len(self.traces)}")
        roots = self._build_forest()

        def _walk(node, depth):
            rec = node["record"]
            attrs = (rec.get("data") or {}).get("attributes", {}) or {}
            dur = self._fmt_duration(self._duration_ms(rec)) or "?"
            span_type = self._classify(rec.get("name", ""))
            label = self._node_title(rec)
            # The title already carries the agent/tool name, and for model
            # spans it already carries the model, so surface the model only
            # when it isn't already embedded in the title.
            extra = "" if span_type == "model" else (_first(attrs, _MODEL_KEYS) or "")
            suffix = f" ({extra})" if extra else ""
            print(f"{'  ' * depth}• {label}  [{dur}]{suffix}")
            for child in node["children"]:
                _walk(child, depth + 1)

        for root in roots:
            _walk(root, 0)

    def write(self, data):
        """Stream sink for the console exporter (handled in _format_span)."""
        return len(data)

    def flush(self):
        """No-op flush for stream compatibility."""

    def display(self):
        """Display the persistent widget (spans render live as they arrive)."""
        if not _WIDGETS_AVAILABLE:  # pragma: no cover
            raise RuntimeError("TraceViewer.display requires IPython/ipywidgets.")
        self._auto_render = True
        display(self.widget)

    def clear(self):
        """Clear trace history and reset the display."""
        self.traces = []
        if self._container is not None:
            self._container.value = self._empty_html()
        if self.query_output is not None:
            with self.query_output:
                self.query_output.clear_output()
        if self.response_output is not None:
            with self.response_output:
                self.response_output.clear_output()


class CompactTraceViewer(TraceViewer):
    """Trace viewer that starts with nested spans collapsed."""

    def __init__(self, title="Agent Traces"):
        super().__init__(title=title, compact=True)


def is_graphprint(response):
    """
    Convenience check for whether a response is Graph or Swarm output.
    Usage: is_graphprint(response.results["qa"].result)
    """
    viewer = TraceViewer.__new__(TraceViewer)  # avoid telemetry setup
    return viewer._is_graph_or_swarm_output(response)


def setup_trace_viewer(compact=True, title="Agent Traces"):
    """
    Quick setup for trace viewing.

    Args:
        compact: Start nested spans collapsed (True) or fully expanded (False).
        title: Widget title.

    Returns:
        A displayed TraceViewer instance.

    Example:
        viewer = setup_trace_viewer()
        response = viewer.run(agent, "Your query")
    """
    viewer = CompactTraceViewer(title) if compact else TraceViewer(title, compact=False)
    viewer.display()
    return viewer
