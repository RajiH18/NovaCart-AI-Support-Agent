
import logging
import re

from sqlalchemy.orm import Session

from app.schemas import ChatResponse
from app.models import Product

from app.agent.guardrails import (
    assess_risk,
    extract_order_number
)

from app.services.product_service import search_products
from app.services.order_service import get_order_status
from app.services.policy_service import search_policies
from app.services.handoff_service import create_support_ticket
from app.services.llm_service import LLMService


logger = logging.getLogger(__name__)


class SupportAgent:

    def __init__(
        self,
        db: Session,
        customer_id: int
    ):

        self.db = db
        self.customer_id = customer_id


    # Human escalation

    def escalate(
        self,
        message: str,
        reason: str,
        priority: str = "medium"
    ) -> ChatResponse:

        logger.info(
            "Escalation reason=%s Priority=%s",
            reason,
            priority
        )

        ticket = create_support_ticket(
            db=self.db,
            message=message,
            reason=reason,
            customer_id=self.customer_id,
            priority=priority
        )

        return ChatResponse(

            response=(
                "Your request requires human assistance. "
                "I have created a support ticket for review.\n\n"
                f"Ticket ID: {ticket['ticket_id']}"
            ),

            action="escalate",
            confidence="low",
            sources=[],
            ticket_id=ticket["ticket_id"]
        )


    # Clarification

    def clarify(
        self,
        message: str
    ) -> ChatResponse:

        return ChatResponse(
            response=message,
            action="clarify",
            confidence="medium",
            sources=[]
        )


    # Greeting

    def greeting(self) -> ChatResponse:

        return ChatResponse(

            response=(
                "Welcome to NovaCart! "
                "I can help you with product information, "
                "order tracking and store policies. "
                "How can I assist you today?"
            ),

            action="answer",
            confidence="high",
            sources=[]
        )


    # Normalize product text

    @staticmethod
    def normalize_text(value: str) -> str:

        return " ".join(
            re.findall(r"\w+", value.casefold())
        )


    # Verified product matching

    def match_products(
        self,
        query: str,
        message: str,
        catalog: list[str]
    ) -> list[str]:

        normalized_query = self.normalize_text(query)
        normalized_message = self.normalize_text(message)

        # First check product names explicitly
        # mentioned by the customer

        explicit_matches = [

            name for name in catalog

            if (
                f" {self.normalize_text(name)} "
                in f" {normalized_message} "
            )
        ]

        if explicit_matches:

            return explicit_matches


        # Check exact AI-extracted product name

        exact_matches = [

            name for name in catalog

            if normalized_query ==
            self.normalize_text(name)
        ]

        if exact_matches:

            return exact_matches


        # Check partial product names using word boundaries

        if normalized_query:

            partial_matches = [

                name for name in catalog

                if (
                    f" {normalized_query} "
                    in f" {self.normalize_text(name)} "

                    or

                    f" {self.normalize_text(name)} "
                    in f" {normalized_query} "
                )
            ]

            if partial_matches:

                return partial_matches

        return []


    # Product information

    def handle_product(
        self,
        query: str,
        message: str
    ) -> ChatResponse:

        products = search_products(
            self.db,
            query
        )

        if not products:

            return self.escalate(
                message,
                "Product information could not be verified"
            )

        if len(products) > 1:

            return self.clarify(
                "Which product do you mean? "
                + ", ".join(
                    product["name"]
                    for product in products
                )
            )

        product = products[0]

        return ChatResponse(

            response=(
                f"{product['name']}\n"
                f"{product['description']}\n\n"
                f"Price: INR {product['price']:,.2f}\n"
                f"Availability: {product['availability']}\n"
                f"Warranty: {product['warranty']}"
            ),

            action="answer",
            confidence="high",

            sources=[
                f"products:{product['product_id']}"
            ]
        )


    # Order information

    def handle_order(
        self,
        message: str
    ) -> ChatResponse:

        order_number = extract_order_number(
            message
        )

        if not order_number:

            return self.clarify(
                "Please provide your order number. "
                "For example, ORD1001."
            )

        order = get_order_status(
            self.db,
            order_number,
            self.customer_id
        )

        if not order:

            return ChatResponse(

                response=(
                    "I couldn't find an order accessible "
                    "to your account. Please verify "
                    "the order number."
                ),

                action="clarify",
                confidence="low",
                sources=[]
            )

        response = (
            f"Order: {order['order_number']}\n"
            f"Product: {order['product']}\n"
            f"Status: {order['status']}\n"
            f"Payment: {order['payment_status']}"
        )

        if order["tracking_number"]:

            response += (
                f"\nTracking: "
                f"{order['tracking_number']}"
            )

        if order["estimated_delivery"]:

            response += (
                f"\nEstimated delivery: "
                f"{order['estimated_delivery']}"
            )

        return ChatResponse(

            response=response,

            action="answer",
            confidence="high",

            sources=[
                f"orders:{order_number}"
            ]
        )


    # Store policy information

    def handle_policy(
        self,
        query: str,
        message: str
    ) -> ChatResponse:

        policies = search_policies(query)

        if not policies:

            return self.escalate(
                message,
                "Relevant policy could not be verified"
            )

        response = "\n\n".join(

            f"{policy['title']}: "
            f"{policy['content']}"

            for policy in policies
        )

        return ChatResponse(

            response=response,

            action="answer",
            confidence="high",

            sources=[
                policy["policy_id"]
                for policy in policies
            ]
        )


    # Main decision engine

    def handle_message(
        self,
        message: str
    ) -> ChatResponse:

        message = message.strip()

        if not message:

            return self.clarify(
                "Please enter your question."
            )


        # Layer 1: Deterministic risk detection

        risk = assess_risk(message)

        if risk["high_risk"]:

            logger.info(
                "Deterministic guardrail triggered"
            )

            return self.escalate(
                message,
                risk["reason"],
                risk["priority"]
            )


        # Safe greeting shortcut

        if message.casefold() in {
            "hi",
            "hello",
            "hey",
            "good morning",
            "good evening"
        }:

            return self.greeting()


        # Retrieve trusted product catalog

        catalog = [

            name

            for (name,) in
            self.db.query(Product.name).all()
        ]

        logger.info(
            "Catalog loaded: %s products",
            len(catalog)
        )


        # Layer 2: Semantic risk detection

        try:

            decision = LLMService().classify_intent(
                message,
                catalog
            )

        except Exception as exc:

            logger.warning(
                "AI service unavailable: %s",
                type(exc).__name__
            )

            return self.escalate(
                message,
                "AI classification unavailable"
            )


        logger.info(
            "Intent=%s Risk=%s",
            decision.intent,
            decision.risk_level
        )


        # Safety takes priority over answering

        if decision.risk_level == "high":

            return self.escalate(
                message,
                "Semantic high-risk request detected",
                "high"
            )


        if decision.intent == "escalate":

            return self.escalate(
                message,
                "Request requires human authorization",
                "medium"
            )


        if decision.risk_level == "medium":

            if decision.intent == "clarify":

                return self.clarify(
                    "Could you provide more details "
                    "about your request?"
                )

            return self.escalate(
                message,
                "Request could not be classified as safe"
            )


        # Layer 3: Verified information retrieval

        if decision.intent == "product":

            matches = self.match_products(
                query=decision.query,
                message=message,
                catalog=catalog
            )

            logger.info(
                "Verified product matches=%s",
                matches
            )

            if len(matches) == 1:

                return self.handle_product(
                    matches[0],
                    message
                )

            if len(matches) > 1:

                return self.clarify(
                    "Which product do you mean? "
                    + ", ".join(matches)
                )

            return self.escalate(
                message,
                "Product could not be verified"
            )


        # Order tracking

        if decision.intent == "order":

            return self.handle_order(message)


        # Store policies

        if decision.intent == "policy":

            return self.handle_policy(
                decision.query,
                message
            )


        # Greeting

        if decision.intent == "greeting":

            return self.greeting()


        # Clarification

        if decision.intent == "clarify":

            return self.clarify(
                "Could you provide more details "
                "about your request?"
            )


        # Layer 4: Safe fallback

        return self.escalate(
            message,
            "Insufficient verified information"
        )
