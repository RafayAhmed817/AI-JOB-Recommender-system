import os 
from dotenv import load_dotenv
load_dotenv()


from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage
from langchain_core.output_parsers import StrOutputParser
import fitz

def extract_text_from_pdf(uploaded_file):
    """
    Extracts text from pdf file.
    Args: 
        pdf_path(str):The path to the PDF File
     
        Returns:
            str:The Extracted text.
    """ 
    doc=fitz.open(stream=uploaded_file.read(),filetype="pdf")
    text=""

    for page in doc: 
        text+=page.get_text()
    return text


def ask_gemini(prompt, max_tokens=500, temperature=0.7):
    """
    Sends a prompt to gemini api and returns the response
    Args:
       prompt(str):The prompt to send the gemini api
       model(str): The model to use for the request
       temperature(float):The temperature for the response
    Returns 
       str:The response from the gemini api
    """
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",      
        google_api_key=os.getenv("GEMINI_API_KEY"),
        temperature=temperature,
        max_output_tokens=max_tokens,
    )
    chain = llm | StrOutputParser()
    return chain.invoke(prompt)

