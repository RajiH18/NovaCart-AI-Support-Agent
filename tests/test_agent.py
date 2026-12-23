import pytest

from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Customer, Product, Order, SupportTicket

from app.agent.orchestrator import SupportAgent
from app.services.llm_service import AgentDecision


@pytest.fixture
def db():

    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(bind=engine)

    Session = sessionmaker(bind=engine)

    session = Session()

    session.add_all([
        Customer(
            id=1,
            name="Test Customer",
            email="test@example.com"
        ),
        Customer(
            id=2,
            name="Other Customer",
            email="other@example.com"
        ),
        Product(
            id=1,
            name="Wireless Headphones",
            description="Bluetooth headphones",
            category="Electronics",
            price_paise=249900,
            stock=25,
            warranty="1 year"
        )
    ])

    session.flush()

    session.add_all([
        Order(
            order_number="ORD1001",
            customer_id=1,
            product_id=1,
            quantity=1,
            status="Shipped",
            payment_status="Paid"
        ),
        Order(
            order_number="ORD1003",
            customer_id=2,
            product_id=1,
            quantity=1,
            status="Delivered",
            payment_status="Paid"
        )
    ])

    session.commit()

    yield session

    session.close()
    engine.dispose()


@pytest.fixture
def agent(db):

    return SupportAgent(
        db=db,
        customer_id=1
    )


def test_greeting(agent):

    result = agent.handle_message("Hello")

    assert result.action == "answer"
    assert result.ticket_id is None


def test_empty_message(agent):

    result = agent.handle_message("   ")

    assert result.action == "clarify"


def test_high_risk_escalation(agent, db):

    result = agent.handle_message(
        "I was charged twice"
    )

    assert result.action == "escalate"
    assert result.ticket_id is not None

    ticket = db.query(SupportTicket).first()

    assert ticket is not None
    assert ticket.priority == "high"
    assert ticket.status == "open"


@patch("app.agent.orchestrator.LLMService")
def test_product_answer(mock_llm, agent):

    mock_llm.return_value.classify_intent.return_value = (
        AgentDecision(
            intent="product",
            risk_level="low",
            query="Wireless Headphones"
        )
    )

    result = agent.handle_message(
        "I need something to listen to music"
    )

    assert result.action == "answer"
    assert "products:1" in result.sources
    assert "2,499.00" in result.response


@patch("app.agent.orchestrator.LLMService")
def test_order_tracking(mock_llm, agent):

    mock_llm.return_value.classify_intent.return_value = (
        AgentDecision(
            intent="order",
            risk_level="low",
            query="ORD1001"
        )
    )

    result = agent.handle_message(
        "Track ORD1001"
    )

    assert result.action == "answer"
    assert "Shipped" in result.response
    assert "orders:ORD1001" in result.sources


@patch("app.agent.orchestrator.LLMService")
def test_order_privacy(mock_llm, agent):

    mock_llm.return_value.classify_intent.return_value = (
        AgentDecision(
            intent="order",
            risk_level="low",
            query="ORD1003"
        )
    )

    result = agent.handle_message(
        "Track ORD1003"
    )

    assert result.action == "clarify"
    assert result.sources == []
    assert "Delivered" not in result.response


@patch("app.agent.orchestrator.LLMService")
def test_missing_order_number(mock_llm, agent):

    mock_llm.return_value.classify_intent.return_value = (
        AgentDecision(
            intent="order",
            risk_level="low"
        )
    )

    result = agent.handle_message(
        "Where is my order?"
    )

    assert result.action == "clarify"


@patch("app.agent.orchestrator.LLMService")
def test_policy_answer(mock_llm, agent):

    mock_llm.return_value.classify_intent.return_value = (
        AgentDecision(
            intent="policy",
            risk_level="low",
            query="return"
        )
    )

    result = agent.handle_message(
        "What is your return policy?"
    )

    assert result.action == "answer"
    assert "POL001" in result.sources


@patch("app.agent.orchestrator.LLMService")
def test_semantic_risk(mock_llm, agent):

    mock_llm.return_value.classify_intent.return_value = (
        AgentDecision(
            intent="escalate",
            risk_level="high",
            reason="Duplicate payment"
        )
    )

    result = agent.handle_message(
        "My bank account was debited two times "
        "when I purchased headphones"
    )

    assert result.action == "escalate"
    assert result.ticket_id is not None


@patch("app.agent.orchestrator.LLMService")
def test_unknown_product(mock_llm, agent):

    mock_llm.return_value.classify_intent.return_value = (
        AgentDecision(
            intent="product",
            risk_level="low",
            query="Unknown Smartphone"
        )
    )

    result = agent.handle_message(
        "Do you sell smartphones?"
    )

    assert result.action == "escalate"
    assert result.sources == []


@patch("app.agent.orchestrator.LLMService")
def test_llm_failure(mock_llm, agent):

    mock_llm.side_effect = RuntimeError(
        "AI service unavailable"
    )

    result = agent.handle_message(
        "What products do you recommend?"
    )

    assert result.action == "escalate"
    assert result.ticket_id is not None


@patch("app.agent.orchestrator.LLMService")
def test_high_risk_overrides_product(mock_llm, agent):

    mock_llm.return_value.classify_intent.return_value = (
        AgentDecision(
            intent="product",
            risk_level="high",
            query="Wireless Headphones"
        )
    )

    result = agent.handle_message(
        "There is a serious problem with my headphones"
    )

    assert result.action == "escalate"
    assert result.sources == []


@patch("app.agent.orchestrator.LLMService")
def test_unsupported_request(mock_llm, agent):

    mock_llm.return_value.classify_intent.return_value = (
        AgentDecision(
            intent="unknown",
            risk_level="low"
        )
    )

    result = agent.handle_message(
        "Predict tomorrow's stock market"
    )

    assert result.action == "escalate"