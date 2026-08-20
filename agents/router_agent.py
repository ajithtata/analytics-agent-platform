class RouterAgent:

    @staticmethod
    def get_agent(
        category
    ):

        mapping = {

            "Descriptive":
            "PowerBI",

            "Diagnostic":
            "PowerBI",

            "Predictive":
            "Predictive",

            "Prescriptive":
            "Prescriptive"
        }

        return mapping.get(
            category,
            "Knowledge"
        )