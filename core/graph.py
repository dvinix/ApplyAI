# core/graph.py
from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, END
from agents.discovery import DiscoveryAgent
from agents.reasoning import ReasoningAgent
from agents.application import ApplicationAgent
from agents.verification import VerificationAgent
from agents.report import ReportAgent
from loguru import logger

class JobHuntState(TypedDict):
    scraped_jobs: List[Dict]
    scored_jobs: List[Dict]
    approved_jobs: List[Dict]
    applied_jobs: List[Dict]
    failed_jobs: List[Dict]
    manual_review_jobs: List[Dict]
    report_data: Dict
    errors: List[str]

class JobHuntPipeline:
    def __init__(self):
        self.discovery = DiscoveryAgent()
        self.reasoning = ReasoningAgent()
        self.application = ApplicationAgent()
        self.verification = VerificationAgent()
        self.report = ReportAgent()
    
    def run_discovery(self, state: JobHuntState) -> JobHuntState:
        logger.info("Starting job discovery phase")
        result = self.discovery.find_new_jobs()
        state['scraped_jobs'] = result.get('new_jobs', [])
        state['errors'].extend(result.get('errors', []))
        return state
    
    def run_reasoning(self, state: JobHuntState) -> JobHuntState:
        logger.info("Starting job evaluation phase")
        if not state['scraped_jobs']:
            logger.info("No new jobs to evaluate")
            return state
        
        result = self.reasoning.evaluate_jobs(state['scraped_jobs'])
        state['scored_jobs'] = result.get('scored_jobs', [])
        state['approved_jobs'] = result.get('approved_jobs', [])[:15]
        state['manual_review_jobs'] = result.get('manual_review_jobs', [])[:5]
        return state
    
    def run_application(self, state: JobHuntState) -> JobHuntState:
        logger.info("Starting application submission phase")
        if not state['approved_jobs']:
            logger.info("No approved jobs to apply for")
            return state
        
        result = self.application.submit_applications(state['approved_jobs'])
        state['applied_jobs'] = result.get('successful', [])
        state['failed_jobs'] = result.get('failed', [])
        return state
    
    def run_verification(self, state: JobHuntState) -> JobHuntState:
        logger.info("Starting verification phase")
        if state['applied_jobs']:
            result = self.verification.check_submissions(state['applied_jobs'])
            state['applied_jobs'] = result
        
        if state['failed_jobs']:
            state['errors'].extend([f"Failed: {job.get('title')}" for job in state['failed_jobs']])
        return state
    
    def run_report(self, state: JobHuntState) -> JobHuntState:
        logger.info("Generating daily report")
        report_data = self.report.compile_report(state)
        self.report.send_email(report_data)
        state['report_data'] = report_data
        return state
    
    def execute(self, initial_state: JobHuntState = None) -> JobHuntState:
        if initial_state is None:
            initial_state = JobHuntState(
                scraped_jobs=[],
                scored_jobs=[],
                approved_jobs=[],
                applied_jobs=[],
                failed_jobs=[],
                manual_review_jobs=[],
                report_data={},
                errors=[]
            )
        
        workflow = StateGraph(JobHuntState)
        
        workflow.add_node("discovery", self.run_discovery)
        workflow.add_node("reasoning", self.run_reasoning)
        workflow.add_node("application", self.run_application)
        workflow.add_node("verification", self.run_verification)
        workflow.add_node("report", self.run_report)
        
        workflow.set_entry_point("discovery")
        workflow.add_edge("discovery", "reasoning")
        workflow.add_edge("reasoning", "application")
        workflow.add_edge("application", "verification")
        workflow.add_edge("verification", "report")
        workflow.add_edge("report", END)
        
        app = workflow.compile()
        final_state = app.invoke(initial_state)
        
        logger.info(f"Pipeline completed. Applied: {len(final_state['applied_jobs'])}, Errors: {len(final_state['errors'])}")
        return final_state

def run_pipeline():
    pipeline = JobHuntPipeline()
    return pipeline.execute()