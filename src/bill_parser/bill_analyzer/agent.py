from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage


def build_bill_agent():
    """Build a simple Gemini chat model for bill processing."""
    
    import os
    
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY environment variable not set!")
    print(f"Using API key")
    
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0,
        convert_system_message_to_human=True
    )
    
    return llm


def process_bill_with_llm(ocr_text: str) -> str:    
    llm = build_bill_agent()
    
    messages = [
        SystemMessage(content="""You are a helpful assistant that analyzes bills and receipts.
Your job is to extract structured information from OCR text.

Extract the following information:
- merchant/store name
- date of purchase
- total amount
- individual line items (if available)

Format your response as clean JSON with these fields:
{
  "merchant": "...",
  "date": "...",
  "total": "...",
  "items": [{"name": "...", "unit_price": "...", "quantity": "...", "total_price": "..."}]
}"""),
        HumanMessage(content=f"""Analyze this OCR text from a bill and extract structured information.

OCR TEXT:
{ocr_text}
""")
    ]
    
    response = llm.invoke(messages)
    return response.content