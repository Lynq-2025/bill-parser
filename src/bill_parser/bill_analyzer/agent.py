from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI

from bill_parser.ocr_core.extractor import extract_text_from_image


def get_ocr_text(image_path: str) -> str:
    # TODO: make this good for langchain to be used as tool
    """Extract the text from a bill/receipt using OCR."""
    return extract_text_from_image(image_path)


def build_bill_agent():
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")

    return create_agent(
        model=llm,
        tools=[get_ocr_text],
        system_prompt="You are a helpful assistant that extracts and analyzes bills from uploaded files.",
    )
