from agents.memory_agent import MemoryAgent
from agents.context_agent import ContextAgent
from agents.classifier_agent import ClassifierAgent
from agents.clarification_agent import ClarificationAgent
from agents.planner_agent import PlannerAgent
from agents.dax_agent import DAXAgent
from agents.validation_agent import ValidationAgent
from agents.reviewer_agent import ReviewerAgent
from services.powerbi_service import PowerBIService

class ParentAgent:

    def __init__(self):
        self.memory = MemoryAgent()
        self.context = ContextAgent()
        self.classifier = ClassifierAgent()
        self.clarifier = ClarificationAgent()
        self.planner = PlannerAgent()
        self.dax = DAXAgent()
        self.validation = ValidationAgent()
        self.review = ReviewerAgent()
        self.powerbi = PowerBIService()

    def process(
        self,
        user_id,
        question,
        memory_status="NEW"
    ):
        print(f"question : {question}")
        if memory_status == "NEW":

            memory = self.memory.semantic_search(user_id,question)

            print(f"Semantic Search Memory : {memory}")

            if memory:
                matched = memory['match']['dax']
                print(f"Matched Dax : {matched}")
                if memory['score'] > 0.95:
                    print ("High Confidence Match")
                    powerbi_result = self.powerbi.run(
                        matched
                    )
                
                    return {
                        "success": "True",
                        "matched_question":"HIGH_CONFIDENCE",
                        "classification":{
                            "category":memory["match"]["category"],
                            "confidence":memory['score'],
                            "hypothesis":"Generated from memory",
                            "measure":"",
                            "dimensions":[],
                            "reasoning":"",
                            "recommended_agent":"power bi",
                            "requires_clarification":"false"
                        },
                        "dax":
                        matched,
                        "results":
                        powerbi_result
                    }
                elif memory['score'] <= 0.95 and memory['score'] >= 0.75:
                    print("Confidence needs clarification from user")
                    return {
                        "success": "True",
                        "matched_question":memory['match']['question'],
                        "classification":{
                            "category":memory["match"]["category"],
                            "confidence":memory['score'],
                            "hypothesis":"Generated from memory",
                            "measure":"",
                            "dimensions":[],
                            "reasoning":"",
                            "recommended_agent":"power bi",
                            "requires_clarification":"false"
                        },
                        "dax":matched,
                        "results":""
                    }

        # resolved_question = (
        #     self.context.resolve(
        #         question,
        #         memory
        #     )
        # )
        
        # print(f"resolved_question : {resolved_question}")

            return self.run_dax_results(user_id,question)

    def run_dax_results(        
        self,
        user_id,
        question):
            
            classification = (
                    self.classifier
                    .classify(
                        question
                    )
                )
        
            print(classification)
        
            if (
                classification[
                    "confidence"
                ]
                < 75
            ):
    
                return {
                    "success":
                    "clarification",
    
                    "response":
                    self.clarifier.execute(
                        question,
                        classification
                    )
                }
    
            dax = self.dax.generate(
                question
            )
            if dax is None:
                 return {
                "success": "false",
                "matched_question":"HIGH_CONFIDENCE",
                "classification":
                classification,
                "dax":
                "NONE",
                "results":
                "NONE"
            }
            print(f"Generated Dax : {dax}")
    
            # validation = (
            #     self.validation
            #     .validate(dax)
            # )
    
            # print(f"Validation : {validation}")
    
            powerbi_result = (
                self.powerbi.run(dax)
            )
    
            print(f"Power BI Results : {powerbi_result}")
    
            # final_answer = (
            #     self.review.review(
            #         question,
            #         str(powerbi_result)
            #     )
            # )
    
            # print(f"Final Answer : {final_answer}")
    
            self.memory.save_interaction(
                user_id,
                {
                    "question":question,
                    "category":classification["category"],
                    "measure":classification["measure"],
                    "dimensions":classification["dimensions"],
                    "dax":dax
                }
            )
            print(self.memory.collection.metadata)
    
            return {
                "success": "True",
                "matched_question":"HIGH_CONFIDENCE",
                "classification":classification,
                "dax":dax,
                "results":powerbi_result
            }

def get_power_bi_results(self,dax):
    powerbi_result = (
        self.powerbi.run(dax)
    )
    print(f"Power BI Results : {powerbi_result}")
    return {
        "success": "True",
        "matched_question":"HIGH_CONFIDENCE",
        "classification":
        "generated from memory",
        "dax":dax,
        "results":powerbi_result
    }