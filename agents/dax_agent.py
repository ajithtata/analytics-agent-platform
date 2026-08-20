from services.qwen_client import generate
from services.gemini_client import generate_dax

class DAXAgent:

    def generate(
        self,
        question
    ):

        with open(
            "schemas/data_model_schema.yaml",
            encoding="utf-8"
        ) as f:

            schema=f.read()

        prompt = f"""
        /no_think
        You are a Power BI DAX expert.

        Schema:
        {schema}

        Rules:
        - Generate only valid DAX.
        - Output only the DAX query.
        - Always start with EVALUATE.
        - Use SUMMARIZECOLUMNS for grouped results.
        - Use ROW() for single KPI values.
        - Use CEILING for rounding to 2 digits
        - Use FILTER for finding values contains the text
        - Never invent tables, columns, or measures.
        - Use only the provided schema.
        - Use existing measures whenever possible.
        - Prefer equality (=) over CONTAINSSTRING when values are exact.
        - Never use STARTOFMONTH() or ENDOFMONTH() with scalar dates.
        - STARTOFMONTH(), ENDOFMONTH(), STARTOFYEAR(), ENDOFYEAR(), STARTOFQUARTER(), ENDOFQUARTER() must receive a date column, never a scalar variable.
        - For scalar dates, compute boundaries using DATE(...) and EOMONTH(...).
        - Generate Execute Queries API-compatible DAX.
        - Do not use unsupported functions.
        - Return syntactically correct DAX only.
        - Use proper header for results

        Example:
        User: total defects by line
        DAX:
        EVALUATE
        SUMMARIZECOLUMNS(
            Fact_Inspection[Production Line],
            "Total Defects", [Total Defects]
        )
        User: Cell crack count by line and machine for last week
        DAX:
        EVALUATE
        SUMMARIZECOLUMNS(
            Dim_Line[Production Line],
            Dim_Machine[Machine Name],
            "Count of Cell Crack",
            CALCULATE(
                COUNTROWS(Fact_Inspection),
                CONTAINSSTRING(Fact_Inspection[Inspection Result],"Cell Crack"),
                DATESINPERIOD(Fact_Inspection[Date],CALCULATE(MAX(Fact_Inspection[Date])),-7,DAY)
            )
        )

        User: day wise Yeild % by line for last one month
        DAX:
        EVALUATE
        SUMMARIZECOLUMNS(
            Dim_Date[Date],
            Dim_Line[Production Line],
            DATESINPERIOD(
                Dim_Date[Date],
                CALCULATE(MAX(Dim_Date[Date]), ALL(Dim_Date)),
                -1,
                MONTH
            ),
            "Yield %",
                [Yield %]
        )
        ORDER BY
            Dim_Date[Date] ASC,
            Dim_Line[Production Line]

    User: last month soldering defects in each line
        DAX:
        EVALUATE SUMMARIZECOLUMNS(
            Dim_Line[Production Line],
            "Soldering Defects",
            CALCULATE(
                [Total Defects],
                FILTER(
                    Fact_Inspection,
                    CONTAINSSTRING(Fact_Inspection[Inspection Result], "Soldering")
                )
            )
        )

        User Query:
        {question}
        """
        return generate_dax(prompt)
        #return generate(prompt)