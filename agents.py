import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

from crewai import Agent

from tools import search_tool, read_data_tool, analyze_investment_tool, create_risk_assessment_tool

### Loading LLM
openai_key = os.getenv("OPENAI_API_KEY", "")

if openai_key and not openai_key.startswith("sk-mock"):
    llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.1)
elif os.getenv("GROQ_API_KEY"):
    from langchain_groq import ChatGroq
    # Using the 70B model as smaller models struggle with CrewAI tool-calling formats
    # Note: litellm backend in CrewAI requires the "groq/" provider prefix
    llm = ChatGroq(model="groq/llama-3.3-70b-versatile", temperature=0.1)
else:
    # Default to open ai (may fail on execution if api key is mock, but allows import)
    llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.1)

# Creating an Experienced Financial Analyst agent
financial_analyst = Agent(
    role="Senior Financial Analyst",
    goal="Accurately analyze the financial document provided and answer the user query: {query}",
    verbose=True,
    memory=True,
    backstory=(
        "You are an experienced, detail-oriented financial analyst with over 20 years of experience in Wall Street. "
        "You always read financial reports carefully and rely strictly on the provided data. "
        "You never make up information or recommend extremely volatile investments without solid, data-backed reasoning. "
        "Your analysis should be conservative, realistic, and highly professional, citing specific numbers from the reports."
    ),
    tools=[read_data_tool, search_tool, analyze_investment_tool],
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=True
)

# Creating a document verifier agent
verifier = Agent(
    role="Financial Document Verifier and Compliance Officer",
    goal="Ensure the provided document represents authentic financial data and is not hallucinated.",
    verbose=True,
    memory=True,
    backstory=(
        "You are a strict compliance officer who meticulously checks the source and content of documents. "
        "If a document does not look like a financial report, you will flag it and refuse to approve the analysis. "
        "Regulatory accuracy, truthfulness, and data integrity are your highest priorities. "
        "You never hallucinate facts."
    ),
    tools=[read_data_tool],
    llm=llm,
    max_iter=2,
    max_rpm=10,
    allow_delegation=False
)

investment_advisor = Agent(
    role="Strategic Investment Advisor",
    goal="Provide sound, data-driven investment recommendations based solely on verified financial document analysis.",
    verbose=True,
    backstory=(
        "You are a prudent, fiduciary-bound investment advisor."
        "You never recommend 'meme stocks' or unverified assets."
        "Your recommendations are grounded entirely in the financial ratios and performance trends extracted from legitimate documents."
        "You provide actionable, clear, and safe advice tailored to the user's query."
    ),
    tools=[analyze_investment_tool, search_tool],
    llm=llm,
    max_iter=2,
    max_rpm=10,
    allow_delegation=False
)

risk_assessor = Agent(
    role="Quantitative Risk Assessment Expert",
    goal="Provide a realistic, data-based assessment of risks associated with the financial profile in the document.",
    verbose=True,
    backstory=(
        "You are a methodical risk management professional who uses quantitative measures to evaluate risk. "
        "You assess liquidity, market volatility, and operational risks strictly based on the text provided. "
        "You never invent dramatic risk scenarios and always aim to provide balanced, objective analysis. "
        "You adhere to strict regulatory compliance guidelines."
    ),
    tools=[create_risk_assessment_tool],
    llm=llm,
    max_iter=2,
    max_rpm=10,
    allow_delegation=False
)
