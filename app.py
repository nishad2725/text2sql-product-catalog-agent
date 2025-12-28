from dotenv import load_dotenv
import os
import requests

load_dotenv()
import streamlit as st
import sqlite3

# Attempt to import google.generativeai; if missing, show instructions in the app
genai = None
genai_import_error = None
try:
    import google.generativeai as genai
except Exception as e:
    genai_import_error = str(e)

# configure the API key for Google's generative AI if available
if genai:
    genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# Function to load Google Gemini Model and provide SQL query as response
def get_gemini_response(question,prompt):
    if not genai:
        raise RuntimeError("google.generativeai is not available in this Python environment")
    model_name = os.getenv("MODEL_NAME", "gemini-pro")
    try:
        model = genai.GenerativeModel(model_name)
        response = model.generate_content([prompt[0], question])
        return response.text
    except Exception as e:
        # If model is not found, try to list available models (if API provides list_models)
        err = str(e)
        raise RuntimeError(err)

# Function to execute SQL query and return the result

def read_sql_query(sql,db):
    conn=sqlite3.connect(db)
    cur=conn.cursor()
    cur.execute(sql)
    rows=cur.fetchall()
    conn.commit()
    conn.close()
    for row in rows:
        print(row)
    return rows

## Define Your Prompt
prompt=[
    """
    You are an expert in converting English questions to SQL query!
    The SQL database has the name STUDENT and has the following columns - NAME, CLASS, 
    SECTION \n\nFor example,\nExample 1 - How many entries of records are present?, 
    the SQL command will be something like this SELECT COUNT(*) FROM STUDENT ;
    \nExample 2 - Tell me all the students studying in Data Science class?, 
    the SQL command will be something like this SELECT * FROM STUDENT 
    where CLASS="Data Science"; 
    also the sql code should not have ``` in beginning or end and sql word in output

    """


]
# Streamlit App

st.set_page_config(page_title="I can Retrieve Any SQL query")
st.header("Gemini App To Retrieve SQL Data")

question=st.text_input("Input: ",key="input")

submit=st.button("Ask the question")

# If the google.generativeai package is missing, show install UI and halt further execution
if genai is None:
    st.error("The package `google.generativeai` is not installed in this Python environment.")
    if genai_import_error:
        st.write("Import error:", genai_import_error)
    st.write("You can install it into the Python interpreter running this app.")
    if st.button("Install google-generativeai"):
        import subprocess, sys
        with st.spinner("Installing google-generativeai into the current environment..."):
            proc = subprocess.run([sys.executable, "-m", "pip", "install", "google-generativeai"], capture_output=True, text=True)
        if proc.returncode == 0:
            st.success("Installed successfully — please restart the app.")
        else:
            st.error(f"Install failed:\n{proc.stderr}")
    st.stop()

# if submit is clicked
if submit:
    try:
        response = get_gemini_response(question, prompt)
        print(response)
        rows = read_sql_query(response, "student.db")
        st.subheader("The response is")
        for row in rows:
            st.write(row)
    except RuntimeError as e:
        msg = str(e)
        st.error("Failed to generate SQL from model: " + msg)
        # Attempt to list available models if the package exposes that
        if hasattr(genai, "list_models"):
            try:
                models = genai.list_models()
                st.info("Available models (from API):")
                st.write(models)
            except Exception:
                pass
        # Provide a local deterministic fallback for basic queries
        st.info("Using local fallback parser for simple queries.")
        def local_fallback(q):
            ql = q.lower()
            if "how many" in ql or "count" in ql:
                return "SELECT COUNT(*) FROM STUDENT;"
            if "data science" in ql:
                return 'SELECT * FROM STUDENT WHERE CLASS="Data Science";'
            if "all" in ql or "select *" in ql or "list" in ql:
                return "SELECT * FROM STUDENT;"
            return "SELECT * FROM STUDENT LIMIT 10;"

        fallback_sql = local_fallback(question)
        st.code(fallback_sql)
        try:
            rows = read_sql_query(fallback_sql, "student.db")
            st.subheader("Fallback response")
            for row in rows:
                st.write(row)
        except Exception as ex:
            st.error("Error executing fallback SQL: " + str(ex))