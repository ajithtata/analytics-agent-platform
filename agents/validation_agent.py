from services.qwen_client import generate


class ValidationAgent:

    def validate(
        self,
        dax
    ):
        with open(
            "schemas/data_model_schema.yaml",
            encoding="utf-8"
        ) as f:

            schema=f.read()

            prompt=f"""
            
Validate DAX.
User this schema for validating measures, tables and columns

Schema:

{schema}

Rules:

1 Existing measures
2 Existing columns
3 Existing tables
4 No haucinated tables and columns

DAX:

{dax}

Return JSON.
"""

        return generate(prompt)