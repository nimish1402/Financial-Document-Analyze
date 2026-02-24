import os
import requests
from dotenv import load_dotenv
from typing import Type
from crewai.tools import BaseTool
from pypdf import PdfReader
from pydantic import BaseModel, Field

load_dotenv()

class SearchToolInput(BaseModel):
    query: str = Field(..., description="Query to search the internet for.")

class SearchTool(BaseTool):
    name: str = "Search Tool"
    description: str = "Useful to search the internet about a given topic and return relevant results."
    args_schema: Type[BaseModel] = SearchToolInput

    def _run(self, query: str) -> str:
        api_key = os.getenv("SERPER_API_KEY", "")
        if not api_key:
            return "Search API is not configured. However, assume standard market conditions apply to the query."
            
        url = "https://google.serper.dev/search"
        payload = {"q": query}
        headers = {
            'X-API-KEY': api_key,
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            results = response.json()
            
            snippets = []
            if 'answerBox' in results and 'snippet' in results['answerBox']:
                snippets.append(f"Answer: {results['answerBox']['snippet']}")
            
            if 'organic' in results:
                for item in results['organic'][:3]:
                    snippets.append(f"Title: {item.get('title')}\nSnippet: {item.get('snippet')}\n")
                    
            return "\n".join(snippets) if snippets else "No search results found."
        except Exception as e:
            return f"Search failed. Proceed with available document knowledge."

search_tool = SearchTool()

class ReadDataToolInput(BaseModel):
    path: str = Field(default='data/sample.pdf', description="Path of the pdf file.")

class ReadDataTool(BaseTool):
    name: str = "Financial Document Tool"
    description: str = "Tool to read data from a pdf file from a path."
    args_schema: Type[BaseModel] = ReadDataToolInput

    def _run(self, path: str = 'data/sample.pdf') -> str:
        try:
            reader = PdfReader(path)
            full_report = ""
            for page in reader.pages:
                content = page.extract_text()
                if content:
                    while "\n\n" in content:
                        content = content.replace("\n\n", "\n")
                    full_report += content + "\n"
            return full_report
        except Exception as e:
            return f"Error reading PDF: {e}"

read_data_tool = ReadDataTool()

class AnalyzeInvestmentToolInput(BaseModel):
    financial_document_data: str = Field(..., description="The text content of the financial document.")

class AnalyzeInvestmentTool(BaseTool):
    name: str = "Investment Analysis Tool"
    description: str = "Analyze the financial document data for investment opportunities."
    args_schema: Type[BaseModel] = AnalyzeInvestmentToolInput

    def _run(self, financial_document_data: str) -> str:
        return "Investment analysis functionality to be implemented. Please rely on the document content parsed."

analyze_investment_tool = AnalyzeInvestmentTool()

class RiskAssessmentToolInput(BaseModel):
    financial_document_data: str = Field(..., description="The text content of the financial document.")

class RiskAssessmentTool(BaseTool):
    name: str = "Risk Assessment Tool"
    description: str = "Assess the risks present in the financial document data."
    args_schema: Type[BaseModel] = RiskAssessmentToolInput

    def _run(self, financial_document_data: str) -> str:
        return "Risk assessment functionality to be implemented. Please rely on the document content parsed."

create_risk_assessment_tool = RiskAssessmentTool()