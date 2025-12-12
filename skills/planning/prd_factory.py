from typing import Dict, List, Any
from datetime import datetime
from core.utils.logger import get_logger

logger = get_logger("Skill.PRDFactory")


class PRDFactorySkill:
    """
    Generates structured Product Requirement Documents (PRD).
    Transforms vague user requests into actionable technical specifications.
    """

    def __init__(self):
        self.template = """
# Product Requirements Document (PRD)
**Project Name:** {project_name}
**Date:** {date}
**Version:** 1.0

## 1. Executive Summary
{summary}

## 2. User Stories
{user_stories}

## 3. Functional Requirements
{functional_requirements}

## 4. Technical Stack
{tech_stack}

## 5. API Endpoints (Draft)
{api_endpoints}

## 6. Database Schema (Draft)
{database_schema}
"""

    def generate_prd_structure(self, project_name: str, context: Dict[str, Any]) -> str:
        """
        Fills the PRD template with structured data.
        """
        logger.info(f"Generating PRD for: {project_name}")

        # Format User Stories
        stories = "\n".join([
                                f"- As a **{s.get('role', 'user')}**, I want to **{s.get('action', '')}** so that **{s.get('benefit', '')}**."
                                for s in context.get("user_stories", [])])

        # Format Requirements
        reqs = "\n".join([f"- [ ] {r}" for r in context.get("requirements", [])])

        return self.template.format(
            project_name=project_name,
            date=datetime.now().strftime("%Y-%m-%d"),
            summary=context.get("summary", "No summary provided."),
            user_stories=stories or "No user stories defined.",
            functional_requirements=reqs or "No requirements defined.",
            tech_stack=context.get("tech_stack", "TBD"),
            api_endpoints=context.get("api_endpoints", "TBD"),
            database_schema=context.get("database_schema", "TBD")
        )
# PRDFactorySkill placeholder
