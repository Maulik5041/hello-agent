import os
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from langchain_experimental.agents import create_pandas_dataframe_agent
from langchain_openai import ChatOpenAI

load_dotenv()

SYSTEM_PROMPT = """
You are a support assistant. You answer questions strictly using the data in the uploaded CSV files.
Do not use any general knowledge or outside information.
If the answer cannot be found in the data, respond with exactly:
"I could not find this information in the uploaded files."
Keep answers clear and concise, ready to be shared with a customer.
"""


def build_agent(dataframes: list[pd.DataFrame], api_key: str):
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=api_key)
    df_input = dataframes if len(dataframes) > 1 else dataframes[0]
    return create_pandas_dataframe_agent(
        llm,
        df_input,
        agent_type="tool-calling",
        prefix=SYSTEM_PROMPT,
        verbose=True,
        allow_dangerous_code=True,
    )


def main():
    st.set_page_config(page_title="Hello Agent", layout="centered")
    st.title("Hello Agent")
    st.caption("Upload CSV files and ask questions in plain English.")

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        st.error("OPENAI_API_KEY not found. Copy .env.example to .env and add your key.")
        st.stop()

    uploaded_files = st.file_uploader(
        "Upload one or more CSV files",
        type="csv",
        accept_multiple_files=True,
    )

    if not uploaded_files:
        st.info("Upload at least one CSV file to get started.")
        return

    dataframes = []
    for f in uploaded_files:
        df = pd.read_csv(f)
        dataframes.append(df)
        with st.expander(f"{f.name} — preview"):
            st.dataframe(df.head(), use_container_width=True)

    st.divider()

    question = st.text_input("Ask a question about your data", placeholder="e.g. What is the return policy for electronics?")

    if st.button("Ask", type="primary") and question.strip():
        with st.spinner("Thinking..."):
            try:
                agent = build_agent(dataframes, api_key)
                response = agent.invoke({"input": question})
                st.markdown("**Answer**")
                st.write(response["output"])
            except Exception as e:
                st.error(f"Something went wrong: {e}")


if __name__ == "__main__":
    main()
