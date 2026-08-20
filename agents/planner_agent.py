class PlannerAgent:

    def build_plan(
        self,
        classification
    ):

        category = (
            classification[
                "category"
            ]
        )

        if category == "Descriptive":

            return [
                "DAX",
                "VALIDATION",
                "EXECUTION",
                "REPORT",
                "REVIEW"
            ]

        if category == "Diagnostic":

            return [
                "DAX",
                "VALIDATION",
                "EXECUTION",
                "REVIEW"
            ]

        if category == "Predictive":

            return [
                "PREDICTIVE"
            ]

        if category == (
            "Prescriptive"
        ):

            return [
                "PRESCRIPTIVE"
            ]

        return [
            "KNOWLEDGE"
        ]