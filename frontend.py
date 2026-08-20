from typing import Any
import pandas as pd
import plotly.express as px
import streamlit as st
from services.helper_service import clean_column_name
from services.helper_service import extract_powerbi_rows
from services.helper_service import request_powerbi_report
from services.helper_service import execute_dax

# Page configuration

st.set_page_config(
    page_title="AI Reporting",
    page_icon="🤖",
    layout="wide",
)

# Session State Initialization

default_state = {
    "messages": [],
    "response": None,
    "memory_verified": None,
    "current_question": None,
}

for key, value in default_state.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Session state

if "messages" not in st.session_state:
    st.session_state.messages = []


def create_report_chart(df: pd.DataFrame) -> None:
    """
    Create an appropriate chart based on the available
    categorical and numerical columns.
    """

    if df.empty:
        return

    categorical_columns = list(
        df.select_dtypes(
            include=["object", "category", "bool"]
        ).columns
    )

    numerical_columns = list(
        df.select_dtypes(include=["number"]).columns
    )

    # One numeric column and one categorical column

    if len(numerical_columns) == 1 and len(categorical_columns) == 1:
        numeric_column = numerical_columns[0]
        category_column = categorical_columns[0]

        fig = px.bar(
            df,
            x=numeric_column,
            y=category_column,
            orientation="h",
            title=f"{numeric_column} by {category_column}",
            text=numeric_column,
        )

        fig.update_layout(
            yaxis_title=category_column,
            xaxis_title=numeric_column,
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

        return

    # One numeric column and multiple categorical columns

    if len(numerical_columns) == 1 and len(categorical_columns) >= 2:
        numeric_column = numerical_columns[0]
        primary_category = categorical_columns[0]
        secondary_category = categorical_columns[1]

        fig = px.bar(
            df,
            x=primary_category,
            y=numeric_column,
            color=secondary_category,
            barmode="group",
            title=(
                f"{numeric_column} by "
                f"{primary_category} and {secondary_category}"
            ),
            text=numeric_column,
        )

        fig.update_layout(
            xaxis_title=primary_category,
            yaxis_title=numeric_column,
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

        return

    # Multiple numeric columns

    if len(numerical_columns) > 1:
        if categorical_columns:
            category_column = categorical_columns[0]

            melted_df = df.melt(
                id_vars=[category_column],
                value_vars=numerical_columns,
                var_name="Measure",
                value_name="Value",
            )

            fig = px.bar(
                melted_df,
                x=category_column,
                y="Value",
                color="Measure",
                barmode="group",
                title=f"Measures by {category_column}",
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
            )

        else:
            fig = px.scatter_matrix(
                df,
                dimensions=numerical_columns,
                title="Numeric relationship analysis",
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
            )

        return

    st.info(
        "The returned data does not contain enough numeric "
        "and categorical columns to generate a chart."
    )


def display_classification(
    classification: dict[str, Any],
) -> None:
    """
    Display the classification information.
    """

    st.info(
        classification.get(
            "question",
            "",
        )
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(
            "<div style='font-size:12px;'>Category</div>",
            unsafe_allow_html=True,
        )

        st.markdown(
            (
                "<div style='font-size:14px;"
                "font-weight:bold;'>"
                f"{classification.get('category', 'Unknown')}"
                "</div>"
            ),
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            "<div style='font-size:12px;'>Confidence</div>",
            unsafe_allow_html=True,
        )

        st.markdown(
            (
                "<div style='font-size:14px;"
                "font-weight:bold;'>"
                f"{classification.get('confidence', 0)}%"
                "</div>"
            ),
            unsafe_allow_html=True,
        )

    st.write("Hypothesis")

    hypothesis = classification.get(
        "hypothesis",
        "",
    )

    if hypothesis:
        st.info(hypothesis)
    else:
        st.info("No hypothesis was generated.")

    with st.expander(
        "View AI Reasoning",
        expanded=False,
    ):
        st.markdown(
            classification.get(
                "reasoning",
                "No reasoning was returned.",
            )
        )

        measure = classification.get("measure")

        dimensions = classification.get(
            "dimensions",
            [],
        )

        if measure:
            st.markdown(f"**Measure:** {measure}")

        if dimensions:
            st.markdown(
                "**Dimensions:** "
                + ", ".join(
                    str(item)
                    for item in dimensions
                )
            )

# Sidebar

with st.sidebar:
    st.title("⚙️ AI Reporting")

    st.markdown("---")

    st.subheader("Semantic Model for EL Inspection")
    st.write("Generate DAX query")
    st.write("Access Power BI service")
    st.write("Generate reports")

    st.markdown("---")

    if st.button(
        "🗑️ Clear Chat",
        use_container_width=True,
    ):
        st.session_state.messages = []
        st.rerun()

# Header

st.markdown(
    "<h3 style='margin-bottom:0;'>🤖 AI Reporting</h3>",
    unsafe_allow_html=True,
)

st.caption(
    "Ask your queries in normal speaking language, "
    "and I can provide the necessary reports."
)

# Display previous chat messages

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User input

prompt = st.chat_input(
    "Ask a question..."
)

if prompt:
    st.session_state.current_question = prompt
    st.session_state.memory_verified = None

    st.session_state.messages.append(
        {
            "role": "user",
            "content": prompt
        }
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    try:
        with st.spinner("Thinking..."):
            response = request_powerbi_report(
                prompt,"NEW"
            )
        st.session_state.response = response
        st.rerun()
    except Exception as exc:
        st.error(str(exc))

# Process Stored Response

response = st.session_state.response

if response:

    # Memory Confirmation

    matched_question = response.get("matched_question")
    dax = response.get("dax")

    if (
        matched_question
        and matched_question != "HIGH_CONFIDENCE"
        and st.session_state.memory_verified is None
    ):

        st.warning("I found a similar question from memory:")
        st.write(matched_question)
        st.write("Is this the correct question?")

        col1, col2 = st.columns(2)

        with col1:
            if st.button("✅ Yes", key="memory_yes"):
                with st.spinner("Loading report..."):
                    st.session_state.response = execute_dax(dax)
                st.rerun()

        with col2:
            if st.button("✅ No", key="memory_no"):
                with st.spinner("Creating report..."):
                    st.session_state.response = request_powerbi_report(
                        st.session_state.current_question,
                        memory_confirmed="REJECTED"
                    )
                st.rerun()
        st.stop()

    # Continue Report Generation

    classification = response.get(
        "classification",
        {}
    )

    if classification:
        st.subheader(
            "Classification"
        )
        display_classification(
            classification
        )

    dax = response.get(
        "dax",
        ""
    )

    if dax:
        with st.expander(
            "Generated DAX"
        ):
            st.code(
                dax,
                language="sql"
            )

    results = response.get(
        "results",
        {}
    )

    if results:
        rows = extract_powerbi_rows(
            results
        )

        if rows:
            df = pd.DataFrame(rows)
            df.rename(
                columns={
                    col: clean_column_name(col)
                    for col in df.columns
                },
                inplace=True
            )
            st.subheader(
                "Visualization"
            )
            create_report_chart(df)

            st.subheader(
                "Data"
            )

            st.dataframe(
                df,
                use_container_width=True
            )