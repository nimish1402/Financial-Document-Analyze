from crewai import Task

from agents import financial_analyst, verifier, investment_advisor, risk_assessor
from tools import search_tool, read_data_tool, analyze_investment_tool, create_risk_assessment_tool

verification = Task(
    description=(
        "Carefully read the document located at {file_path}. "
        "Verify whether it is a legitimate financial document. "
        "If not, state clearly that the document is invalid. "
        "Do not hallucinate any information."
    ),
    expected_output=(
        "A clear, professional statement confirming whether the document at {file_path} is valid financial data, "
        "with a short summary of its apparent contents."
    ),
    agent=verifier,
    tools=[read_data_tool],
    async_execution=False
)

analyze_financial_document = Task(
    description=(
        "Read the financial document located at {file_path}. "
        "Extract key financial metrics, revenues, expenses, and any other relevant performance markers. "
        "Address the user's query: {query}. "
        "Strictly base your answer on the document and do not hallucinate."
    ),
    expected_output=(
        "A detailed, professional financial summary containing exact numbers and metrics from the document, "
        "directly addressing the user's specific query."
    ),
    agent=financial_analyst,
    tools=[read_data_tool, search_tool],
    async_execution=False,
)

investment_analysis = Task(
    description=(
        "Using the financial data extracted from {file_path}, provide safe, sound investment advice. "
        "Address the user's specific query: {query}. "
        "Do not recommend overly risky products or unverified assets."
    ),
    expected_output=(
        "A professional list of actionable investment recommendations based strictly on data from the document. "
        "Include rationale grounded in recognized financial principles."
    ),
    agent=investment_advisor,
    tools=[analyze_investment_tool, search_tool],
    async_execution=False,
)

risk_assessment = Task(
    description=(
        "Using the analysis of the document located at {file_path}, evaluate the risk profile. "
        "Identify specific risks such as liquidity constraints or market exposure based on the text. "
        "Provide an objective, non-dramatic assessment."
    ),
    expected_output=(
        "A formal risk assessment report highlighting realistic risk factors and mitigation strategies, "
        "supported by the numbers in the financial document."
    ),
    agent=risk_assessor,
    tools=[create_risk_assessment_tool],
    async_execution=False,
)