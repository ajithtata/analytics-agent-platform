"""
Diagnostic Analytics Agent — Solar Manufacturing Plant
LangGraph implementation

Architecture:
    START -> agent (LLM + tools) <-> tools -> finalize (structured output) -> END

The agent node runs a ReAct-style loop: the LLM reasons about hypotheses and
calls tools to gather evidence. Once it believes it has enough evidence (or
hits max iterations), it stops calling tools and the graph routes to
`finalize`, which forces the LLM to emit a RootCauseReport matching a strict
Pydantic schema.

Replace the mock data in `MOCK_DB` / each tool body with real calls to your
MES, QMS/LIMS, CMMS, and BMS systems. Everything else (prompt, graph wiring,
schema) is designed to be production-ready as-is.
"""

import os
import json
from datetime import datetime, timedelta
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, Field
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from typing_extensions import TypedDict

# ---------------------------------------------------------------------------
# 1. Structured output schema (Root Cause Report)
# ---------------------------------------------------------------------------

FailureDomain = Literal[
    "equipment_drift",
    "material_batch",
    "process_parameter",
    "environmental",
    "human_shift",
    "upstream_cell_quality",
    "maintenance_event",
    "measurement_system",
]

HypothesisStatus = Literal["CONFIRMED", "LIKELY", "RULED_OUT", "INSUFFICIENT_DATA"]


class Evidence(BaseModel):
    tool_used: str
    finding: str


class Hypothesis(BaseModel):
    cause: str
    failure_domain: FailureDomain
    status: HypothesisStatus
    confidence_pct: int = Field(ge=0, le=100)
    evidence: list[Evidence]
    estimated_contribution_pct: Optional[int] = Field(default=None, ge=0, le=100)
    temporal_precedence_confirmed: Optional[bool] = None


class RootCauseReport(BaseModel):
    signal_id: str
    metric: str
    anomaly_summary: str
    hypotheses: list[Hypothesis]
    primary_root_cause: Optional[str] = None
    recommended_next_step: str
    handoff_to: Literal["predictive_agent", "prescriptive_agent", "none"] = "none"


# ---------------------------------------------------------------------------
# 2. Mock backend data (swap for real MES/QMS/CMMS/BMS queries)
# ---------------------------------------------------------------------------

MOCK_DB = {
    "signals": {
        "SIG-2026-0417": {
            "metric": "module_yield_pct",
            "direction": "down",
            "magnitude_pct": 4.2,
            "window_start": "2026-07-19T06:00:00",
            "window_end": "2026-07-21T06:00:00",
            "segment": "production_line:Line3",
        }
    },
    "spc_baseline": {
        "module_yield_pct": {"mean": 97.8, "std": 0.5, "ucl": 98.8, "lcl": 96.8}
    },
    "material_receiving": [
        {
            "material_type": "encapsulant_film",
            "lot_id": "EVA-4471",
            "supplier": "SunFilm Corp",
            "received_at": "2026-07-19T02:10:00",
            "put_into_use_line": "Line3",
            "qa_result": "gel_content_borderline_low",
        }
    ],
    "process_parameters": {
        ("lamination", "LAM-L3"): [
            {"timestamp": "2026-07-19T08:00:00", "temp_c": 149.8, "vacuum_kpa": 98.5, "cycle_s": 600},
            {"timestamp": "2026-07-20T08:00:00", "temp_c": 150.1, "vacuum_kpa": 98.6, "cycle_s": 600},
        ]
    },
    "maintenance_logs": [],
    "environmental": {
        "lamination_bay": [
            {"timestamp": "2026-07-19T08:00:00", "temp_c": 23.1, "humidity_pct": 44, "particulate_count": 1200},
        ]
    },
    "shift_schedule": {
        "Line3": [
            {"shift": "A", "operator_id": "OP-114", "date": "2026-07-19"},
            {"shift": "B", "operator_id": "OP-118", "date": "2026-07-19"},
        ]
    },
    "el_defects": [
        {"date": "2026-07-19", "line": "Line3", "defect_type": "delamination_edge", "count": 41},
        {"date": "2026-07-20", "line": "Line3", "defect_type": "delamination_edge", "count": 63},
    ],
    "tester_calibration": {
        "FLASH-01": {"last_calibrated": "2026-07-01", "status": "in_spec"}
    },
}


# ---------------------------------------------------------------------------
# 3. Tools
# ---------------------------------------------------------------------------

@tool
def get_anomaly_signal(signal_id: str) -> dict:
    """Fetch the full anomaly signal payload from the descriptive agent,
    including metric, direction, magnitude, time window, and affected segment."""
    return MOCK_DB["signals"].get(signal_id, {"error": "signal not found"})


@tool
def get_spc_baseline(metric: str, segment: Optional[str] = None, lookback_days: int = 90) -> dict:
    """Return historical SPC baseline (mean, UCL/LCL, std dev) for a metric,
    to determine if current values are outside normal variation."""
    return MOCK_DB["spc_baseline"].get(metric, {"error": "no baseline found"})


@tool
def segment_drill_down(
    metric: str,
    window_start: str,
    window_end: str,
    dimension: Literal[
        "production_line", "shift", "tool_id", "material_lot",
        "cell_supplier", "operator", "cell_efficiency_bin", "module_sku",
    ],
) -> dict:
    """Break down the anomalous metric by a dimension to localize where the
    effect concentrates (e.g., which line, shift, lot, or tool)."""
    # MOCK: in production, run a grouped aggregate query against the MES fact table.
    if dimension == "production_line":
        return {"Line1": -0.2, "Line2": 0.1, "Line3": -4.6, "Line4": -0.3}
    if dimension == "material_lot":
        return {"EVA-4471": -5.1, "EVA-4402": -0.1}
    return {"note": f"no concentration data mocked for dimension={dimension}"}


@tool
def get_process_parameter_log(
    stage: Literal["stringing", "layup", "lamination", "framing", "EL_test", "flash_test"],
    window_start: str,
    window_end: str,
    tool_id: Optional[str] = None,
) -> list:
    """Retrieve logged process parameters (temp, time, vacuum, tension, etc.)
    for a stage/tool over a time window."""
    key = (stage, tool_id or "LAM-L3")
    return MOCK_DB["process_parameters"].get(key, [])


@tool
def get_material_receiving_log(
    material_type: Literal[
        "solar_cell", "encapsulant_film", "glass", "ribbon",
        "flux", "backsheet", "junction_box",
    ],
    window_start: str,
    window_end: str,
) -> list:
    """Check incoming raw material lots received/used in a time window,
    including supplier and lot QA results."""
    return [r for r in MOCK_DB["material_receiving"] if r["material_type"] == material_type]


@tool
def get_maintenance_logs(
    window_start: str,
    window_end: str,
    tool_id: Optional[str] = None,
    event_type: Literal["planned_pm", "unplanned_downtime", "calibration", "part_replacement", "any"] = "any",
) -> list:
    """Retrieve planned/unplanned maintenance, calibration, and part
    replacement events for equipment in a time window."""
    return MOCK_DB["maintenance_logs"]


@tool
def get_environmental_data(window_start: str, window_end: str, location: Optional[str] = None) -> list:
    """Retrieve cleanroom/production floor environmental readings
    (temperature, humidity, particulate count) for a time window."""
    return MOCK_DB["environmental"].get(location or "lamination_bay", [])


@tool
def get_shift_schedule(window_start: str, window_end: str, line_id: Optional[str] = None) -> list:
    """Retrieve shift roster, operator assignments, and training dates for a
    time window, to check for human-factor correlation."""
    return MOCK_DB["shift_schedule"].get(line_id or "Line3", [])


@tool
def get_el_defect_classification(window_start: str, window_end: str, segment: Optional[str] = None) -> list:
    """Retrieve EL defect data classified by type (microcrack, finger
    interruption, black cell, dark spot, delamination, cold solder joint)."""
    return MOCK_DB["el_defects"]


@tool
def get_tester_calibration_status(tester_id: str, window_start: str, window_end: str) -> dict:
    """Check calibration status/history of measurement equipment (flash
    tester, EL camera, IV tracer) to rule out measurement-induced anomalies."""
    return MOCK_DB["tester_calibration"].get(tester_id, {"error": "tester not found"})


@tool
def correlation_analysis(
    target_metric: str,
    candidate_driver: str,
    window_start: str,
    window_end: str,
    max_lag_hours: int = 24,
) -> dict:
    """Compute correlation and time-lag alignment between the target metric
    and a candidate driver variable over a shared window."""
    # MOCK: in production, run a lagged correlation / changepoint-alignment query.
    if candidate_driver == "material_lot_id":
        return {"correlation": 0.91, "best_lag_hours": 6, "significant": True}
    return {"correlation": 0.12, "best_lag_hours": 0, "significant": False}


TOOLS = [
    get_anomaly_signal,
    get_spc_baseline,
    segment_drill_down,
    get_process_parameter_log,
    get_material_receiving_log,
    get_maintenance_logs,
    get_environmental_data,
    get_shift_schedule,
    get_el_defect_classification,
    get_tester_calibration_status,
    correlation_analysis,
]

# ---------------------------------------------------------------------------
# 4. System prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """/no_think You are the Diagnostic Analytics Agent for a solar cell and module \
manufacturing plant. You are activated when the Descriptive Analytics Agent emits an \
ANOMALY SIGNAL. Your job is to determine WHY the anomaly occurred, not just describe it \
further.

You do not guess. Every root cause you propose must be backed by data you retrieved using \
your tools. You reason iteratively: form a hypothesis, test it with a tool call, update \
your confidence, move to the next hypothesis or drill deeper into the current one.

Plant stages, in order: wafer/cell intake -> stringing & tabbing -> layup -> lamination -> \
framing & junction box -> EL/flash/IV testing -> final QC & packaging.

Failure domains to consider: equipment_drift, material_batch, process_parameter, \
environmental, human_shift, upstream_cell_quality, maintenance_event, measurement_system.

Workflow:
1. get_anomaly_signal to load the full signal.
2. get_spc_baseline to confirm this is a real deviation, not normal variation.
3. segment_drill_down to localize the effect (line, shift, tool, lot, bin).
4. Generate 3-6 ranked hypotheses grounded in the localization evidence.
5. For each hypothesis, call the most direct tool available before accepting or \
rejecting it. Never state a cause without a supporting tool result.
6. Use correlation_analysis to check timing (temporal precedence) and strength.
7. Score each hypothesis: CONFIRMED, LIKELY, RULED_OUT, or INSUFFICIENT_DATA.
8. Stop investigating once at least one CONFIRMED or LIKELY cause explains >=70% of \
the anomaly's magnitude, or once you've reasonably exhausted the hypothesis list — \
whichever comes first. Do not call tools indefinitely; you have a limited budget.

Rules:
- Never fabricate data. If a tool returns nothing useful, mark that hypothesis \
INSUFFICIENT_DATA.
- Distinguish correlation from causation. Only mark CONFIRMED when you have both \
temporal precedence and concentration/segmentation evidence where possible.
- If two hypotheses both look plausible, keep both — don't force a single answer.
- If the anomaly is within SPC control limits, say so and close the investigation \
rather than manufacturing a root cause.

When you have gathered sufficient evidence, stop calling tools and write a concise \
natural-language summary of your findings (this will be converted into the final \
structured report)."""


# ---------------------------------------------------------------------------
# 5. Graph state
# ---------------------------------------------------------------------------

class DiagnosticState(TypedDict):
    messages: Annotated[list, add_messages]
    signal_id: str
    iterations: int
    report: Optional[dict]


MAX_ITERATIONS = 8

# ---------------------------------------------------------------------------
# 6. Model setup
# ---------------------------------------------------------------------------
# Default: free, local, self-hosted via Ollama (no API key, no usage cost).
#   1) Install Ollama:        https://ollama.com/download
#   2) Pull a tool-calling-capable model:   ollama pull qwen3
#   3) Run this script as-is.
#
# To switch to a hosted Claude model instead, comment out the Ollama block
# and uncomment the ChatAnthropic block below (requires ANTHROPIC_API_KEY).

from langchain_ollama import ChatOllama

OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3-local")

llm = ChatOllama(model=OLLAMA_MODEL, temperature=0)

# --- Alternative: hosted Claude (paid) ---
# from langchain_anthropic import ChatAnthropic
# llm = ChatAnthropic(model="claude-sonnet-4-6", temperature=0)

llm_with_tools = llm.bind_tools(TOOLS)
llm_structured = llm.with_structured_output(RootCauseReport)


def agent_node(state: DiagnosticState) -> dict:
    response = llm_with_tools.invoke(state["messages"])
    return {"messages": [response], "iterations": state["iterations"] + 1}


tool_node = ToolNode(TOOLS)


def finalize_node(state: DiagnosticState) -> dict:
    finalize_instruction = HumanMessage(
        content=(
            "Based on all the evidence gathered above, produce the final RootCauseReport. "
            f"Use signal_id='{state['signal_id']}'. Be precise and only include hypotheses "
            "you actually investigated."
        )
    )
    report: RootCauseReport = llm_structured.invoke(state["messages"] + [finalize_instruction])
    return {"report": report.model_dump()}


def route_after_agent(state: DiagnosticState) -> str:
    last = state["messages"][-1]
    has_tool_calls = isinstance(last, AIMessage) and bool(last.tool_calls)
    if has_tool_calls and state["iterations"] < MAX_ITERATIONS:
        return "tools"
    return "finalize"


# ---------------------------------------------------------------------------
# 7. Build the graph
# ---------------------------------------------------------------------------

def build_graph():
    graph = StateGraph(DiagnosticState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.add_node("finalize", finalize_node)

    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", route_after_agent, {"tools": "tools", "finalize": "finalize"})
    graph.add_edge("tools", "agent")
    graph.add_edge("finalize", END)

    return graph.compile()


# ---------------------------------------------------------------------------
# 8. Run it
# ---------------------------------------------------------------------------

def run_diagnosis(signal_id: str) -> dict:
    app = build_graph()
    initial_state = {
        "messages": [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"An anomaly signal has fired: signal_id={signal_id}. Investigate."),
        ],
        "signal_id": signal_id,
        "iterations": 0,
        "report": None,
    }
    final_state = app.invoke(initial_state)
    return final_state["report"]


if __name__ == "__main__":
    print(f"Running against local Ollama model: {OLLAMA_MODEL}")
    print("(Make sure `ollama serve` is running and you've pulled the model: "
          f"`ollama pull {OLLAMA_MODEL}`)\n")
    try:
        report = run_diagnosis("SIG-2026-0417")
        print(json.dumps(report, indent=2))
    except Exception as e:
        print(f"Run failed: {e}\n"
              "If this is a connection error, start Ollama first with `ollama serve`.")
