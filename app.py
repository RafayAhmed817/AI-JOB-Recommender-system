import streamlit as st
from src.helper import extract_text_from_pdf,ask_gemini

st.set_page_config(page_title="Job Recommneder",layout="wide")
st.title("AI Job Recommender")
st.markdown("Upload Your resume and get job recommendations based on your skills and experience")

uploaded_file=st.file_uploader("upload your Resume (PDF)",type=["pdf"])
if uploaded_file:
    with st.spinner("Extracting text from resume..."):
        resume_text=extract_text_from_pdf(uploaded_file)


    with st.spinner("Summarizing your resume"):
        summary=ask_gemini(f"Summarize this resume highlioghting the skills,education and experience:\n\n{resume_text}",max_tokens=500)

        
    with st.spinner("Finding skill gaps"):
        summary=ask_gemini(f"Analyze the resume and highlight missing skills,certifications and experiences{resume_text}")

    with st.spinner("Creating the future roadmap"):
        summary=ask_gemini(f"Based on this resume suggest a future road mapto improve this person's career prospects(skilss to learn ndustry exposure)\n\n {resume_text}")

    st.markdown("---")
    st.header("Resume Summary")
    st.markdown(f"<div style='background-color: #0000; padding: 10px;'>{summary}</div>")

         
         