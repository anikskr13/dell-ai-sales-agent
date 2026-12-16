import re
from time import perf_counter

from langgraph.graph import END, START, StateGraph
from sqlalchemy import select

from ..database import now
from ..models import InteractionLog, Message
from ..schemas import ChatReply
from ..services.sales import CLOSED
from . import llm, prompts, tools
from .state import Analysis, SalesState

STOP = re.compile(
    r"\b(unsubscribe|opt[ -]?out|no (more|further) (messages|communication|contact|emails|follow.ups)|stop (contacting|emailing|messaging|sending|all|follow.ups)|do not contact|don't contact)\b",
    re.I,
)


def apply_requirements(lead, analysis):
    if lead.stage == "NEW":
        lead.stage = "ENGAGED"
    if lead.stage in CLOSED or analysis.contradictory:
        return
    if analysis.budget:
        lead.budget = analysis.budget
    if analysis.usage:
        lead.usage = analysis.usage
    changes = analysis.requirements.model_dump(exclude_none=True)
    lead.requirements = {
        **lead.requirements,
        **{key: value for key, value in changes.items() if value},
    }
    if lead.budget and lead.usage:
        if lead.stage == "ENGAGED":
            lead.stage = "QUALIFIED"
        lead.qualification_reason = (
            analysis.qualification_reason or "Use and budget supplied"
        )


def compose(state, lead):
    if state.get("error"):
        return "I couldn't process that message. Your request was saved. Please retry."
    analysis = state["analysis"]
    result = state.get("tool_result", {})
    if result.get("final"):
        return result["final"]
    if lead.stage in CLOSED:
        return "This enquiry is closed. Start a new one to explore another laptop."
    if analysis.contradictory:
        return "Those requirements conflict. Which budget or constraint should I use?"
    parts = []
    if analysis.intent == "discount":
        parts.append(
            "I can't change the listed price or offer a discount. We can look at a lower-priced model or arrange a consultation."
        )
    elif analysis.intent == "order":
        parts.append(
            "Choose a product card and confirm its displayed demo price to place a simulated order."
        )
    elif analysis.intent == "consultation":
        parts.append(
            "Choose a future date and time and confirm the simulated consultation."
        )
    elif not re.search(
        r"\d|₹|https?://|discount|booked|scheduled|confirmed|stock|order placed|remind|follow.up|reach out|contact you|send you|reservation|payment",
        analysis.guidance,
        re.I,
    ):
        parts.append(analysis.guidance)
    if analysis.intent == "compare":
        if state.get("sources"):
            parts.append(state["sources"][0]["text"])
        else:
            parts.append(
                "I can compare the Dell cards below. I don't have verified figures for that competitor."
            )
    if "retrieved_products" in state:
        if not state["retrieved_products"]:
            if analysis.intent in ("shop", "clarify"):
                parts = []
            parts.append(
                "No available demo laptop matches those constraints. Could you adjust the budget or requirements?"
            )
        for card in state["retrieved_products"]:
            spec = card["specs"]
            reason = {
                "gaming": "dedicated " + spec.get("gpu", "graphics"),
                "portable": "a smaller screen for travel",
                "everyday": "a larger workspace for multitasking",
            }[card["category"]]
            parts.append(
                f"{card['name']} — {spec['screen_inches']}″, {spec['ram_gb']} GB RAM and {reason}. Demo ₹{float(card['price_inr']):,.2f}."
            )
    elif (
        analysis.intent in ("shop", "clarify")
        and (not lead.budget or not lead.usage)
        and not any(
            "?" in part
            and ("budget" in part.lower() if not lead.budget else "use" in part.lower())
            for part in parts
        )
    ):
        parts = [part for part in parts if "?" not in part]
        parts.append(
            "What is your maximum budget in INR?"
            if not lead.budget
            else "What will you use it for?"
        )
    if analysis.intent == "undecided" and not parts:
        if lead.usage == "gaming":
            parts.append(
                "Before deciding, check the graphics requirements of the games you play against each laptop's GPU."
            )
        elif lead.usage in ("student", "coding", "business"):
            parts.append(
                "For daily work, weigh a larger screen for multitasking against a smaller laptop for travel."
            )
        else:
            parts.append(
                "Start with the task you do most often and a spending limit. Which matters more to you, portability or screen space?"
            )
    if result.get("note"):
        parts.append(result["note"])
    return (
        "\n\n".join(filter(None, parts))
        or "What would you like to know about choosing a laptop?"
    )


def run(db, profile, lead, conversation, body, simulate_failure=False):
    started = perf_counter()
    usage = llm.meter()

    def load(state):
        recent = (
            select(Message)
            .where(
                Message.conversation_id == conversation.id,
                Message.request_id != body.request_id,
            )
            .order_by(Message.id.desc())
            .limit(10)
        )
        messages = [{"role": m.role, "text": m.content} for m in db.scalars(recent)]
        return {
            "messages": messages[::-1],
            "requirements": {
                "usage": lead.usage,
                "budget": lead.budget,
                **lead.requirements,
            },
        }

    def analyze(state):
        if STOP.search(body.message) or body.message.strip().lower() == "stop":
            analysis = Analysis(
                intent="opt_out",
                guidance="",
                summary=conversation.summary,
                proposed_action="opt_out",
            )
        elif (
            not body.confirmation
            and re.search(
                r"\bclose (this|my|the) (enquiry|inquiry|lead)\b", body.message, re.I
            )
            and not re.search(r"\b(don't|not|never) close", body.message, re.I)
        ):
            analysis = Analysis(
                intent="lost",
                proposed_stage="LOST",
                guidance="",
                summary=body.message[:600],
                objections=["price"] if "price" in body.message.lower() else [],
            )
        elif body.confirmation:
            action = (
                "create_order" if body.confirmation == "order" else "book_consultation"
            )
            analysis = Analysis(
                intent=body.confirmation,
                guidance="",
                summary=conversation.summary,
                proposed_action=action,
            )
        elif simulate_failure:
            return {"error": "demo_timeout", "intent": "failure"}
        else:
            data = {
                "summary": conversation.summary,
                "recent": state["messages"],
                "known": state["requirements"],
                "consent": profile.consent,
                "preferred_channel": profile.preferred_channel,
                "latest": body.message,
            }
            try:
                analysis = llm.complete(prompts.SALES, data, Analysis, usage)
            except llm.ProviderFailure as exc:
                return {"error": str(exc), "intent": "failure"}
        if (
            not body.confirmation
            and analysis.intent != "human"
            and not STOP.search(body.message)
            and not re.search(
                r"\b(contact|emails?|messages?|remind|follow.up|outreach|unsubscribe)\b",
                body.message,
                re.I,
            )
            and re.search(
                r"\b(discounts?|free (laptop|computer)|laptop for free|price cut)\b",
                body.message,
                re.I,
            )
        ):
            analysis.intent = "discount"
            analysis.proposed_action = "none"
            analysis.followup = None
            if not analysis.objections:
                analysis.objections = ["price"]
        if analysis.contradictory and analysis.intent in ("shop", "clarify"):
            analysis.intent = "clarify"
        elif (
            analysis.intent == "clarify"
            and not analysis.contradictory
            and (analysis.budget or analysis.usage)
        ):
            analysis.intent = "shop"
        if analysis.proposed_action == "opt_out" and analysis.intent != "opt_out":
            analysis.proposed_action = "none"
        apply_requirements(lead, analysis)
        return {
            "analysis": analysis,
            "intent": analysis.intent,
            "proposed_action": analysis.proposed_action,
        }

    def branch(state):
        if state.get("error"):
            return "reply"
        a = state["analysis"]
        if a.intent in ("opt_out", "human") or a.proposed_action in (
            "opt_out",
            "escalate_to_human",
        ):
            return "execute"
        if body.confirmation or lead.stage in CLOSED or a.contradictory:
            return "decide"
        if (
            a.intent == "compare"
            or a.sku
            or (
                lead.usage
                and lead.budget
                and a.intent in ("shop", "undecided", "discount", "order", "clarify")
            )
        ):
            return "retrieve"
        return "decide"

    def retrieve(state):
        return tools.retrieve(db, lead, state["analysis"], body.message)

    def decide(state):
        if state.get("retrieved_products") and lead.qualification_reason:
            lead.stage = "RECOMMENDED"
        return {"proposed_action": state["analysis"].proposed_action}

    def execute(state):
        return tools.execute(db, profile, lead, body, state)

    def reply(state):
        return {"reply": compose(state, lead)}

    def persist(state):
        error = state.get("error")
        a = state.get("analysis")
        if a:
            conversation.summary = a.summary
        lead.updated_at = now()
        answer = ChatReply(
            reply=state["reply"],
            products=state.get("retrieved_products", []),
            sources=state.get("sources", []),
            actions=state.get("actions", []),
            lead_stage=lead.stage,
            conversation_id=conversation.id,
            retryable=bool(error),
            intent=state["intent"],
        )
        db.add(
            InteractionLog(
                lead_id=lead.id,
                request_id=body.request_id,
                intent=answer.intent,
                objections=a.objections if a else [],
                disposition=lead.stage,
                products=[p.sku for p in answer.products],
                actions=answer.actions,
                **usage,
                latency_ms=round((perf_counter() - started) * 1000),
                estimated_cost=llm.cost(usage),
                error=error,
            )
        )
        return {"response": answer.model_dump(mode="json")}

    graph = StateGraph(SalesState)
    for node in [load, analyze, retrieve, decide, execute, reply, persist]:
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "load")
    graph.add_edge("load", "analyze")
    graph.add_conditional_edges("analyze", branch)
    graph.add_edge("retrieve", "decide")
    graph.add_edge("decide", "execute")
    graph.add_edge("execute", "reply")
    graph.add_edge("reply", "persist")
    graph.add_edge("persist", END)
    return graph.compile().invoke(
        {"customer_id": profile.id, "lead_id": lead.id, "actions": []}
    )["response"]
