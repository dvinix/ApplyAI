# main.py
import os
import sys
import argparse
from dotenv import load_dotenv
from core.db import DataManager
from scheduler import start_scheduler
from loguru import logger

def setup_environment():
    """Setup and validate environment"""
    load_dotenv()
    
    # Check for required API key
    if not os.getenv("GROQ_API_KEY"):
        logger.error("GROQ_API_KEY not found in .env file")
        logger.info("Please add your Groq API key to .env file")
        return False
    
    # Initialize database
    db = DataManager()
    logger.info("Database initialized successfully")
    
    return True

def main():
    parser = argparse.ArgumentParser(description="JobHuntAI - Automated Job Application System")
    parser.add_argument("--now", action="store_true", help="Run the pipeline immediately")
    parser.add_argument("--setup", action="store_true", help="Run initial setup only")
    
    args = parser.parse_args()
    
    if args.setup:
        logger.info("Running setup only...")
        if setup_environment():
            logger.info("Setup complete! Run 'python main.py' to start the scheduler")
        return
    
    # Setup environment
    if not setup_environment():
        sys.exit(1)
    
    # Start the scheduler
    logger.info("JobHuntAI Starting...")
    logger.info("Pipeline configured for daily execution at 9:00 AM")
    
    start_scheduler(run_now=args.now)

if __name__ == "__main__":
    main()